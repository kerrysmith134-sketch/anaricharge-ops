#!/usr/bin/env python3
"""kpi_hygiene.py — GSC KPI 口径净化（2026-11-26）

问题：站点做了 301 合并后，GSC 仍会在一段时间内把展示/点击记在被 301 的旧 URL 上，
这些 URL 的位次通常很差 → 把加权平均位次拖坏，看起来像"全站在下滑"。

做法：用站点 _redirects 的 301 源路径做黑名单，页维度 KPI 计算前先剔除；
剔除数量单独输出，不藏。
"""
import os
import re

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REDIRECTS = os.path.join(WS, "06-site/anari-new-site/site/_redirects")


def redirect_sources():
    out = set()
    if not os.path.exists(REDIRECTS):
        return out
    for line in open(REDIRECTS, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[0].startswith("/") and parts[-1].startswith("301"):
            out.add(parts[0].rstrip("/") or "/")
    return out


def path_of(url):
    p = re.sub(r"^https?://[^/]+", "", url or "")
    return (p or "/").rstrip("/") or "/"


def split_redirected(pages):
    """返回 (kept_pages, excluded_pages)。URL 为 301 源的页从 KPI 中剔除。"""
    src = redirect_sources()
    kept, excluded = [], []
    for r in pages or []:
        url = r.get("url") or r.get("page") or ""
        (excluded if path_of(url) in src else kept).append(r)
    return kept, excluded


def totals(rows):
    t = sum((r.get("clicks") or 0) for r in rows)
    i = sum((r.get("impressions") or 0) for r in rows)
    pos = [((r.get("position") or 0), (r.get("impressions") or 0)) for r in rows if r.get("impressions")]
    w = sum(p * n for p, n in pos)
    n = sum(n for _, n in pos)
    return {
        "clicks": t,
        "impressions": i,
        "ctr": round((t / i * 100), 2) if i else 0.0,
        "avg_position_weighted": round(w / n, 2) if n else None,
        "pages": len(rows),
    }
