#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_verify.py — 队列级验证（比全站 KPI 更能判断「这次改动有没有用」）

## 为什么不用全站点击判定
我们日均点击 2 左右，14 天全站点击的波动远超真实效应。
而一个 5 页的队列，基线是它们自己的历史数据，信号更集中、可比较。

## 口径
- 队列定义：`knowledge/cohorts/<id>.json`（页面 + 每页基线展示/位次/点击 + 成功标准）
- 当前值：GSC 页面维度，取观察窗口（默认队列创建后 14 天内的可用数据）
- 判定：队列聚合 CTR ≥ 1.5% 或 队列点击 ≥2，且位次恶化 ≤3 位 → 队列有效

用法：
  python3 scripts/knowledge/cohort_verify.py --cohort knowledge/cohorts/2026-12.json
  python3 scripts/knowledge/cohort_verify.py --cohort ... --force   # 未到观察期也看
"""
import argparse, datetime as dt, json, os, re, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"


def run(args, timeout=300):
    try:
        r = subprocess.run(args, cwd=WS, capture_output=True, text=True, timeout=timeout)
        return (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return f"<err {e}>"


def pt_today():
    m = re.search(r"\d{4}-\d{2}-\d{2}", run(["bash", "-lc", "TZ=America/Los_Angeles date +%Y-%m-%d"]))
    return dt.date.fromisoformat(m.group(0)) if m else dt.date.today()


def summarize_segments(detail):
    """按位次段聚合（4–7 / 8–15 / 其他）；detail 元素为 (url, base_imp, cur_imp, base_pos, cur_pos, clicks)"""
    seg = {"4–7": [0, 0], "8–15": [0, 0], "其他": [0, 0]}
    for u, bi, ci, bp, cp, k in detail:
        key = "4–7" if bp and 4 <= bp <= 7 else ("8–15" if bp and 8 <= bp <= 15 else "其他")
        seg[key][0] += ci
        seg[key][1] += k
    return {k: {"impressions": v[0], "clicks": v[1],
                "ctr": (v[1] / v[0]) if v[0] else None} for k, v in seg.items() if v[0]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", default="knowledge/cohorts/2026-12.json")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    path = a.cohort if os.path.isabs(a.cohort) else os.path.join(WS, a.cohort)
    c = json.load(open(path, encoding="utf-8"))

    # 2026-12-02 修：观察期应从「执行日」起算，不是 cohort 创建日。
    # 原实现用 created_at（12-01）→ 到期 12-15，但执行拖到 12-13，12-15 只有 2 天数据。
    _w = c.get("window", {})
    created = dt.date.fromisoformat(_w.get("starts_at") or c.get("created_at") or "2026-12-01")
    observe = c.get("window", {}).get("observe_days", 14)
    due = dt.date.fromisoformat(c.get('verdict_schedule',{}).get('verdict_14d')) if c.get('verdict_schedule',{}).get('verdict_14d') else created + dt.timedelta(days=observe)
    today = pt_today()
    if today < due and not a.force:
        print(f"  ⏳ 队列观察期未满：创建 {created}，到期 {due}（还有 {(due-today).days} 天）")
        print("  → 现在只能看方向；判定请到期执行（--force 可预览）")
        return 0

    end = today - dt.timedelta(days=2)          # GSC T+2
    start = dt.date.fromisoformat(str(c["window"]["starts_at"])) if c["window"].get("starts_at") else created
    # 2026-12-02 修：窗口必须覆盖完整 observe_days 天；T+2 会把窗口压短（原实现 12-27 只够 12 天）
    _wen = c["window"].get("window_end")
    if _wen:
        window_end = dt.date.fromisoformat(_wen)
        if end < window_end:
            print(f"  ⛔ 数据未齐：需覆盖到 {window_end}（14 天），当前可用数据末日 {end}（还差 {(window_end-end).days} 天，GSC T+2）")
            print(f"  → 数据齐备日 {c.get('verdict_schedule',{}).get('verdict_14d')}；提前判定会让窗口缩水")
            return 0
        end = window_end
    if start > end:
        print(f"  ⏳ 尚无观察数据：观察窗口起点 {start} 晚于可用数据末日 {end}")
        print("  → 队列改动还没开始（或还没到 T+2 可用），判定需等数据积累")
        return 0
    out = os.path.join(WS, "08-execution/daily", f"gsc-cohort-{end}.json")
    if not os.path.exists(out):
        run(["python3", "scripts/gsc_pull.py", "--start", str(start), "--end", str(end), "--out", out])
    try:
        rows = {r["page"].replace("https://www.anaricharge.com", ""): r
                for r in json.load(open(out, encoding="utf-8")).get("pages", []) if r.get("page")}
    except Exception:
        rows = {}

    # 2026-12-04：排除页不计入聚合（原 14 页 → 现 11 页）
    pages = [p for p in c["pages"] if not p.get("excluded")]
    base_imp = sum(p.get("impressions_28d", 0) for p in pages)
    cur_imp = cur_clk = 0
    detail = []
    for p in pages:
        u = p["url"]
        r = rows.get(u) or rows.get(u.rstrip("/")) or {}
        i = r.get("impressions", 0); k = r.get("clicks", 0); pos = r.get("position")
        cur_imp += i; cur_clk += k
        detail.append((u, p.get("impressions_28d", 0), i, p.get("position"), pos, k))
    if cur_imp == 0:
        print("  ⏳ 观察窗口内这些页面没有展示数据（可能尚未改动或数据未到）")
        print("  → 结论：无数据，不能判定；请确认执行后再跑")
        return 0
    ctr = (cur_clk / cur_imp) if cur_imp else 0
    sc = c.get("success_criteria", {})
    ok_ctr = ctr >= sc.get("cohort_ctr_min", 0.015)
    ok_clicks = cur_clk >= sc.get("cohort_clicks_min", 2)
    pos_bad = any(pos and bp and pos - bp > sc.get("position_degrade_max", 3.0) for _, _, _, bp, pos, _ in detail)
    verdict = "PASS" if ((ok_ctr or ok_clicks) and not pos_bad) else "FAIL"

    print(f"  队列 {c['id']} · 观察 {start}~{end}（{observe} 天窗口）\n")
    # 按位次段聚合（4–7 / 8–15 / 其他）——合并成一个 CTR 会掩盖段间差异
    seg = {"4–7": [0, 0], "8–15": [0, 0], "其他": [0, 0]}
    for u, bi, ci, bp, cp, k in detail:
        key = "4–7" if bp and 4 <= bp <= 7 else ("8–15" if bp and 8 <= bp <= 15 else "其他")
        seg[key][0] += ci; seg[key][1] += k
    print("  | 位次段 | 当前展示 | 点击 | CTR |")
    print("  |---|---|---|---|")
    for k2, (i2, c2) in seg.items():
        if i2 == 0:
            continue
        print(f"  | {k2} | {i2} | {c2} | {c2/i2*100:.2f}% |")
    print()
    print("  | 页面 | 基线展示 | 当前展示 | 基线位次 | 当前位次 | 点击 |")
    print("  |---|---|---|---|---|---|")
    for u, bi, ci, bp, cp, k in detail:
        print(f"  | {u[:44]} | {bi} | {ci} | {bp} | {cp if cp else '—'} | {k} |")
    print(f"\n  队列聚合：展示 {cur_imp} · 点击 {cur_clk} · CTR {ctr*100:.2f}%")
    print(f"  成功标准：CTR ≥ {sc.get('cohort_ctr_min',0.015)*100:.1f}% 或 点击 ≥ {sc.get('cohort_clicks_min',2)}；位次恶化 ≤ {sc.get('position_degrade_max',3)}")
    print(f"  判定：**{verdict}**{'（位次恶化超阈值）' if pos_bad else ''}")
    if a.force:
        print("  ⚠️ --force 预览模式（不写台账）")
        return 0
    # 写回队列文件状态
    c["last_check"] = {"at": today.isoformat(), "window": f"{start}~{end}", "ctr": round(ctr, 4),
                       "clicks": cur_clk, "impressions": cur_imp, "verdict": verdict}
    json.dump(c, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ✅ 已写回 {os.path.relpath(path, WS)}")
    return 0 if verdict == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
