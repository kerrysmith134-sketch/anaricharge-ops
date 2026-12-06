#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""experiment_stats.py — 两组比例检验（实验判定用）

## 为什么
2026-12-06 反复在"看起来有差异"和"只是噪声"之间摇摆（30kW 1/8 vs 40kW 8/8 等）。
需要一把统一的尺子：给两组 k/n，输出比率、Wilson CI、两比例 z 检验、Fisher 精确检验。

## 用法
  python3 scripts/knowledge/experiment_stats.py --a 1 8 --b 17 19
  python3 scripts/knowledge/experiment_stats.py --a 8 120 --b 6 120     # 实验组/对照组点击数
输出：比率、95% CI、z、p（双尾）、Fisher p、以及「是否显著」的一句话结论
"""
import argparse, math, sys


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def fisher(a, b, c, d):
    from math import comb
    n = a + b + c + d

    def prob(x):
        return comb(a + b, x) * comb(c + d, a + c - x) / comb(n, a + c)
    p0 = prob(a)
    lo, hi = 0, min(a + b, a + c)
    return sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= p0 + 1e-12)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", nargs=2, type=int, required=True, metavar=("K", "N"), help="实验组 成功/总数")
    ap.add_argument("--b", nargs=2, type=int, required=True, metavar=("K", "N"), help="对照组 成功/总数")
    ap.add_argument("--label-a", default="A")
    ap.add_argument("--label-b", default="B")
    x = ap.parse_args()
    k1, n1 = x.a
    k2, n2 = x.b
    if n1 == 0 or n2 == 0:
        print("  ❌ 总数不能为 0"); return 2
    p1, p2 = k1 / n1, k2 / n2
    lo1, hi1 = wilson(k1, n1)
    lo2, hi2 = wilson(k2, n2)
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0.0
    z = (p2 - p1) / se if se else 0.0
    pz = math.erfc(abs(z) / math.sqrt(2))
    pf = fisher(k1, n1 - k1, k2, n2 - k2)

    print(f"  {x.label_a}: {k1}/{n1} = {p1:.1%}  （95% CI {lo1:.0%}–{hi1:.0%}）")
    print(f"  {x.label_b}: {k2}/{n2} = {p2:.1%}  （95% CI {lo2:.0%}–{hi2:.0%}）")
    print(f"  差值: {p2-p1:+.1%} · z={z:.2f} · 两比例双尾 p={pz:.4f} · Fisher p={pf:.4f}")
    if pz < 0.01:
        print("  ✅ 差异显著（p<0.01）")
    elif pz < 0.05:
        print("  ✅ 差异显著（p<0.05）")
    elif n1 < 8 or n2 < 8:
        print("  ⚠️ 不显著，且样本不足（n<8）→ 只写「未见差异（样本不足）」")
    else:
        print("  ⚠️ 不显著 → 写「未见显著差异」，不要写「无效」")
    return 0


if __name__ == "__main__":
    sys.exit(main())
