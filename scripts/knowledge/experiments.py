#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""experiments.py — 实验基线与对比（当前支持内链加权实验）

## 为什么
预注册写了判据，但如果没有「基线快照」，28 天后无法算增量。
这个脚本把基线/复测得可复跑，避免临场手工对数。

## 用法
  python3 scripts/knowledge/experiments.py baseline --id internal-links-2026-12
  python3 scripts/knowledge/experiments.py compare  --id internal-links-2026-12
退出码：0；数据不足时打印原因
"""
import argparse, glob, json, os, statistics, sys

WS = "/Users/kerrychu/anari-charge-website"


def latest_gsc():
    fs = [f for f in glob.glob(os.path.join(WS, "08-execution/daily/gsc-*.json"))
          if os.path.basename(f)[4:12].isdigit()]
    return max(fs, key=os.path.getmtime) if fs else None


def page_metrics(path):
    d = json.load(open(path, encoding="utf-8"))
    out = {}
    for r in d.get("pages") or []:
        u = (r.get("page") or "").replace("https://www.anaricharge.com", "")
        out[u] = {"impressions": r.get("impressions") or 0,
                  "clicks": r.get("clicks") or 0,
                  "position": r.get("position") or 99}
    return out


def load_cfg(eid):
    p = os.path.join(WS, "knowledge/experiments", f"{eid.split('-')[0]}-links.json")
    if not os.path.exists(p):
        p = os.path.join(WS, "knowledge/experiments", "internal-links.json")
    return json.load(open(p, encoding="utf-8")), p


def baseline(eid):
    cfg, cp = load_cfg(eid)
    g = latest_gsc()
    if not g:
        print("  ❌ 无 GSC 文件"); return 1
    m = page_metrics(g)
    treat = {u: m.get(u) for u in cfg["treatment"]}
    control = {u: v for u, v in m.items()
               if 11 <= v["position"] <= 30 and v["impressions"] >= 20 and u not in cfg["treatment"]}
    out = {"id": cfg["id"], "baseline_from": os.path.basename(g),
           "captured_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
           "treatment": treat, "control": control}
    p = os.path.join(WS, "knowledge/experiments", f"{cfg['id']}-baseline.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    miss = [u for u, v in treat.items() if not v]
    print(f"  基线已存：{os.path.basename(p)}")
    print(f"   处理组 {len(treat)} 页（无数据 {len(miss)}）· 对照组 {len(control)} 页")
    if miss:
        print(f"   ⚠️ 处理组无数据（需人工确认是否仍达标）：{miss[:3]}")
    return 0


def compare(eid, gsc_path=None):
    cfg, _ = load_cfg(eid)
    bp = os.path.join(WS, "knowledge/experiments", f"{cfg['id']}-baseline.json")
    if not os.path.exists(bp):
        print("  ❌ 没有基线，先跑 baseline"); return 1
    b = json.load(open(bp, encoding="utf-8"))
    g = gsc_path or latest_gsc()
    m = page_metrics(g)
    def gain(rows):
        ds = []
        for u, old in rows.items():
            new = m.get(u)
            if not old or not new:
                continue
            ds.append(old["position"] - new["position"])   # 正值 = 位次改善
        return ds
    # 2026-12-05：同一份数据不能当"复测"——否则 +0.00 会被算成 FAIL。
    if os.path.basename(g) == b.get("baseline_from"):
        print(f"  ⛔ 复测数据与基线是同一份（{os.path.basename(g)}）→ 不下结论。")
        print("     等 28 天后拉新 GSC 再跑 compare。")
        return 0
    import datetime as _dt
    _start = cfg.get("started")
    if _start:
        _due = (_dt.date.fromisoformat(_start) + _dt.timedelta(days=cfg.get("window_days", 28))).isoformat()
        if _dt.date.today().isoformat() < _due:
            print(f"  ⏳ 未到复测日（{_due}）；今天 {_dt.date.today()} —— 可以看方向，但不判 PASS/FAIL。")
    t = gain(b["treatment"]); c = gain(b["control"])
    if not t or not c:
        print("  ⚠️ 数据不足（处理组或对照组无共同页），不下结论"); return 0
    tm, cm = statistics.median(t), statistics.median(c)
    th = cfg["thresholds"]
    print(f"  基线 {b['baseline_from']} → 现在 {os.path.basename(g)}")
    print(f"   处理组 {len(t)} 页 · 位次改善中位数 **{tm:+.2f}**")
    print(f"   对照组 {len(c)} 页 · 位次改善中位数 **{cm:+.2f}**")
    if tm >= th["treat_median_gain"] and (tm - cm) >= th["vs_control_gain"]:
        v = "PASS"
    elif tm >= th["treat_median_gain"]:
        v = "部分成立（对照也改善 → 可能有季节性）"
    elif tm < th["fail_below"]:
        v = "FAIL（内链在本站量级内无效，转参数页假设）"
    else:
        v = "未测出（0.5–1.5 位，样本不足）"
    print(f"   判定：**{v}**（阈值：改善≥{th['treat_median_gain']} 且优于对照≥{th['vs_control_gain']}）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["baseline", "compare"])
    ap.add_argument("--id", default="internal-links-2026-12")
    ap.add_argument("--gsc", default="", help="指定复测数据文件（默认取最新）")
    a = ap.parse_args()
    return baseline(a.id) if a.cmd == "baseline" else compare(a.id, a.gsc or None)


if __name__ == "__main__":
    sys.exit(main())
