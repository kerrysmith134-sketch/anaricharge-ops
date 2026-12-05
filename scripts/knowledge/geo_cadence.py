#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_cadence.py — GEO 8 周采样协议：现在该不该采？

## 为什么需要它
2026-12-02 查历史发现：7 次采样挤在 13 天里（含同一天两次），之后断 5 天。
间隔不均 → 中位数没有统计意义，也分不清"没变化"和"没采到"。

## 协议（写死，不由人临时决定）
- 目标节奏：**每 7 天 1 次**，共 8 次（8 周）
- 允许窗口：距上次 ≥6.5 天即可采（避免卡在整 168 小时上永远采不到）
- 有效样本量 = 采样次数（不是 查询数×次数，见卡 correlated_observations_inflate_n）
- 判定（8 次后）：
  - 出现 ≥2 次被引 → 初步认为"开始被引"，转入"哪类查询/页面被引"的归因
  - 0–1 次 → 写"8 周内未观测到稳定被引（n=8，不足以否定）"，**不许说 GEO 无效**

用法：
  python3 scripts/knowledge/geo_cadence.py           # 是否该采
  python3 scripts/knowledge/geo_cadence.py --json
"""
import datetime as dt, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
HIST = os.path.join(WS, "08-execution/geo/geo-citations-ai-history.jsonl")
TARGET_RUNS = 8
MIN_GAP_DAYS = 6.5


def load():
    rows = []
    if os.path.exists(HIST):
        for line in open(HIST, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    # 2026-12-05：--extra 的额外复测不计入 8 周协议（避免第 9 次混入口径）
    return [r for r in rows if not r.get("extra")]


def main():
    rows = load()
    n = len(rows)
    now = dt.datetime.now()
    last = rows[-1]["checked_at"] if rows else None
    last_dt = dt.datetime.fromisoformat(last) if last else None
    gap_days = (now - last_dt).total_seconds() / 86400 if last_dt else None
    due = (last_dt is None) or (gap_days >= MIN_GAP_DAYS)
    remaining = max(0, TARGET_RUNS - n)
    out = {"runs": n, "target": TARGET_RUNS, "remaining": remaining,
           "last_checked_at": last, "gap_days": round(gap_days, 2) if gap_days is not None else None,
           "min_gap_days": MIN_GAP_DAYS, "due": due,
           "cited_total": sum(r.get("cited", 0) for r in rows)}
    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    print(f"  已采样 {n}/{TARGET_RUNS} 次 · 剩余 {remaining} 次")
    if last_dt:
        print(f"  上次 {last}（{gap_days:.1f} 天前）· 门槛 {MIN_GAP_DAYS} 天")
    else:
        print("  从未采样过")
    print(f"  累计被引 {out['cited_total']} 次（**注意**：有效样本 = 采样次数 {n}，不是 {n*9}）")
    if due and remaining > 0:
        next_due = now.strftime("%Y-%m-%d")
        print(f"\n  ✅ 该采了（{next_due}）：python3 scripts/metrics/geo_ai_layer.py --per-cluster 1")
    elif remaining == 0:
        print("\n  ⏹ 8 次采样已完成，进入判定：≥2 次被引 = 开始被引；0–1 次 = 未观测到稳定被引（不能说无效）")
    else:
        nd = last_dt + dt.timedelta(days=MIN_GAP_DAYS)
        print(f"\n  ⏳ 还不该采，最早 {nd.strftime('%Y-%m-%d %H:%M')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
