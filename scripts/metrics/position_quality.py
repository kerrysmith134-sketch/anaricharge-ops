#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""position_quality.py — 位次质量的「分簇 + 固定队列」口径（补加权均值的缺陷）

为什么要有这个脚本（2026-11-26）：
  全站「曝光加权位次」会被产能污染——markets pSEO 页每天新增，位次 40–70 的曝光占比上升，
  即使所有老页都进步，加权均值也会变差。11-26 归因（tech/2026-11-26-position-decline-attribution.md）
  证实：加权位次 +4.27 里 +4.09 来自曝光构成（mix），而 /blog/ 内容页同期 19.58→18.29（变好）。

口径（全部只读，不改任何站点文件）：
  1. 两组页面队列：both（两窗口都有曝光）/ entrants（仅近期）/ exits（仅对比期）
  2. both 队列的 加权位次 + 中位数位次（后者不被曝光结构放大）
  3. 按路径前缀分簇（/blog/ /markets/ /products/ /turnkey/ /solutions/ /cost/ 等）
  4. 品牌词剔除（anariev / anari energy / anaricharge）——查询维度，仅作参考，不当 KPI
  5. 自检：both 的位次变化 = 自身位次变化 + 曝光构成变化（三项必须对得上）

用法：
  python3 scripts/metrics/position_quality.py --recent /tmp/gsc-recent.json --prior /tmp/gsc-prior.json
  （两份文件来自 scripts/gsc_pull.py，页面维度；窗口各 7 天，dataState 一致）
输出：08-execution/metrics/position-quality-<date>.json（可用 --out 覆盖）
"""
import argparse
import datetime as dt
import json
import os
import re
import statistics

BRAND_RE = re.compile(r"anariev|anari energy|anaricharge", re.I)
PREFIXES = ["/blog/", "/markets/", "/products/", "/turnkey/", "/solutions/", "/cost/",
            "/regulations/", "/cases/", "/depot/", "/tools/", "/data/", "/academy/"]


def norm(u):
    u = u.replace("https://www.anaricharge.com", "").replace("http://anaricharge.com", "")
    return u if u.startswith("/") else "/" + u


def load(path):
    d = json.load(open(path))
    pages = {norm(r["page"]): {"i": r["impressions"], "c": r["clicks"], "p": r["position"]}
             for r in d.get("pages", [])}
    totals = d.get("page_totals", {})
    queries = d.get("queries", [])
    return pages, totals, queries


def wpos(pages, keys):
    den = sum(pages[k]["i"] for k in keys)
    if not den:
        return None
    return sum(pages[k]["i"] * pages[k]["p"] for k in keys) / den


def medpos(pages, keys):
    vals = [pages[k]["p"] for k in keys if pages[k]["i"] > 0]
    return statistics.median(vals) if vals else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--recent", required=True)
    ap.add_argument("--prior", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    R, rt, rq = load(a.recent)
    P, pt, pq = load(a.prior)
    both = set(R) & set(P)
    entrants = set(R) - set(P)
    exits = set(P) - set(R)

    def block(pages, totals, queries):
        brand = [q for q in queries if BRAND_RE.search(q["query"])]
        non = [q for q in queries if not BRAND_RE.search(q["query"])]
        return {
            "clicks": totals.get("clicks"),
            "impressions": totals.get("impressions"),
            "ctr_pct": totals.get("ctr"),
            "weighted_position": totals.get("avg_position_weighted"),
            "pages_with_impressions": len(pages),
            "brand_queries": {"rows": len(brand), "impressions": sum(q["impressions"] for q in brand),
                              "clicks": sum(q["clicks"] for q in brand)},
            "non_brand_queries": {"rows": len(non), "impressions": sum(q["impressions"] for q in non)},
        }

    res = {"generated": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
           "recent": block(R, rt, rq), "prior": block(P, pt, pq),
           "cohorts": {}, "prefixes": {}}

    for name, keys, use in [("both", both, R), ("entrants", entrants, R), ("exits", exits, P)]:
        if not keys:
            continue
        res["cohorts"][name] = {
            "pages": len(keys),
            "impressions": sum(use[k]["i"] for k in keys),
            "weighted_position": round(wpos(use, keys), 2),
            "median_position": round(medpos(use, keys), 2),
        }

    if both:
        rb, pb = wpos(R, both), wpos(P, both)
        imp_r = sum(R[k]["i"] for k in both)
        own = sum(R[k]["i"] * (R[k]["p"] - P[k]["p"]) for k in both) / imp_r
        mix = sum(R[k]["i"] * P[k]["p"] for k in both) / imp_r - pb
        res["decomposition_both"] = {
            "recent_weighted_position": round(rb, 2), "prior_weighted_position": round(pb, 2),
            "delta": round(rb - pb, 2), "own_position_change": round(own, 2),
            "impression_mix_effect": round(mix, 2), "check_sum": round(own + mix, 2),
        }

    for pref in PREFIXES:
        ks = [k for k in both if k.startswith(pref)]
        if not ks:
            continue
        res["prefixes"][pref] = {
            "pages": len(ks),
            "impressions_prior": sum(P[k]["i"] for k in ks),
            "impressions_recent": sum(R[k]["i"] for k in ks),
            "weighted_position_prior": round(wpos(P, ks), 2),
            "weighted_position_recent": round(wpos(R, ks), 2),
            "delta": round(wpos(R, ks) - wpos(P, ks), 2),
            "median_position_prior": round(medpos(P, ks), 2),
            "median_position_recent": round(medpos(R, ks), 2),
        }

    # 内容层判据：/blog/ 队列的位次变化（本脚本的核心用途）
    res["verdict"] = {
        "blog_delta": res["prefixes"].get("/blog/", {}).get("delta"),
        "markets_delta": res["prefixes"].get("/markets/", {}).get("delta"),
        "note": "位次目标只看 /blog/ 与成熟页固定队列；markets 与 /products 等商业页单列观察",
    }

    out = a.out or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                "08-execution", "metrics",
                                "position-quality-%s.json" % dt.date.today().isoformat())
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)

    print("== 总量 ==")
    for k in ("prior", "recent"):
        b = res[k]
        print(" %-6s clicks %s / imp %s / ctr %s%% / wpos %s" % (k, b["clicks"], b["impressions"], b["ctr_pct"], b["weighted_position"]))
    print("== 队列 ==")
    for name, c in res["cohorts"].items():
        print(" %-8s pages %-4d imp %-5d wpos %-6s median %s" % (name, c["pages"], c["impressions"], c["weighted_position"], c["median_position"]))
    d = res.get("decomposition_both", {})
    print("== both 分解 == recent %s vs prior %s → Δ%s = own %s + mix %s (check %s)" %
          (d.get("recent_weighted_position"), d.get("prior_weighted_position"), d.get("delta"),
           d.get("own_position_change"), d.get("impression_mix_effect"), d.get("check_sum")))
    print("== 分簇 ==")
    for pref, x in res["prefixes"].items():
        print(" %-14s pages %-3d imp %4d→%4d  wpos %6.2f→%6.2f (Δ%+.2f)  median %5.2f→%5.2f" %
              (pref, x["pages"], x["impressions_prior"], x["impressions_recent"],
               x["weighted_position_prior"], x["weighted_position_recent"], x["delta"],
               x["median_position_prior"], x["median_position_recent"]))
    print("== 品牌词（查询维度，仅参考）== prior %s imp / clicks %s ；recent %s imp / clicks %s" %
          (res["prior"]["brand_queries"]["impressions"], res["prior"]["brand_queries"]["clicks"],
           res["recent"]["brand_queries"]["impressions"], res["recent"]["brand_queries"]["clicks"]))
    print("verdict:", json.dumps(res["verdict"], ensure_ascii=False))
    print("out:", out)


if __name__ == "__main__":
    main()
