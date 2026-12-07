#!/usr/bin/env python3
"""gen_index_submit_list.py — 触发式 workflow 产出：收录 <92% 时生成当日补提清单（≤5 URL）

由 wf-trigger-index（indexed_pct < 92）调用。只生成清单，不提交。
"""
import datetime as dt
import glob
import json
import os
import re

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(WS, "08-execution/index", "auto-submit-%s.md" % dt.date.today().isoformat())

def main():
    files = sorted(glob.glob(os.path.join(WS, "08-execution/tech/index-coverage*.json")), key=os.path.getmtime)
    if not files:
        print("没有审计文件"); return
    d = json.load(open(files[-1], encoding="utf-8"))
    results = d.get("results") or d.get("rows") or []
    unknown = [r.get("url") for r in results if (r.get("verdict") or "").upper() != "PASS"]
    # 已提交过的跳过
    submitted = set()
    for f in glob.glob(os.path.join(WS, "08-execution/gsc/index-requests-*.jsonl")):
        for line in open(f, encoding="utf-8"):
            try:
                submitted.add(json.loads(line).get("url"))
            except Exception:
                pass
    todo = [u for u in unknown if u and u not in submitted][:5]
    lines = ["# 自动补提清单 · %s" % dt.date.today().isoformat(), "",
             "> 由 wf-trigger-index 生成（indexed_pct <92%%）。审计文件：%s（%s 条未收录）。" % (os.path.basename(files[-1]), len(unknown)),
             "> 指令：GSC 16:30 档 ≤5/日提交，提交后写 08-execution/gsc/index-requests-<date>.jsonl。", ""]
    for u in todo:
        lines.append("- " + u)
    if not todo:
        lines.append("（没有可补提的 URL：全部已提交或在窗口内）")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(lines))
    print(OUT, "| 候选 %d / 未收录 %d" % (len(todo), len(unknown)))

if __name__ == "__main__":
    main()
