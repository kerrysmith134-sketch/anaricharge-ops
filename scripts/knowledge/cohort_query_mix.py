#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_query_mix.py — 判定日之前：主判页的「查询类型」分层

## 为什么（对应卡片 high_position_zero_clicks_serp）
12-28 若主判 FAIL，第一件事不是宣布「公式无效」，而是看这些页的曝光来自什么查询：
- 问句型/信息型（AI 概览常吸走点击）→ 点击天花板受外部限制
- 品牌词（导航型）→ 点击无意义
- 长尾意图词 + 位次 9–15 → 才是「标题没接住意图」，改 title 才有用

## 做法
用 GSC page+query 维度拉观察窗口数据，按页输出 top 查询与类型判据（启发式，标注为推断）。

用法：
  python3 scripts/knowledge/cohort_query_mix.py --start 2026-12-13 --end 2026-12-26
退出码：0；数据不足打印原因
"""
import argparse, json, os, re, sys

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from workspace_config import resolve_workspace  # noqa: E402

WS = str(resolve_workspace())
import gsc_pull as gp  # noqa: E402

BRAND = ("anari", "安纳瑞", "anariev")
QSTART = ("how ", "what ", "why ", "when ", "which ", "who ", "is ", "are ", "does ", "can ")


def classify(q):
    ql = q.lower()
    if any(b in ql for b in BRAND):
        return "brand"
    if ql.startswith(QSTART) or ql.endswith("?") or re.search(r"\b(cost|price|vs|review|best)\b", ql):
        return "intent_or_question"
    return "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-12-13")
    ap.add_argument("--end", default="2026-12-26")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--zero-click", action="store_true",
                    help="零点击模式：从最新 GSC 找展示≥min-imp 且 0 点击的页")
    ap.add_argument("--min-imp", type=int, default=20)
    ap.add_argument("--json-out", default="08-execution/daily/cohort-query-mix.json")
    a = ap.parse_args()
    c = json.load(open(os.path.join(WS, "knowledge/cohorts/2026-12.json"), encoding="utf-8"))
    if a.zero_click:
        # 2026-12-05 新增：不限于队列页——从最新 GSC 文件里找「展示≥阈值且零点击」的页，
        # 批量判断它们是「标题问题」还是「AI 概览型/导航型」（对应卡 high_position_zero_clicks_serp）
        import glob as _g
        _fs = [f for f in _g.glob(os.path.join(WS, "08-execution/daily/gsc-*.json"))
               if os.path.basename(f).replace("gsc-", "").replace(".json", "").isdigit()]
        _fs.sort(key=os.path.getmtime)
        _latest = max(_fs, key=os.path.getmtime) if _fs else None
        if not _latest:
            print("  ❌ 找不到 GSC 文件")
            return 1
        d = json.load(open(_latest, encoding="utf-8"))
        pages = [r["page"].replace("https://www.anaricharge.com", "")
                 for r in (d.get("pages") or [])
                 if (r.get("impressions") or 0) >= a.min_imp and (r.get("clicks") or 0) == 0]
        a.start, a.end = (d.get("window") or {}).get("start"), (d.get("window") or {}).get("end")
        print(f"  零点击模式：用 {os.path.basename(_latest)} 的窗口 {a.start}~{a.end}"
              f" · 展示≥{a.min_imp} 且 0 点击的页 {len(pages)} 个")
    else:
        pages = [p["url"] for p in c["pages"] if p.get("patch") and not p.get("excluded")
                 and p["url"] in c["primary_group"]["pages"]]
    rows = gp.gsc(["page", "query"], a.start, a.end, row_limit=5000)
    by = {}
    for r in rows:
        u = r["keys"][0].replace("https://www.anaricharge.com", "")
        if u not in pages:
            continue
        by.setdefault(u, []).append((r["impressions"], r["clicks"], r["keys"][1]))
    if not by:
        print(f"  ⚠️ {a.start}~{a.end} 没有主判页的 page+query 数据（窗口未到或全零）")
        return 0
    print(f"  窗口 {a.start}~{a.end} · 主判 {len(pages)} 页中有数据的 {len(by)} 页")
    for u in pages:
        qs = sorted(by.get(u, []), reverse=True)[:a.top]
        if not qs:
            print(f"\n  {u}\n    （无查询数据）")
            continue
        kinds = [classify(q) for _, _, q in qs]
        print(f"\n  {u}\n    类型分布（top{a.top}）：" + ", ".join(
            f"{k}×{kinds.count(k)}" for k in sorted(set(kinds))))
        for imp, clk, q in qs:
            print(f"     {imp:>4} 展示 · {clk:>2} 点击 · {classify(q):<17} {q[:52]}")
    os.makedirs(os.path.dirname(os.path.join(WS, a.json_out)), exist_ok=True)
    json.dump(by, open(os.path.join(WS, a.json_out), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n  明细 → {a.json_out}")
    print("  判读：brand → 不算；intent_or_question 且零点击 → 先怀疑 AI 概览/富结果；"
          "other + 位次 9–15 → 才是标题问题")
    return 0


if __name__ == "__main__":
    sys.exit(main())
