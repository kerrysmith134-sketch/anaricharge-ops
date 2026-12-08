#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_gate_selftest.py — 判定链「每道闸都会真的拦」的反向自测

## 为什么
306–308 轮连续发现三道闸形同虚设：
- 执行证据闸把「卡片引用」也算证据（0/11 也报有执行）
- 主判 <5 页闸数的是「队列定义」页数，数据缺页时不变
- 位次恶化闸根本没实现（只在注释里）

这类 bug 的共同点：**正常路径永远不会触发，只有异常时才走到——而平时没人测异常。**

## 做法
用真实 GSC 数据构造 6 种输入，断言 cohort_verdict 的输出里出现/不出现特定字样：
1. 判定日之前 → 必须拒绝（未到判定日）
2. 窗口不足 → 必须拒绝（window_coverage 不足）
3. 执行证据 0/11 → 必须拒绝（不出 PASS/FAIL）
4. 主判页只有 2 页有数据 → 必须拒绝（数据不足）
5. 位次恶化 +20 → 必须拒绝判 PASS，并提示位次恶化
6. 正常数据（演练模式）→ 必须能出判定

用法：python3 scripts/knowledge/cohort_gate_selftest.py
退出码：0 全过；1 有失败
"""
import glob, json, os, subprocess, sys, tempfile

WS = "/Users/kerrychu/anari-charge-website"
COH = os.path.join(WS, "knowledge/cohorts/2026-12.json")
VERDICT = ["python3", "scripts/knowledge/cohort_verdict.py"]


def latest_gsc():
    fs = [f for f in glob.glob(os.path.join(WS, "08-execution/daily/gsc-*.json"))
          if os.path.basename(f)[4:12].isdigit()]
    return max(fs, key=os.path.getmtime)


def run(args, timeout=300):
    r = subprocess.run(VERDICT + args, cwd=WS, capture_output=True, text=True, timeout=timeout)
    return (r.stdout or "") + (r.stderr or "")


def main():
    c = json.load(open(COH, encoding="utf-8"))
    prim = set(c["primary_group"]["pages"])
    src = json.load(open(latest_gsc(), encoding="utf-8"))
    # 2026-12-08 修：位次基线会被真实数据漂移（feasibility 页当天 +3.70），
    # 一旦触发「恶化超阈」闸，脚本会在执行证据闸之前 return，导致 case 3/6 假失败。
    # 做法：fixture 的 position 对齐 cohort 基线，让"正常路径"真的正常；
    # 位次恶化专门由 case 5 造（+20），不依赖真实漂移。
    _base = {}
    for _pg in (c.get("pages") or []):
        _u = (_pg.get("url") or "").replace("https://www.anaricharge.com", "")
        _p = _pg.get("position")
        if _u and _p:
            _base[_u] = float(_p)
    for _r in src["pages"]:
        _u = _r["page"].replace("https://www.anaricharge.com", "")
        if _u in _base:
            _r["position"] = _base[_u]
    win = {"start": c["window"]["starts_at"], "end": c["window"]["window_end"]}
    tmp = tempfile.mkdtemp(prefix="cohort-gate-")

    def write(name, pages, window=None):
        p = os.path.join(tmp, name)
        json.dump({"window": window or win, "pages": pages}, open(p, "w", encoding="utf-8"),
                  ensure_ascii=False)
        return p

    cases = []

    # 1) 判定日之前（不加 --force）
    cases.append(("日期闸：未到判定日必须拒绝",
                  run(["--gsc", write("full.json", src["pages"])]),
                  ["未到判定日"], []))

    full = os.path.join(tmp, "full.json")
    # 2) 窗口不足
    cases.append(("覆盖闸：短窗口必须拒绝",
                  run(["--gsc", write("short.json", src["pages"],
                                      {"start": "2026-12-13", "end": "2026-12-17"}),
                       "--force", "--ignore-execution"]),
                  ["window_coverage 不足"], ["判定：**PASS"]))

    # 3) 执行证据 0/11
    cases.append(("执行闸：队列 0 页落地必须拒绝 PASS/FAIL",
                  run(["--gsc", full, "--force"]),
                  ["执行证据不足"], ["判定：**PASS"]))

    # 4) 主判页只有 2 页有数据
    kept, few = set(), []
    for r in src["pages"]:
        u = r["page"].replace("https://www.anaricharge.com", "")
        if u in prim and len(kept) >= 2:
            continue
        if u in prim:
            kept.add(u)
        few.append(r)
    cases.append(("数据覆盖闸：主判页 2/7 必须拒绝",
                  run(["--gsc", write("few.json", few), "--force", "--ignore-execution"]),
                  ["只有 2 页"], ["判定：**PASS"]))

    # 5) 位次恶化 +20
    worse = []
    for r in src["pages"]:
        r = dict(r)
        u = r["page"].replace("https://www.anaricharge.com", "")
        if u in prim:
            r["position"] = min(99, (r.get("position") or 20) + 20)
        worse.append(r)
    cases.append(("位次闸：恶化 +20 位不得判 PASS",
                  run(["--gsc", write("worse.json", worse), "--force", "--ignore-execution"]),
                  ["位次恶化检查"], ["判定：**PASS"]))

    # 6) 正常数据（演练模式）→ 必须能出判定
    cases.append(("正常路径：演练模式应能出判定",
                  run(["--gsc", full, "--force", "--ignore-execution"]),
                  ["判定：**"], []))

    ok = 0
    for name, out, must, must_not in cases:
        miss = [m for m in must if m not in out]
        bad = [m for m in must_not if m in out]
        if not miss and not bad:
            print(f"  ✅ {name}")
            ok += 1
        else:
            print(f"  ❌ {name}")
            if miss:
                print(f"     缺少应有输出：{miss}")
            if bad:
                print(f"     出现了不该有的输出：{bad}")
    print(f"\n  判定链反向自测：{ok}/{len(cases)} 通过")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
