#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""content_watch.py — 维护模式的内容巡检器（2026-11-28）

背景：2026-11-28 起内容线进入维护模式（见 08-execution/decisions/2026-11-28-content-maintenance-mode.md）：
停止新增页面，改为观测四簇的位次/展示/点击，等外部权威把「有承接页但排不上去」的题推上去。

用法
  python3 scripts/metrics/content_watch.py --seed        # 用最新 GSC 建/覆盖基线
  python3 scripts/metrics/content_watch.py               # 与基线对比
  python3 scripts/metrics/content_watch.py --gsc <path>  # 指定 GSC 拉取文件

口径
  · 页面维度（AGENTS §3 铁律）；http/https 与 www 变体按 path 合并
  · 位次用展示加权平均；位次越小越好，Δ<0 = 改善
  · 只报告，不改站点、不发外链
退出码：0（无回归） / 2（有页面位次恶化 ≥20% 或展示下降 ≥30%）
"""

import argparse
import glob
import json
import os
import re
import sys

WS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASE = os.path.join(WS, "ops", "content-watch-baseline.json")

CLUSTERS = {
    "maintenance": [
        "/blog/ev-charging-station-maintenance",
        "/blog/ev-charger-maintenance-contracts",
        "/blog/dc-fast-charger-maintenance-cost",
    ],
    "condo": [
        "/blog/apartment-condo-ev-charging-roi",
        "/blog/condo-ev-charging-guide",
    ],
    "bess": [
        "/blog/bess-valuation-software",
        "/blog/bess-operations-maintenance",
    ],
    "franchise": [
        "/blog/ev-charging-station-franchise-profit",
    ],
    "inlink_experiment": [
        "/markets/kazakhstan",
        "/markets/georgia",
        "/cases/cold-climate",
        "/blog/ccs1-vs-ccs2-nacs-connector-guide",
        "/blog/dc-fast-charger-maintenance-cost",
    ],
}
ALL = sorted({u for v in CLUSTERS.values() for u in v})


def newest_gsc():
    files = [f for f in glob.glob(os.path.join(WS, "08-execution", "gsc-*.json"))
             if re.fullmatch(r"gsc-\d{8}\.json", os.path.basename(f))]
    return sorted(files)[-1] if files else None


def path_of(url):
    p = re.sub(r"^https?://(?:www\.)?anaricharge\.com", "", url)
    return (p.rstrip("/") or "/")


def load(path):
    d = json.load(open(path))
    m = {}
    for p in d.get("pages") or []:
        k = path_of(p["page"])
        e = m.setdefault(k, {"imp": 0, "posw": 0.0, "clk": 0})
        e["imp"] += p.get("impressions", 0)
        e["clk"] += p.get("clicks", 0)
        e["posw"] += p.get("impressions", 0) * p.get("position", 0)
    for u, e in m.items():
        e["pos"] = round(e["posw"] / e["imp"], 1) if e["imp"] else None
        e.pop("posw", None)
    return d, m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsc", default=None)
    ap.add_argument("--seed", action="store_true")
    ap.add_argument("--seed-queries", action="store_true",
                    help="只把当前 top50 查询写进已有基线（不重置页面基线）")
    a = ap.parse_args()

    gpath = a.gsc or newest_gsc()
    if not gpath:
        sys.exit("找不到 GSC 拉取文件")
    d, cur = load(gpath)
    win = d.get("window", {})

    if a.seed_queries:
        if not os.path.exists(BASE):
            sys.exit("还没有基线：先跑 --seed")
        base = json.load(open(BASE))
        base["queries"] = [{"query": q["query"], "imp": q["impressions"], "pos": q.get("position")}
                           for q in (d.get("queries") or [])[:50]]
        base["queries_seeded"] = d.get("generated_at", "")[:10]
        json.dump(base, open(BASE, "w"), ensure_ascii=False, indent=1)
        open(BASE, "a").write("\n")
        print(f"queries seeded into baseline: {len(base['queries'])} (from {os.path.basename(gpath)})")
        return

    if a.seed:
        base = {
            "seeded": d.get("generated_at", "")[:10],
            "gsc": os.path.basename(gpath),
            "window": win,
            "pages": {u: cur.get(u, {"imp": 0, "pos": None, "clk": 0}) for u in ALL},
        }
        os.makedirs(os.path.dirname(BASE), exist_ok=True)
        json.dump(base, open(BASE, "w"), ensure_ascii=False, indent=1)
        open(BASE, "a").write("\n")
        print(f"baseline seeded → {BASE}")
        print(f"  gsc {os.path.basename(gpath)} · window {win.get('start')}..{win.get('end')} · pages {len(ALL)}")
        return

    if not os.path.exists(BASE):
        sys.exit("还没有基线：先跑 --seed")
    base = json.load(open(BASE))
    print(f"baseline {base['seeded']} ({base['gsc']})  vs  now {os.path.basename(gpath)} "
          f"({win.get('start')}..{win.get('end')})")
    print()

    flagged = set()
    for cluster, urls in CLUSTERS.items():
        print(f"== {cluster}")
        print(f"  {'page':52s} {'imp':>5s} {'Δimp':>6s} {'pos':>6s} {'Δpos':>6s} {'clk':>4s}")
        for u in urls:
            b = base["pages"].get(u, {})
            c = cur.get(u, {"imp": 0, "pos": None, "clk": 0})
            bimp, bpos = b.get("imp", 0), b.get("pos")
            dimp = c["imp"] - bimp
            dpos = (round(c["pos"] - bpos, 1)
                    if (c.get("pos") is not None and bpos is not None) else None)
            pos_better = (dpos is not None and bpos and dpos / bpos <= -0.15)
            pos_worse = (dpos is not None and bpos and dpos / bpos >= 0.2)
            bclk = b.get("clk", 0)
            clk_worse = c["clk"] < bclk
            imp_worse = bool(bimp and dimp / bimp <= -0.3)
            # 2026-12-10：位次/展示是聚合值，会随查询组合变化而抖动（实例见
            # 08-execution/tech/2026-12-08-watch-regression-diagnosis.md）。只有点击同步恶化，
            # 或展示腰斩且位次同时变差，才算回归；否则只报信息，不置退出码 2。
            flag = ""
            if pos_worse:
                if clk_worse or imp_worse:
                    flag = " ⚠ 位次恶化"
                    flagged.add(u)
                else:
                    flag = " ℹ 位次波动（展示/点击未降）"
            if imp_worse:
                if pos_better and not clk_worse:
                    # 展示收窄但位次明显改善：不是回归，是排名集中（CTR 通常上升）
                    flag += " ℹ 展示收窄·位次改善"
                elif clk_worse:
                    flag += " ⚠ 展示下降"
                    flagged.add(u)
                else:
                    flag += " ℹ 展示收窄（点击未降）"
            print(f"  {u:52s} {c['imp']:5d} {dimp:+6d} "
                  f"{(c['pos'] if c['pos'] is not None else '-'):>6} "
                  f"{(f'{dpos:+.1f}' if dpos is not None else '-'):>6} {c['clk']:4d}{flag}")
        print()

    bq = {x["query"]: x for x in base.get("queries") or []}
    if bq:
        movers = []
        for q in d.get("queries") or []:
            if q["query"] not in bq:
                continue
            d_imp = q["impressions"] - bq[q["query"]]["imp"]
            if abs(d_imp) >= 10:
                movers.append((d_imp, q["query"], bq[q["query"]]["imp"], q["impressions"],
                               q.get("position")))
        movers.sort()
        if movers:
            print("== 查询变动（|Δ展示| ≥10，基线 top50 内）")
            for d_imp, name, old, new, pos in movers[:8]:
                print(f"  {d_imp:+5d}  {old:4d} → {new:4d}  pos {pos if pos is not None else '-':>5}"
                      f"  {name[:70]}")
            print()
    else:
        print("(基线无查询快照；跑一次 --seed-queries 后即可对比查询级变动)\n")

    print(f"回归信号：{len(flagged)}")
    if flagged:
        for u in sorted(flagged):
            print(f"  - {u}")
    sys.exit(2 if flagged else 0)


if __name__ == "__main__":
    main()
