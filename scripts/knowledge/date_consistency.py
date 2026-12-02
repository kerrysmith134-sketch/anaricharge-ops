#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""date_consistency.py — 判定日期一致性检查（防「文档改了、脚本没改」）

## 为什么
2026-12-02 连续 4 轮修正判定日期（12-15 → 12-27 → 12-28），每次都在文档里改，
但脚本里另有一套逻辑（verify.py 用「基线+14 天」= 12-15）——文档说 12-28、脚本按 12-15 走。

## 检查
1. 从 `knowledge/cohorts/2026-12.json` 读 `verdict_schedule`（唯一真源）
2. 扫 `scripts/knowledge/*.py` 与关键文档，找**过期的判定日期字面量**（12-15 / 12-27）
3. 允许出现的位置：带「原」「A-old」「已改」「历史」的行（说明是变更记录）

用法：python3 scripts/knowledge/date_consistency.py [--json]
退出码：0 一致 / 1 发现过期字面量
"""
import glob, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
STALE = ("2026-12-15", "2026-12-27", "12-15", "12-27")
ALLOW_MARKERS = ("原", "A-old", "已改", "历史", "修正", "旧", "→")


def main():
    c = json.load(open(os.path.join(WS, "knowledge/cohorts/2026-12.json"), encoding="utf-8"))
    sched = c.get("verdict_schedule") or {}
    fg = sched.get("verdict_14d")
    if not fg:
        print("  ❌ 队列缺少 verdict_schedule.verdict_14d")
        return 1
    short = f"{fg[5:7]}-{fg[8:10]}"          # 12-28
    files = glob.glob(os.path.join(WS, "scripts/knowledge/*.py"))
    files += [os.path.join(WS, p) for p in (
        "knowledge/STATUS.md", "knowledge/HANDOVER-2026-12-02.md",
        "knowledge/preregistration-2026-12-15.md",
        "knowledge/reports/2026-12-execution-runbook.md")]
    bad = []
    for f in files:
        if not os.path.exists(f):
            continue
        if os.path.basename(f) == "date_consistency.py":
            continue      # 本文件自带旧日期字面量（列表本身）
        for n, line in enumerate(open(f, encoding="utf-8", errors="ignore"), 1):
            if any(m in line for m in ALLOW_MARKERS):
                continue
            for s in STALE:
                if s in line and s != short:
                    bad.append((os.path.relpath(f, WS), n, line.strip()[:90]))
                    break
    print(f"  判定日（真源）：{fg} · 扫描 {len(files)} 个文件")
    if bad:
        print(f"  ❌ 发现 {len(bad)} 处过期判定日期（没有变更说明）：")
        for f, n, line in bad[:12]:
            print(f"   {f}:{n}  {line}")
        print("  → 改成真源日期，或在行内加「原…/已改…」说明")
        return 1
    print("  ✅ 无过期判定日期字面量")
    return 0


if __name__ == "__main__":
    sys.exit(main())
