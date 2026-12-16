#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""topic_demand_gate.py — 题材需求闸门（W6 写作前置，2026-11-27）

问题（2026-11-26 复核）：内容队列按「簇」（cluster）积累，选题的 `why` 引用的是
**簇内页面总展示**，不是**本主题的检索需求**。结果是条目在写作当天才发现：
冷气候主题全站 28 天只有 2 次展示、GSC 可见查询里一个 cold/−30 词都没有。
按 queue_review.py 的口径，这种题只会在上线 28 天后被历史数据证明是错的——
成本已经付掉了（一个零展示 URL）。

本闸门把判断提前到写作之前：用最近一次 GSC 拉取的**查询维度 + 页面维度**核对
「这个题有没有人在搜、站上是不是已经有页覆盖」。

用法
  python3 scripts/metrics/topic_demand_gate.py                     # 最新队列 + 最新 GSC
  python3 scripts/metrics/topic_demand_gate.py --queue <path> --gsc <path>
  python3 scripts/metrics/topic_demand_gate.py --json out.json --md out.md
  python3 scripts/metrics/topic_demand_gate.py --write             # 把 demand_check 写回队列
  python3 scripts/metrics/topic_demand_gate.py --strict            # 有 FAIL 时 exit 1

判定（写死在代码里，避免每次凭感觉）
  · 去重词（stopwords）剔除：ev / charging / station / charger / dc / fast / for / the …
  · focused = 查询命中 ≥2 个特征词 的展示合计；broad = 命中 ≥1 个 的展示合计
  · 覆盖 = 站内 slug/标题命中 ≥2 个特征词、且有展示的页
  · PASS    : focused ≥ FOCUSED_MIN 或 broad ≥ BROAD_MIN
  · REVIEW  : broad ≥ REVIEW_MIN（有信号但弱，需人工判断）
  · FAIL    : 其余 —— 不建新 URL；若已有页覆盖（覆盖页展示 ≥1），改为并入一节
  · 查询维度有匿名化损失（AGENTS §3：可见查询只覆盖约 41% 展示），所以 page 维度
    作为补充证据：若覆盖页展示 ≥ PAGE_STRONG，即使查询无命中也不判 FAIL，而判 REVIEW。

退出码：默认 0（只报告）；--strict 时有 FAIL → 1。
"""

import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
import math
from urllib.parse import urlsplit

WS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GSC_PROPERTY = "sc-domain:anaricharge.com"
MAX_GSC_SOURCE_AGE_DAYS = 7

STOP = set("""
ev evs charging charge charger chargers station stations dc fast ac
for the a an of in on to and or vs versus with without before after
which what why how when where who best top guide 2025 2026 2027
cost costs price prices per year month day start first new
market markets industry sector trend trends forecast analysis overview
opportunity opportunities priority priorities plan plans strategy
bess storage battery batteries system systems solution solutions
power energy market-side grid-side
project projects site sites need needs require requires
""".split())

FOCUSED_MIN = 5      # ≥2 特征词命中的展示
BROAD_MIN = 25       # ≥1 特征词命中的展示
SINGLE_MIN = 50   # 单特征词展示达到此值才值得人工看一眼
MIN_TRACE = 10    # 低于此值且无覆盖页 = 查无需求（冷气候主题实测 2 展示）
PAGE_STRONG = 20     # 覆盖页展示足够时降级为 REVIEW


def newest(pattern):
    files = sorted(glob.glob(os.path.join(WS, pattern)))
    return files[-1] if files else None



def newest_gsc(workspace=WS, now=None):
    """Choose the latest valid Anari snapshot by data-window end, then generation time."""
    files = [f for f in glob.glob(os.path.join(workspace, "08-execution", "gsc-*.json"))
             if re.fullmatch(r"gsc-\d{8}\.json", os.path.basename(f))]
    candidates = []
    for path in files:
        try:
            snapshot, _, _ = load_gsc(path, now=now)
            generated = _parse_timestamp(snapshot.get("generated_at"))
            end = dt.date.fromisoformat(snapshot["window"]["end"])
            candidates.append(((end, generated), path))
        except (OSError, ValueError, TypeError):
            continue
    return max(candidates, key=lambda item: item[0])[1] if candidates else None


def tokens(text):
    raw = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)?", str(text).lower())
    out = []
    for w in raw:
        for part in w.split("-"):
            if len(part) > 2 and part not in STOP and not part.isdigit():
                out.append(part)
    # 数字型特征（如 -30 / 2027）单独保留，避免被 isdigit 丢掉
    for w in re.findall(r"\d{2,4}", str(text)):
        if w not in out:
            out.append(w)
    return list(dict.fromkeys(out))


def path_of(url):
    parsed = urlsplit(str(url or ""))
    host = (parsed.hostname or "").lower()
    if parsed.scheme.lower() not in ("http", "https") or not host:
        return None
    if host != "anaricharge.com" and not host.endswith(".anaricharge.com"):
        return None
    return (parsed.path or "/").rstrip("/") or "/"


def _gsc_count(row, key):
    value = row.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("GSC row %s must be a non-negative integer" % key)
    return value


def _validate_gsc_row(row, kind):
    if not isinstance(row, dict):
        raise ValueError("GSC %s rows must be objects" % kind)
    key = "query" if kind == "query" else "page"
    if not isinstance(row.get(key), str) or not row[key].strip():
        raise ValueError("GSC %s row requires a non-empty %s" % (kind, key))
    if kind == "page" and path_of(row[key]) is None:
        raise ValueError("GSC page URL must belong to anaricharge.com or a subdomain")
    clicks = _gsc_count(row, "clicks")
    impressions = _gsc_count(row, "impressions")
    if clicks > impressions:
        raise ValueError("GSC row clicks cannot exceed impressions")
    position = row.get("position")
    if isinstance(position, bool) or not isinstance(position, (int, float)):
        raise ValueError("GSC row position must be numeric")
    if not math.isfinite(float(position)) or position < 0:
        raise ValueError("GSC row position must be finite and non-negative")


def _parse_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        stamp = dt.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (TypeError, ValueError, OverflowError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return stamp.astimezone(dt.timezone.utc)


def load_gsc(path, max_age_days=MAX_GSC_SOURCE_AGE_DAYS, now=None):
    """Load only the Anari property with a fresh snapshot and fresh complete window."""
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_age_days must be a non-negative integer")
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        raise ValueError("GSC snapshot must be a JSON object")
    if d.get("property") != GSC_PROPERTY:
        raise ValueError("GSC property must be %s; refusing cross-property demand data" % GSC_PROPERTY)
    if d.get("auth") != "ok":
        raise ValueError("GSC auth is not confirmed; demand is unknown, not zero")
    if d.get("gsc_error"):
        raise ValueError("GSC API error; refusing to interpret missing rows as zero: %s" % d["gsc_error"])
    method = d.get("method") or {}
    if not isinstance(method, dict):
        raise ValueError("GSC method metadata must be an object")
    if method.get("data_state") not in ("all", "final"):
        raise ValueError("GSC data_state is missing or unknown")
    if method.get("warning"):
        raise ValueError("GSC window is incomplete: %s" % method["warning"])
    window = d.get("window")
    if not isinstance(window, dict) or not window.get("start") or not window.get("end"):
        raise ValueError("GSC snapshot has no valid date window")
    try:
        start_date = dt.date.fromisoformat(window["start"])
        end_date = dt.date.fromisoformat(window["end"])
        property_today = dt.date.fromisoformat(method.get("property_today", ""))
    except (TypeError, ValueError):
        raise ValueError("GSC window and method.property_today must contain ISO dates") from None
    if start_date > end_date:
        raise ValueError("GSC window start is after end")
    if end_date >= property_today:
        raise ValueError("GSC window reaches property-local today; last days may be incomplete")
    window_age_days = (property_today - end_date).days
    if window_age_days > max_age_days:
        raise ValueError("GSC window end is stale (%d days; maximum %d)" % (window_age_days, max_age_days))
    generated = _parse_timestamp(d.get("generated_at"))
    reference = now or dt.datetime.now(dt.timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=dt.timezone.utc)
    else:
        reference = reference.astimezone(dt.timezone.utc)
    if generated is None:
        raise ValueError("GSC generated_at is missing or invalid")
    snapshot_age = (reference - generated).total_seconds() / 86400
    if snapshot_age < 0:
        raise ValueError("GSC generated_at is in the future")
    if snapshot_age > max_age_days:
        raise ValueError("GSC snapshot is stale (%.2f days; maximum %d)" % (snapshot_age, max_age_days))
    queries, pages = d.get("queries"), d.get("pages")
    if not isinstance(queries, list) or not isinstance(pages, list):
        raise ValueError("GSC snapshot must contain query and page arrays")
    for q in queries:
        _validate_gsc_row(q, "query")
    for p in pages:
        _validate_gsc_row(p, "page")
    merged = {}
    for p in pages:
        k = path_of(p["page"])
        e = merged.setdefault(k, {"imp": 0, "posw": 0.0, "clk": 0})
        e["imp"] += p.get("impressions", 0)
        e["clk"] += p.get("clicks", 0)
        e["posw"] += p.get("impressions", 0) * p.get("position", 0)
    return d, queries, merged


def distinctive(feats, queries, total_imp, share_max=0.25):
    """剔除「品类词」：如 bess 会命中该簇几乎所有查询，命中它不构成需求证据。
    规则：某词命中查询的展示占查询总展示 > share_max → 视为品类词剔除。"""
    keep = []
    for f in feats:
        hit = sum(q.get("impressions", 0) for q in queries if f in set(tokens(q.get("query", ""))))
        if total_imp and hit / total_imp <= share_max:
            keep.append(f)
    return keep


def score_item(item, queries, pages):
    slug = item.get("slug", "")
    primary = item.get("primary") or slug.replace("-", " ")
    feats_all = tokens(slug + " " + primary)
    total_imp = sum(q.get("impressions", 0) for q in queries)
    feats = distinctive(feats_all, queries, total_imp) or feats_all
    qhits = []
    focused = broad = 0
    for q in queries:
        raw_q = q.get("query", "")
        if len(raw_q) > 100:      # 明显不是真实检索词（GSC 偶发的问卷式字符串）
            continue
        qt = set(tokens(raw_q))
        n = len(qt & set(feats))
        if n >= 1:
            imp = q.get("impressions", 0)
            broad += imp
            if n >= 2:
                focused += imp
            qhits.append((imp, n, q.get("position", 0), q.get("query", "")))
    qhits.sort(reverse=True)

    cov = []
    for u, e in pages.items():
        ut = set(tokens(u))
        n = len(ut & set(feats))
        if n >= 2 and e["imp"] > 0:
            cov.append({"url": u, "impressions": e["imp"],
                        "position": round(e["posw"] / e["imp"], 1) if e["imp"] else None})
    cov.sort(key=lambda x: -x["impressions"])
    cov_imp = sum(c["impressions"] for c in cov)

    if focused >= FOCUSED_MIN:
        verdict = "PASS"            # 至少两个特征词共现，且有量
    elif focused >= 1:
        verdict = "REVIEW"          # 只有一次共现：信号弱，人工判断
    elif broad >= SINGLE_MIN:
        verdict = "REVIEW"          # 单特征词有量，但不构成主题需求证据
    elif cov_imp >= PAGE_STRONG:
        verdict = "REVIEW"          # 查询无命中但站内已有覆盖页在拿展示：并入，不新建
    elif broad >= MIN_TRACE:
        verdict = "REVIEW"          # 只有微弱痕迹：可写，但优先级最低
    else:
        verdict = "FAIL"

    return {
        "slug": slug,
        "primary": primary,
        "features": feats,
        "features_all": feats_all,
        "focused_impressions": focused,
        "broad_impressions": broad,
        "top_queries": [{"query": t[3], "impressions": t[0], "position": t[2]} for t in qhits[:3]],
        "coverage": cov[:3],
        "coverage_impressions": cov_imp,
        "verdict": verdict,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", default=None)
    ap.add_argument("--gsc", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--md", default=None)
    ap.add_argument("--write", action="store_true", help="把 demand_check 写回队列 JSON")
    ap.add_argument("--strict", action="store_true", help="有 FAIL 时 exit 1")
    a = ap.parse_args()

    qpath = a.queue or newest("08-execution/weekly/content-queue-*.json")
    gpath = a.gsc or newest_gsc()
    if not qpath or not gpath:
        sys.exit("缺队列或 GSC 拉取文件")
    q = json.load(open(qpath))
    g, queries, pages = load_gsc(gpath)
    win = g.get("window", {})

    rows = []
    seen = set()
    skipped_no_slug = skipped_dup = 0
    for it in q.get("items", []):
        if it.get("status") in ("done", "merged"):
            continue
        # 2026-12-16 real-data fix: the merged queue contains non-new-page rows
        # without slug (title-fix / internal-links) and the same slug twice
        # (two actions on one page). Demand rows are per-slug, so skip both
        # rather than emitting blank/duplicate slugs that break the downstream
        # commercial_topic_priority join ("duplicate demand slug").
        slug = str(it.get("slug") or "").strip()
        if not slug:
            skipped_no_slug += 1
            continue
        if slug in seen:
            skipped_dup += 1
            continue
        seen.add(slug)
        r = score_item(it, queries, pages)
        r["queue_status"] = it.get("status")
        rows.append(r)
    if skipped_no_slug or skipped_dup:
        print(f"skipped: no-slug {skipped_no_slug} · duplicate-slug {skipped_dup}")

    print(f"queue : {os.path.basename(qpath)}")
    print(f"gsc   : {os.path.basename(gpath)}  window {win.get('start')}..{win.get('end')}  "
          f"queries {len(queries)}  pages {len(pages)}")
    print()
    print(f"{'verdict':8s} {'focused':>7s} {'broad':>6s} {'cov_imp':>7s}  item")
    for r in rows:
        print(f"{r['verdict']:8s} {r['focused_impressions']:7d} {r['broad_impressions']:6d} "
              f"{r['coverage_impressions']:7d}  {r['slug']} [{r['queue_status']}]")
        for h in r["top_queries"]:
            print(f"           · {h['impressions']:3d} imp pos {h['position']:4.1f}  {h['query']}")
        for c in r["coverage"]:
            print(f"           ↳ covered by {c['url']} ({c['impressions']} imp, pos {c['position']})")

    fails = [r for r in rows if r["verdict"] == "FAIL"]
    print()
    print(f"PASS {sum(r['verdict']=='PASS' for r in rows)} · REVIEW "
          f"{sum(r['verdict']=='REVIEW' for r in rows)} · FAIL {len(fails)}")

    if a.write:
        by_slug = {r["slug"]: r for r in rows}
        for it in q.get("items", []):
            r = by_slug.get(it.get("slug"))
            if not r:
                continue
            it["demand_check"] = {
                "checked": g.get("generated_at", "")[:10] or "unknown",
                "verdict": r["verdict"],
                "focused_impressions": r["focused_impressions"],
                "broad_impressions": r["broad_impressions"],
                "coverage_impressions": r["coverage_impressions"],
                "top_query": (r["top_queries"][0]["query"] if r["top_queries"] else None),
                "gate": "scripts/metrics/topic_demand_gate.py",
            }
        json.dump(q, open(qpath, "w"), ensure_ascii=False, indent=1)
        open(qpath, "a").write("\n")
        print(f"wrote demand_check → {os.path.basename(qpath)}")

    if a.json:
        json.dump({"schema_version": "topic-demand-gate-v1", "generated_at": g.get("generated_at"), "window": win,
                    "source_quality": {"auth": g.get("auth"), "property": g.get("property"),
                                       "data_state": (g.get("method") or {}).get("data_state"),
                                       "property_tz": (g.get("method") or {}).get("property_tz"),
                                       "property_today": (g.get("method") or {}).get("property_today"),
                                       "warning": (g.get("method") or {}).get("warning")},
                    "query_count": len(queries), "page_count": len(pages), "queue": qpath, "gsc": gpath, "rows": rows},
                  open(a.json, "w"), ensure_ascii=False, indent=1)
        print(f"json → {a.json}")

    if a.md:
        with open(a.md, "w") as f:
            f.write(f"# 选题需求闸门 · {os.path.basename(qpath)}\n\n")
            f.write(f"- GSC：`{os.path.basename(gpath)}`，窗口 {win.get('start')}..{win.get('end')}\n\n")
            f.write("| verdict | focused | broad | coverage | item |\n|---|---|---|---|---|\n")
            for r in rows:
                f.write(f"| {r['verdict']} | {r['focused_impressions']} | {r['broad_impressions']} | "
                        f"{r['coverage_impressions']} | {r['slug']} |\n")
        print(f"md → {a.md}")

    if a.strict and fails:
        sys.exit(1)


if __name__ == "__main__":
    main()
