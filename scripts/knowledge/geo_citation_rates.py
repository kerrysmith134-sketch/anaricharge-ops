#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_citation_rates.py — 汇总重复采样，算每页被引率与 95% 置信区间（Wilson）

## 为什么
2026-12-06 教训：单次采样是二元假象；n=4 时 95% 区间 5%–70%，根本分辨不了两页。
本脚本把 `geo-repeat-samples.jsonl` 聚合成「k/n + Wilson 95% CI」，一眼看出**样本够不够**。

## 用法
  python3 scripts/knowledge/geo_citation_rates.py            # 打印 + 写 knowledge/experiments/geo-citation-rates.md
退出码：0
"""
import json, math, os, sys
from collections import defaultdict

WS = "/Users/kerrychu/anari-charge-website"
SRC = os.path.join(WS, "knowledge/experiments/geo-repeat-samples.jsonl")
OUT = os.path.join(WS, "knowledge/experiments/geo-citation-rates.md")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def main():
    if not os.path.exists(SRC):
        print("  ❌ 没有采样文件:", SRC); return 1
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8") if l.strip()]
    agg = defaultdict(lambda: {"k": 0, "n": 0, "rl": 0, "query": ""})
    for r in rows:
        a = agg[r["page"]]
        a["query"] = r.get("query") or a["query"]
        if r.get("low_retrieval"):
            a["rl"] += 1          # 少检索模式：只记数，不计入被引率分母
        elif r["verdict"] in ("cited", "not_cited"):
            a["n"] += 1; a["k"] += r["verdict"] == "cited"
        else:
            a["rl"] += 1

    lines = ["# GEO 被引率（重复采样 · Wilson 95% CI）\n",
             "> 由 `geo_citation_rates.py` 生成。**n<8 时不要下结论**（区间太宽）。\n",
             "| 页面 | 查询 | 被引 k/n | 被引率 | 95% CI | 限流/低检索 | 判读 |",
             "|---|---|---|---|---|---|---|"]
    for page, a in sorted(agg.items(), key=lambda x: -(x[1]["n"])):
        lo, hi = wilson(a["k"], a["n"])
        rate = (a["k"] / a["n"] * 100) if a["n"] else 0
        verdict = "样本不足（<8）" if a["n"] < 8 else ("区间不跨 50% → 可下结论" if (lo > 0.5 or hi < 0.5) else "仍无法区分 50%")
        lines.append(f"| `{page}` | {a['query']} | **{a['k']}/{a['n']}** | {rate:.0f}% | "
                     f"{lo*100:.0f}%–{hi*100:.0f}% | {a['rl']} | {verdict} |")
    lines.append("\n## 结论门槛\n- **每页 ≥8 次有效采样**才可表述被引率；<8 只写「k/n（样本不足）」\n"
                 "- 两页要判定「有差异」：需 CI 不重叠或做两比例检验\n")
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[3:]))
    print(f"\n  已写 {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
