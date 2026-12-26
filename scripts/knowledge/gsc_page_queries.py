#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gsc_page_queries.py — 拉「页面 × 查询」维度，判断某页的点击潜力

## 为什么
GSC 常规拉取把 page 与 query 分成两份数据，**本地无法把查询归到页面**（2026-12-06 发现）。
于是「页面均位 13.5、0 点击」会被误读成"改标题就能拿点击"——实际那 376 次展示多来自位次 40–85 的长尾查询。

只有 API 支持 `dimensions=['page','query']` 才能拿到真实归因。本脚本补这个能力。

## 用法
  python3 scripts/knowledge/gsc_page_queries.py --page /blog/ev-charger-maintenance-contracts \
      --start 2026-11-02 --end 2026-11-29
  python3 scripts/knowledge/gsc_page_queries.py --top 10            # 按展示排前 10 页逐页分析
输出：每页 top 查询（展示/点击/位次）+ 判读（点击机会是否成立）
"""
import argparse, json, os, sys

OPS_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE_WS_ENV = "ANARICHARGE_SITE_WORKSPACE"


def site_workspace_from_env(environ=None):
    environ = os.environ if environ is None else environ
    value = (environ.get(SITE_WS_ENV) or "").strip()
    return os.path.abspath(os.path.expanduser(value)) if value else OPS_ROOT


def cache_path(output=None, environ=None):
    if output:
        return os.path.abspath(os.path.expanduser(output))
    return os.path.join(site_workspace_from_env(environ), "08-execution", "daily",
                        "gsc-page-queries.json")


sys.path.insert(0, os.path.join(OPS_ROOT, "scripts"))
import gsc_pull  # noqa: E402


def fetch(start, end):
    rows = gsc_pull.gsc(["page", "query"], start, end, row_limit=20000)
    out = []
    for r in rows:
        keys = r.get("keys") or []
        if len(keys) < 2:
            continue
        out.append({"page": keys[0].replace("https://www.anaricharge.com", ""),
                    "query": keys[1],
                    "clicks": r.get("clicks", 0),
                    "impressions": r.get("impressions", 0),
                    "position": round(r.get("position", 0.0), 1)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", default="")
    ap.add_argument("--top", type=int, default=0, help="按展示排前 N 页逐页分析")
    ap.add_argument("--start", default="")
    ap.add_argument("--end", default="")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--out", default="", help="输出 JSON 路径；默认写入工作区缓存")
    a = ap.parse_args()
    cache = cache_path(a.out or None)

    if a.refresh or not os.path.exists(cache):
        import datetime as dt
        end = a.end or (dt.date.today() - dt.timedelta(days=2)).isoformat()
        start = a.start or (dt.date.today() - dt.timedelta(days=30)).isoformat()
        print(f"  拉取 page×query 维度 {start} ~ {end} …")
        rows = fetch(start, end)
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        json.dump({"start": start, "end": end, "rows": rows}, open(cache, "w", encoding="utf-8"),
                  ensure_ascii=False)
        print(f"  ✅ 缓存 {len(rows)} 行 → {cache}")
    else:
        rows = json.load(open(cache, encoding="utf-8"))["rows"]
        print(f"  使用缓存（{len(rows)} 行）；加 --refresh 重新拉")

    # 2026-12-06：page×query 维度被 GSC 隐私阈值过滤（实测只覆盖总展示的 ~44%、点击 6/70）
    # → 对低流量页可能只看到一小部分，判读必须带这个警告，否则会误判"没有点击机会"。
    cov = None
    latest = None
    site_ws = site_workspace_from_env()
    for f in sorted(__import__("glob").glob(os.path.join(site_ws, "08-execution/daily/gsc-2*.json")),
                    key=os.path.getmtime):
        latest = f
    if latest:
        d = json.load(open(latest, encoding="utf-8"))
        tot = sum(x["impressions"] for x in (d.get("pages") or []))
        mine = sum(x["impressions"] for x in rows)
        if tot:
            cov = mine / tot * 100
    print(f"  ⚠️ page×query 仅覆盖全站展示的 {cov:.0f}%（GSC 隐私过滤）→ 低流量页可能只看到一小部分"
          if cov else "  ⚠️ 无法计算覆盖率")

    by_page = {}
    for r in rows:
        by_page.setdefault(r["page"], []).append(r)

    if a.top:
        pages = sorted(by_page.items(), key=lambda kv: -sum(x["impressions"] for x in kv[1]))[: a.top]
    elif a.page:
        p = a.page if a.page.startswith("/") else "/" + a.page
        pages = [(p, by_page.get(p, []))]
    else:
        print("  需要 --page 或 --top"); return 2

    for p, qs in pages:
        if not qs:
            print(f"\n  {p}：该窗口无数据"); continue
        qs = sorted(qs, key=lambda x: -x["impressions"])
        imp = sum(x["impressions"] for x in qs); clk = sum(x["clicks"] for x in qs)
        near = [x for x in qs if x["position"] <= 20 and x["impressions"] >= 3]
        print(f"\n  {p} · 展示 {imp} · 点击 {clk}")
        for x in qs[:5]:
            print(f"     {x['query'][:52]:<52} 展示 {x['impressions']:>3} 位 {x['position']:>5.1f}")
        top3 = [x for x in qs if x["position"] <= 3 and x["impressions"] >= 5]
        absorbed = [x for x in top3 if x["clicks"] == 0]
        if near:
            print(f"     → 位次 ≤20 且展示 ≥3 的查询 {len(near)} 个：**有点击机会**")
        else:
            print("     → 无「位次 ≤20 且展示 ≥3」的查询：**当前展示多来自后段位次，改标题大概率无收益**")
        if absorbed:
            print(f"     ⚠️ 其中 {len(absorbed)} 个查询位次 ≤3、展示 ≥5 却 **0 点击** → 疑似被 AI 概览/精选摘要吸收：")
            for x in absorbed[:3]:
                print(f"        · {x['query'][:50]}（位 {x['position']:.1f}，{x['impressions']} 展示，0 点击）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
