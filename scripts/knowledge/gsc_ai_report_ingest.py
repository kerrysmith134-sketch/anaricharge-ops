#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gsc_ai_report_ingest.py — 把人工抄的 GSC「生成式 AI 性能报告」写入台账

## 为什么
2026-12 起 GSC 提供 AI 点击/CTR（第一方聚合），但 **API 取不到**（卡 gsc_generative_ai_report_measures_geo /
gsc_ai_report_no_individual_queries）。所以只能月记一次人工抄数——那就要有模板 + 校验 + 台账，
否则几个月后无法比较「GEO 到底有没有变化」。

## 用法
  python3 scripts/knowledge/gsc_ai_report_ingest.py --file knowledge/data/gsc-ai-report-2026-12.md --dry
  python3 scripts/knowledge/gsc_ai_report_ingest.py --file knowledge/data/gsc-ai-report-2026-12.md

规则（防编数）：
- `availability: unavailable` → 记一条 unavailable（**不是 0**）
- available 时必须给 ai_impressions / ai_clicks / ai_ctr_pct 三个数字，缺一个就拒绝入库
- 同一月份重复 ingest → 覆盖该月记录（幂等）
"""
import argparse, datetime as dt, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
HIST = os.path.join(WS, "08-execution/geo/gsc-ai-history.jsonl")


def parse(p):
    t = open(p, encoding="utf-8").read()
    def grab(k):
        m = re.search(rf"^{k}:\s*(.+)$", t, re.M)
        return m.group(1).strip() if m else ""
    rec = {"month": grab("month"), "property": grab("property"),
           "captured_at": grab("captured_at"), "availability": grab("availability"),
           "note": grab("note")}
    num = {}
    for k in ("ai_impressions", "ai_clicks", "ai_ctr_pct"):
        v = grab(k)
        try:
            num[k] = float(v) if v else None
        except ValueError:
            num[k] = None
    rec.update(num)
    pages = re.findall(r"^\s*-\s*(/\S+)\s*\|\s*([0-9]+)\s*$", t, re.M)
    rec["top_pages"] = [{"page": u, "clicks": int(c)} for u, c in pages[:5]]
    groups = []
    gm = re.search(r"^query_groups:\s*\n((?:\s*-\s*.+\n?)+)", t, re.M)
    if gm:
        groups = [x.strip()[1:].strip() for x in gm.group(1).splitlines() if x.strip().startswith("-")]
    rec["query_groups"] = groups[:8]
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    rec = parse(a.file)
    if not rec["month"]:
        print("  ❌ 缺 month 字段"); return 2
    if rec["availability"] not in ("available", "unavailable"):
        print("  ❌ availability 必须是 available 或 unavailable"); return 2
    if rec["availability"] == "available":
        miss = [k for k in ("ai_impressions", "ai_clicks", "ai_ctr_pct") if rec.get(k) is None]
        if miss:
            print(f"  ❌ available 但缺数字：{miss}（没有就写 unavailable，不要留空）"); return 2
    rec["ingested_at"] = dt.datetime.now().isoformat(timespec="seconds")
    print(f"  {rec['month']} · {rec['availability']} · "
          f"AI 点击 {rec.get('ai_clicks')} / 展示 {rec.get('ai_impressions')} / CTR {rec.get('ai_ctr_pct')}%")
    if a.dry:
        print("  [dry] 不写入"); return 0
    rows = []
    if os.path.exists(HIST):
        rows = [json.loads(l) for l in open(HIST, encoding="utf-8") if l.strip()]
    rows = [r for r in rows if r.get("month") != rec["month"]] + [rec]
    rows.sort(key=lambda r: r.get("month") or "")
    os.makedirs(os.path.dirname(HIST), exist_ok=True)
    with open(HIST, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    back = [json.loads(l) for l in open(HIST, encoding="utf-8") if l.strip()]
    assert any(r["month"] == rec["month"] for r in back), "回读失败"
    print(f"  ✅ 已写入 {HIST}（共 {len(back)} 个月；回读校验通过）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
