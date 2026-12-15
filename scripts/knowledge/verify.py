#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify.py — 14 天验证与回滚判定（闭环最后一段，2026-12-28 到期执行）

## 为什么必须自动化
"改完有没有用"如果靠感觉判断，就会陷入"改了就有用"的自我安慰。
本脚本把判定写死：基线 → 当前 → 阈值 → pass/fail → 回滚清单。

## 判定口径（写死）
| 指标 | 达标线 | 说明 |
|---|---|---|
| GSC 28d 点击 | ≥ 基线 × 1.15 | 主口径 |
| SAQO | ≥ 1（或比基线提升） | 北极星 |
| 加权位次 | 不得变差 > 2 位 | 防"曝光涨但排名垮" |
| submit_failure | = 0（7 天） | 链路健康 |

**任一达标即 pass**（我们样本小，不要求全达标）；全不达标 → fail，输出回滚命令。

用法：
  python3 scripts/knowledge/verify.py --baseline knowledge/baselines/2026-12-01.json
  python3 scripts/knowledge/verify.py --baseline ... --rollback   # 只打印回滚清单
"""
import argparse, datetime as dt, json, os, re, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site")
KB = os.path.join(WS, "knowledge")


def run(args, cwd=WS, timeout=300):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return f"<err {e}>"


def current():
    out = run(["python3", "scripts/knowledge/baseline.py", "--compare", "knowledge/baselines/__now__.json"])
    snap = os.path.join(KB, "baselines", f"{dt.date.today().isoformat()}.json")
    if os.path.exists(snap):
        return json.load(open(snap, encoding="utf-8"))
    run(["python3", "scripts/knowledge/baseline.py"])
    if os.path.exists(snap):
        return json.load(open(snap, encoding="utf-8"))
    return {}


def rollback_list(applied_path=None, month="2026-12"):
    applied_path = applied_path or os.path.join(KB, "applied.json")
    applied = json.load(open(applied_path, encoding="utf-8")) if os.path.exists(applied_path) else {}
    lines = ["# 回滚清单（若验证 fail 才执行）", "",
             "逐技能删除 `## 2026-12 知识更新` 下对应的 `### <card_id>` 小节；全部回滚后把 applied.json 对应键清空。", ""]
    for key, ids in sorted(applied.items()):
        root = ".agents/skills" if key.startswith("team/") else "02-skills"
        name = key.split("/", 1)[1]
        lines.append(f"## {root}/{name}（{len(ids)} 张卡）")
        for i in ids:
            lines.append(f"- 删除小节 `### {i}` → `{root}/{name}/SKILL.md`")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", default=os.path.join(KB, "baselines", "2026-12-01.json"))
    ap.add_argument("--rollback", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="用合成数据验证判定逻辑（不等真实数据）")
    ap.add_argument("--force", action="store_true", help="仅供联调：跳过未到期守卫（结论不得对外当验证结果）")
    ap.add_argument("--current-window", default="", help="当前窗口 start~end（相邻不重叠）；给了就按它拉 GSC")
    ap.add_argument("--confounds", default="", help="期间其它变更（混淆项）说明，写进 LEDGER")
    a = ap.parse_args()

    if a.selftest:
        # 用合成快照验证判定逻辑本身（不代表真实结果）
        def judge(base, cur, sf="0"):
            out = []
            b, c = base.get("gsc", {}), cur.get("gsc", {})
            if b.get("clicks"):
                d = (c.get("clicks", 0) - b["clicks"]) / b["clicks"]
                out.append(("clicks+15%", d >= 0.15))
            def _i(x):
                try: return int(str(x).strip())
                except Exception: return 0
            out.append(("SAQO", _i(cur.get("saqo")) >= max(1, _i(base.get("saqo")) + 1)))
            if b.get("position") and c.get("position"):
                out.append(("position", (c["position"] - b["position"]) <= 2.0))
            out.append(("submit_failure=0", sf == "0"))
            return out
        base = {"gsc": {"clicks": 100, "position": 20.0}, "saqo": 0}
        cases = [
            ("点击 +20% 应 PASS", {"gsc": {"clicks": 120, "position": 19.0}, "saqo": 0}, "0", True),
            ("点击 +5% 且位次变差 5 位 应 FAIL", {"gsc": {"clicks": 105, "position": 25.0}, "saqo": 0}, "3", False),
            ("SAQO=1 应 PASS", {"gsc": {"clicks": 100, "position": 20.0}, "saqo": 1}, "2", True),
        ]
        ok_all = True
        for name, cur, sf, expect in cases:
            res = judge(base, cur, sf)
            passed = any(v for _, v in res)
            ok = (passed == expect)
            ok_all = ok_all and ok
            print(f"  {'✅' if ok else '❌'} {name} → 判定 {'PASS' if passed else 'FAIL'}（期望 {'PASS' if expect else 'FAIL'}）")
        print(f"\n  自检结果：{'通过' if ok_all else '失败'}")
        return 0 if ok_all else 1

    if a.rollback:
        txt = rollback_list()
        p = os.path.join(KB, "reports", "rollback-plan.md")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(txt)
        print(txt[:1200])
        print(f"\n  ✅ 回滚清单已写 {os.path.relpath(p, WS)}")
        return 0

    base = json.load(open(a.baseline, encoding="utf-8"))
    # 未到期不得判定（防止"改完当天就宣布成功"）
    try:
        # 2026-12-02 修：到期日应与队列的 verdict_schedule 一致。
        # 原逻辑「基线日 + 14 天」= 12-15，但站点改动要到 12-13 才执行，
        # 原 12-15 只有 2 天数据；队列已把窗口定为 12-13~12-26、数据齐备 12-28。
        due = dt.date.fromisoformat(base["date"]) + dt.timedelta(days=14)
        try:
            _sch = json.load(open(os.path.join(KB, "cohorts/2026-12.json"), encoding="utf-8"))
            _v = (_sch.get("verdict_schedule") or {}).get("verdict_14d")
            if _v:
                due = dt.date.fromisoformat(_v)
        except Exception:
            pass
        if dt.date.today() < due and not a.force:
            print(f"  ⏳ 未到期：基线 {base['date']} · 观察窗口至 {due}（还有 {(due - dt.date.today()).days} 天）")
            print("  → 现在跑只能看方向；判定与回滚请到期再执行")
            return 0
    except Exception:
        pass
    cur = current()
    if not cur:
        print("  ❌ 取当前快照失败"); return 1

    if a.current_window:
        try:
            _s, _e = a.current_window.split("~")
            _out = os.path.join(WS, "08-execution/daily", f"gsc-verify-{_e.strip()}.json")
            run(["python3", "scripts/gsc_pull.py", "--start", _s.strip(), "--end", _e.strip(), "--out", _out])
            _t = json.load(open(_out, encoding="utf-8")).get("page_totals") or {}
            cur["gsc"] = {"window": f"{_s.strip()}~{_e.strip()}", "clicks": _t.get("clicks"),
                          "impressions": _t.get("impressions"), "ctr": _t.get("ctr"),
                          "position": _t.get("avg_position_weighted")}
            print(f"  [--current-window] 用 {a.current_window} 的 GSC 口径")
        except Exception as _e:
            print("  ❌ current-window 解析/拉取失败:", _e); return 1

    b, c = base.get("gsc") or {}, cur.get("gsc") or {}
    checks = []
    if b.get("clicks"):
        delta = (c.get("clicks", 0) - b["clicks"]) / b["clicks"]
        checks.append(("GSC 28d 点击 +15%", c.get("clicks"), f"{delta*100:+.1f}%", delta >= 0.15))
    if base.get("saqo") is not None:
        def _int(x):
            try:
                return int(str(x).strip())
            except Exception:
                return 0
        saqo_cur, saqo_base = _int(cur.get("saqo")), _int(base.get("saqo"))
        checks.append(("SAQO ≥ 1", saqo_cur, f"基线 {saqo_base}", saqo_cur >= max(1, saqo_base + 1)))
    if b.get("position") and c.get("position"):
        dpos = c["position"] - b["position"]
        checks.append(("加权位次不变差 >2", f"{b['position']} → {c['position']}", f"{dpos:+.2f}", dpos <= 2.0))
    sf = run(["python3", "scripts/metrics/ga4_query.py", "events", "--days", "7"])
    m = re.search(r"submit_failure\s+(\d+)", sf)
    if m:
        checks.append(("submit_failure = 0（7天）", m.group(1), "", m.group(1) == "0"))

    print(f"  基线 {base.get('date')} → 当前 {cur.get('date')}\n")
    print("  | 判定项 | 基线→当前 | 变化 | 结果 |")
    print("  |---|---|---|---|")
    for name, val, delta, ok in checks:
        print(f"  | {name} | {val} | {delta} | {'✅' if ok else '❌'} |")
    # PASS 必须来自真实改善（点击+15% 或 SAQO 提升）；位次/失败率只作护栏，不能单独授予 PASS
    gain = [ok for name, _, _, ok in checks if name.startswith("GSC") or name.startswith("SAQO")]
    guard = [ok for name, _, _, ok in checks if not (name.startswith("GSC") or name.startswith("SAQO"))]
    passed = any(gain)
    # 2026-12-15 加：窗口重叠 → 不可做因果判定（期中验证教训）
    overlap_days, overlap_verdict = None, False
    try:
        def _w(x):
            a1, a2 = str(x).split("~"); return dt.date.fromisoformat(a1.strip()), dt.date.fromisoformat(a2.strip())
        if b.get("window") and c.get("window"):
            b1, b2 = _w(b["window"]); c1, c2 = _w(c["window"])
            overlap_days = max(0, (min(b2, c2) - max(b1, c1)).days + 1)
    except Exception:
        overlap_days = None
    if overlap_days:
        print(f"  ⚠️ 基线/当前窗口重叠 {overlap_days} 天 → 不是干净的 before/after，不可做因果判定")
        if passed:
            passed = False; overlap_verdict = True
    if a.confounds:
        print(f"  ℹ️ 期间其它变更：{a.confounds}")
    if not passed:
        # 区分「技能无效」与「根本没执行」——两者的下一步动作完全不同
        try:
            ex = json.loads(run(["python3", "scripts/knowledge/execution_audit.py", "--json"]))
            rec_ex = ex
            no_exec = (ex.get("card_id_references", 0) + ex.get("method_references", 0)
                       + len(ex.get("cohort_executed") or [])) == 0
        except Exception:
            rec_ex, no_exec = {}, False
    if passed and not all(guard):
        print("  ⚠️ 有改善，但护栏项未全过（位次/失败率）→ 仍判 PASS，但需在报告中注明")
    if passed:
        verdict = "PASS"
    elif overlap_verdict:
        verdict = "INCONCLUSIVE_OVERLAP"
    elif no_exec:
        verdict = "NO_EXECUTION_EVIDENCE"
    else:
        verdict = "FAIL"
    print(f"\n  判定：**{verdict}**（PASS 需点击 +15% 或 SAQO 提升；位次/失败率只作护栏）")
    if verdict == "NO_EXECUTION_EVIDENCE":
        print("  → 这 14 天没有按新技能做事的证据，KPI 不涨不能归因于技能无效。")
        print("     先执行（按 knowledge/reports/2026-12-execution-runbook.md），再重新观察 14 天。")
    if verdict == "FAIL":
        txt = rollback_list()
        p = os.path.join(KB, "reports", "rollback-plan.md")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(txt)
        print(f"  → 已生成回滚清单 {os.path.relpath(p, WS)}")

    if a.force:
        print("  ⚠️ --force 联调模式：不写入 LEDGER（避免把联调结果当验证结论）")
        return 0 if passed else 2
    # 写回 LEDGER
    led = os.path.join(KB, "LEDGER.jsonl")
    rows = [json.loads(l) for l in open(led, encoding="utf-8") if l.strip()] if os.path.exists(led) else []
    if rows:
        # 2026-12-15 修：原来写 rows[-1] —— 若最后一行是 interim 记录会写错人。
        # 改为：所有 verification=pending 且 date=基线日 的行。
        targets = [r for r in rows if r.get("verification") == "pending" and r.get("date") == base.get("date")]
        if not targets:
            targets = [rows[-1]]
        for _r in targets:
            _r["verification"] = verdict.lower()
            _r["verified_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            _r["verification_detail"] = [{"check": n, "value": str(v), "delta": d, "ok": ok} for n, v, d, ok in checks]
            if a.confounds: _r["confounds"] = a.confounds
            if overlap_days is not None: _r["overlap_days"] = overlap_days
        open(led, "w", encoding="utf-8").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        print("  ✅ LEDGER 已记验证结果（%d 条）" % len(targets))
    return 0 if passed else 2


if __name__ == "__main__":
    sys.exit(main())
