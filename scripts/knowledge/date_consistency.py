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
import datetime as dt, glob, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
# 2026-12-04：12-27 已改为合法里程碑（第二批筛选），从过期清单移除；保留 12-15（旧判定日）
STALE = ("2026-12-15", "12-15")
# 2026-12-02 扩展：凡是含这些词的句子里出现**任何** 2026-12-xx 日期，
# 只要不是真源判定日，就视为可疑（防止又冒出一个 12-16 / 12-20 之类）。
KEYWORDS = ("判定", "验证到期", "观察窗口", "到期日", "judge", "verdict")
ALLOW_MARKERS = ("原", "A-old", "已改", "历史", "修正", "旧", "→")


def main():
    c = json.load(open(os.path.join(WS, "knowledge/cohorts/2026-12.json"), encoding="utf-8"))
    sched = c.get("verdict_schedule") or {}
    fg = sched.get("verdict_14d")
    if not fg:
        print("  ❌ 队列缺少 verdict_schedule.verdict_14d")
        return 1
    short = f"{fg[5:7]}-{fg[8:10]}"          # 12-28
    # 合法日期白名单：队列里所有明确字段 + 今天（注释里写「2026-12-02 修」不算漂移）
    allowed_dates = set()
    for k in ("starts_at", "window_end", "data_ready_at"):
        v = (c.get("window") or {}).get(k)
        if v:
            allowed_dates.add(v)
    for k, v in (sched or {}).items():
        if isinstance(v, str) and v.startswith("2026-"):
            allowed_dates.add(v)
    # 变更记录里的「2026-12-02 修」这类注释日期会随日历过期——允许最近 14 天
    for i in range(0, 14):
        allowed_dates.add((dt.date.today() - dt.timedelta(days=i)).isoformat())
    # 计划里程碑（不是判定日，但会出现在判定语境里）：
    #   2026-12-27 第二批队列筛选；2027-01-04 可能的 21 天窗口判定
    allowed_dates.update({"2026-12-27", "2027-01-04"})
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
        if os.path.basename(f) == "selftest.py":
            continue      # 合成测试窗口（12-13~12-26 等）是测试数据，不是文档漂移
        for n, line in enumerate(open(f, encoding="utf-8", errors="ignore"), 1):
            if any(m in line for m in ALLOW_MARKERS):
                continue
            hit = None
            for s in STALE:
                i = line.find(s)
                if i >= 0 and s != short:
                    # 文件名里的日期（preregistration-2026-12-15.md）不算漂移
                    if line[i + len(s):i + len(s) + 1] in (".", "-", "/"):
                        continue
                    hit = s
                    break
            if hit is None and any(k in line for k in KEYWORDS):
                for m in re.finditer(r"2026-(\d{2})-(\d{2})", line):
                    cand = m.group(0)
                    # 文件名里的日期（如 preregistration-2026-12-15.md）不算日期漂移
                    if line[m.end():m.end()+1] in (".", "-", "/"):
                        continue
                    if cand not in allowed_dates:
                        hit = cand
                        break
            if hit:
                bad.append((os.path.relpath(f, WS), n, line.strip()[:90]))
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
