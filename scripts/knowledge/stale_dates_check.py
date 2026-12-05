#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stale_dates_check.py — 找出「日期已过、但文档仍写成待办」的行

## 为什么（2026-12 连续踩 4 次）
GEO 采样 12-05 已完成，但 PLAYBOOK / STATUS / HANDOFF-DATES / 协议文件仍写「12-08 第 8 次采样」。
同类还有：周检项数 23/30/31 过期、卡片数 119 过期。
**过期指令不会报错，只会让读者照做** —— 比没有文档更危险。

## 规则
只看**指导类文档**（STATUS/PLAYBOOK/TIMELINE/HANDOFF-*/runbook/预注册）：
- 行内含过去的日期（MM-DD 或 YYYY-MM-DD，按今年补全；早于今天）
- 且含动作词（跑/执行/采样/判定/必须/待/要做/截止）
- 且**没有**完成标记（已完成/作废/历史/~~/不判/已跑）
→ 记为疑似过期指令

用法：python3 scripts/knowledge/stale_dates_check.py [--strict]
退出码：0（信息）/ 1（--strict 且有命中）
"""
import datetime as dt, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
GUIDES = [
    "knowledge/STATUS.md", "knowledge/PLAYBOOK.md", "knowledge/TIMELINE.md",
    "knowledge/HANDOFF-INDEX.md", "knowledge/HANDOFF-DATES.md",
    "knowledge/reports/2026-12-execution-runbook.md",
    "knowledge/reports/2026-12-13-execution-checklist.md",
]
ACT = ("跑", "执行", "采样", "判定", "必须", "待做", "要做", "截止", "到期", "提醒")
DONE = ("已完成", "作废", "历史", "~~", "已跑", "不判", "已过", "见报告")


def main():
    strict = "--strict" in sys.argv
    today = dt.date.today()
    hits = []
    for rel in GUIDES:
        p = os.path.join(WS, rel)
        if not os.path.exists(p):
            continue
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            if any(d in line for d in DONE):
                continue
            if not any(a in line for a in ACT):
                continue
            # 收窄：只看「表格第一列是日期」的行（此前踩坑的就是这类排期表）
            if not re.match(r"^\s*\|\s*~{0,2}\*{0,2}\s*(2026-)?\d{1,2}-\d{1,2}", line):
                continue
            # 只看第一列那个日期（行内其它日期不算，避免把 12-28 行里的 12-04 说明当命中）
            m = re.match(r"^\s*\|\s*~{0,2}\*{0,2}\s*(2026-)?(\d{1,2})-(\d{1,2})", line)
            mo, da = int(m.group(2)), int(m.group(3))
            try:
                d = dt.date(2026, mo, da)
            except ValueError:
                continue
            if d < today:
                hits.append((rel, n, d.isoformat(), line.strip()[:90]))
    if hits:
        print(f"  ⚠️ 疑似过期指令 {len(hits)} 处（日期已过但仍写成待办）：")
        for rel, n, d, txt in hits[:10]:
            print(f"     {rel}:{n}  [{d}]  {txt}")
        print("     处理：标「已完成/作废」或改日期；确认无误会加 ~~删除线~~")
        return 1 if strict else 0
    print("  ✅ 未发现过期指令（指导类文档里的过去日期都已带完成标记）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
