#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""power_analysis.py — 我们的验证到底能测出多大的效果（统计功效）

## 为什么必须做
12-28 的队列验证用「CTR ≥1.5% 或 点击 ≥2」当成功标准。但在日均点击 2 的站点上，
这个标准可能既不敏感（真有效也测不出）也不特异（没效果也会偶尔通过）。
**不知道功效的验证，比不验证更危险**——它会给出确定的错答案。

## 方法
把点击视为泊松过程（低计数场景的标准近似）：
- 期望点击 λ = 曝光 × 真实 CTR
- 判据「观察点击 ≥ 阈值」的通过概率 = 1 - P(X < 阈值)
- 两类错误：
  - 假阳性：真实 CTR 低（如 0.5%）时仍通过
  - 假阴性：真实 CTR 达标（如 1.5%）时没通过

用法：
  python3 scripts/knowledge/power_analysis.py                 # 用当前队列参数
  python3 scripts/knowledge/power_analysis.py --impressions 178 --threshold 2
"""
import argparse, json, math, os, sys

WS = "/Users/kerrychu/anari-charge-website"


def pois_cdf(k, lam):
    """P(X <= k)"""
    s = 0.0
    for i in range(0, k + 1):
        s += math.exp(-lam) * lam ** i / math.factorial(i)
    return s


def p_at_least(k, lam):
    return 1 - pois_cdf(k - 1, lam)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--impressions", type=float, default=None, help="观察期曝光")
    ap.add_argument("--threshold", type=int, default=None, help="判据点击阈值")
    ap.add_argument("--cohort", default="knowledge/cohorts/2026-12.json")
    a = ap.parse_args()

    imp = a.impressions
    thr = a.threshold
    if imp is None or thr is None:
        try:
            c = json.load(open(os.path.join(WS, a.cohort), encoding="utf-8"))
            # 2026-12-04：只算未排除页（排除 3 页后主判 8→7）
            base_imp = sum(p.get("impressions_28d", 0) for p in c["pages"]
                           if not p.get("excluded"))
            days = c.get("window", {}).get("observe_days", 14)
            imp = imp or base_imp / 28 * days
            thr = thr if thr is not None else c.get("success_criteria", {}).get("cohort_clicks_min", 2)
        except Exception:
            imp, thr = 178, 2

    print(f"  参数：观察期曝光 ≈ {imp:.0f} · 通过判据 = 点击 ≥ {thr}\n")
    print("  | 真实 CTR | 期望点击 λ | 通过概率 | 说明 |")
    print("  |---|---|---|---|")
    rows = []
    for ctr in (0.005, 0.01, 0.015, 0.02, 0.03, 0.05):
        lam = imp * ctr
        p = p_at_least(thr, lam)
        note = ""
        if p >= 0.8:
            note = "能测出"
        elif p <= 0.3:
            note = "基本测不出"
        rows.append((ctr, lam, p, note))
        print(f"  | {ctr*100:.1f}% | {lam:.2f} | {p*100:.0f}% | {note} |")

    fp = p_at_least(thr, imp * 0.005)
    fn = 1 - p_at_least(thr, imp * 0.015)
    print(f"\n  判据「≥{thr} 点击」的两类错误：")
    print(f"   假阳性（真实 CTR 0.5% 却通过）：{fp*100:.0f}%")
    print(f"   假阴性（真实 CTR 1.5% 却没通过）：{fn*100:.0f}%")

    # 需要多长时间/多少曝光才能可靠测出 1.5%
    need_imp = None
    for d in range(14, 120, 7):
        cand = imp / 14 * d
        if p_at_least(thr, cand * 0.015) >= 0.8:
            need_imp = (d, cand)
            break
    if need_imp:
        print(f"\n  要在 1.5% 真 CTR 下有 80% 把握测出，需要观察 ≈ {need_imp[0]} 天（曝光 ≈ {need_imp[1]:.0f}）")
        print("  → 若 14 天不够，应延长观察窗或扩大队列，而不是降低判据（降低判据只会提高假阳性）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
