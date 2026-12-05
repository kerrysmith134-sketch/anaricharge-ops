#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_manual_ingest.py — 把人工跑出来的 GEO 结果入库（带 per_query）

## 为什么
2026-12-03 发现 Perplexity 前端改版后脚本无法自动发起查询。
12-08 第 8 次采样改人工：用户在 `knowledge/data/geo-answers-<date>.md` 的表格里填
`cited_our / mentioned_our / top_domains`，本脚本读表 → 追加一条采样到
`08-execution/geo/geo-citations-ai-history.jsonl`（含 per_query，可算查询级命中率）。

## 规则（防止造假）
- 只认表格里**填了 `cited_our` 或 `mentioned_our`** 的行；空行视为"没跑"，不算样本
- `checked` = 实际填了的行数；若 < 5 条，仍然入库但标 `partial: true`
- 不推断：表格里没写就不猜

## 用法
  python3 scripts/knowledge/geo_manual_ingest.py --dry     # 只看会入库什么
  python3 scripts/knowledge/geo_manual_ingest.py           # 真写入
"""
import argparse, datetime as dt, io, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
HIST = os.path.join(WS, "08-execution/geo/geo-citations-ai-history.jsonl")


def parse(path):
    t = io.open(path, encoding="utf-8").read()
    rows = []
    for line in t.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        cid, cluster, q, cited, mentioned, doms = cells[:6]
        if not re.match(r"^Q\d+", cid):
            continue
        if cited == "" and mentioned == "":      # 没跑
            continue
        # 2026-12-04：区分「看了没有」与「没看到来源」：? → None（未知），不是 0。
        # 把 ? 当 0 会系统性低估被引率。
        def _tri(v):
            if v in ("?", "？", "unknown", "未知"):
                return None
            return 1 if v in ("1", "y", "Y", "是", "✅") else 0
        if doms.strip().lower() == "no_ai_answer":
            continue          # 该查询本就没有 AI 回答，不算样本
        rows.append({
            "id": cid, "cluster": cluster, "q": q,
            "cited": _tri(cited), "mentioned": _tri(mentioned),
            "top_domains": [d.strip() for d in doms.split(",") if d.strip()][:3],
        })
    # 2026-12-05：清单含「最小版(9)」与「完整版(20)」，同一 id 出现两次。
    # 按 id 去重，保留最后一次（若两处都填，取完整版那条）。
    _dedup = {}
    for _r in rows:
        _dedup[_r["id"]] = _r
    return list(_dedup.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--file", default=None)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    path = a.file or os.path.join(WS, f"knowledge/data/geo-answers-{a.date}.md")
    if not os.path.exists(path):
        print(f"  ❌ 找不到 {path}（先在表格里填结果）")
        return 2
    rows = parse(path)
    if not rows:
        print(f"  ❌ {os.path.basename(path)} 里没有已填写的行（cited_our / mentioned_our 都空）")
        return 1
    rec = {
        "checked_at": dt.datetime.now().isoformat(timespec="seconds"),
        "engine": "perplexity",
        "mode": "manual",
        # None = 未知（没看到来源），不计入分子，但单独计未知数
        "cited": sum(r["cited"] or 0 for r in rows),
        "mentioned": sum(r["mentioned"] or 0 for r in rows),
        "unknown_cited": sum(1 for r in rows if r["cited"] is None),
        "known_cited": sum(1 for r in rows if r["cited"] is not None),
        "checked": len(rows),
        "per_query": rows,
        "partial": len(rows) < 5,
    }
    print(f"  解析到 {len(rows)} 条已填行 · 被引 {rec['cited']} · 提及 {rec['mentioned']}"
          + ("（⚠️ partial：<5 条）" if rec["partial"] else ""))
    print(f"  {'[dry] 将追加到' if a.dry else '追加到'} {os.path.relpath(HIST, WS)}")
    if a.dry:
        print(json.dumps(rec, ensure_ascii=False, indent=1)[:600])
        return 0
    with open(HIST, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("  ✅ 已入库。接着跑：python3 scripts/knowledge/geo_ledger_check.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
