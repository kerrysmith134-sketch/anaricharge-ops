#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""learn_outputs.py — 用真实 run log 校准档位契约的 output 路径

## 为什么
v7 契约里的 output 是按标题关键词**推断**的（如 `08-execution/geo/<date>-GEO.md`），
但真实产物叫 `08-execution/geo/2026-12-06-cluster-links.md` —— 对不上，导致
「沉默档位」检测全是误报（2026-12-09 实测 18 条误报）。

## 做法
对每个契约，用**标题里的特征词**去 run log 的 task 文本里找命中记录，
取最近一条的 `output` 作为 `output_learned`（保留原推断值 `output` 不动）。
学不到就留空，等人工补。

用法：python3 scripts/team/learn_outputs.py [--dry]
"""
import argparse, json, os, re
from collections import Counter

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONTRACTS = os.path.join(WS, "ops/slot-contracts.json")
RUNLOG = os.path.join(WS, "08-execution/run-log.jsonl")
GENERIC = ("每日", "每周", "每月", "档位", "发到本会话", "每周一", "每周二", "每周三", "每周四", "每周五",
           "每周六", "周日", "周一", "恢复", "（R1）", "（R2）", "（R3）", "（R4）", "（R5）", "（R6）")


def tokens(title):
    parts = re.split(r"[（）()·,，、/\\s|]+", title)
    out = []
    for p in parts:
        p = p.strip()
        if len(p) >= 2 and not any(g in p for g in GENERIC):
            out.append(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    contracts = json.load(open(CONTRACTS, encoding="utf-8"))
    slots = contracts.get("slots") or []
    rows = []
    for l in open(RUNLOG, encoding="utf-8"):
        l = l.strip()
        if l:
            try:
                rows.append(json.loads(l))
            except Exception:  # noqa: BLE001
                pass
    learned = 0
    for c in slots:
        toks = tokens(str(c.get("title") or ""))
        best = None
        for r in reversed(rows):
            task = str(r.get("task") or "")
            outs = r.get("outputs")
            if isinstance(outs, list) and outs:
                out = str(outs[0])
            else:
                out = str(r.get("output") or "")
            if not out or out in ("-", ""):
                continue
            if any(t in task for t in toks):
                best = out
                break
        if best:
            c["output_learned"] = best
            c["learned_at"] = "2026-12-09"
            learned += 1
    print(f"  契约 {len(slots)} 条 · 学到真实 output 的 {learned} 条 "
          f"（覆盖率 {learned/max(1,len(slots))*100:.0f}%）")
    miss = [c["title"][:34] for c in slots if not c.get("output_learned")]
    if miss:
        print(f"  未学到 {len(miss)} 条（需人工补）：")
        for m in miss[:8]:
            print(f"   · {m}")
    if not a.dry:
        json.dump(contracts, open(CONTRACTS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"  ✅ 已写 {CONTRACTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
