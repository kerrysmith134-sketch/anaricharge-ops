#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""consent_rate.py — 询盘同意率（11-13 表单改版的第一个数据点）

## 为什么
2026-11-13 询盘同意条款改为价值交换式（a172a0ce）。
当时的两条询盘（11-10 / 11-11）都在改版前，consent 均为 0 —— **改版后当前为 0 条样本**。
要判断改版是否有效，必须：
1. 只看 11-13 之后到达的询盘
2. 每次到货就把 consent 记进账本（lead_lifecycle 已同步）

## 用法
python3 scripts/knowledge/consent_rate.py [--since 2026-11-13]
退出码：0 恒（信息性）
"""
import argparse, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
LEDGER = os.path.join(WS, "08-execution/inquiry/lifecycle.jsonl")
CHANGE_DATE = "2026-11-13"      # 表单 consent 文案改版日（a172a0ce）


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default=CHANGE_DATE)
    a = ap.parse_args()
    if not os.path.exists(LEDGER):
        print("  ⚠️ 询盘账本不存在")
        return 0
    rows = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
    def when(r):
        return str(r.get("created_at") or r.get("synced_at") or r.get("date") or "")[:10]
    post = [r for r in rows if when(r) >= a.since]
    pre = [r for r in rows if when(r) and when(r) < a.since]
    print(f"  账本 {len(rows)} 条 · 改版日 {a.since}")
    print(f"   改版前 {len(pre)} 条 · consent=1 的 {sum(1 for r in pre if r.get('consent')==1)}")
    print(f"   改版后 {len(post)} 条 · consent=1 的 {sum(1 for r in post if r.get('consent')==1)}")
    if not post:
        print("  ⏳ 改版后尚无询盘 → **同意率未知**（不能说 0%，也不能说改版有效）")
        print("     下一条询盘到达时：确认账本 consent 字段已写入，再看本条统计")
    else:
        rate = sum(1 for r in post if r.get("consent") == 1) / len(post) * 100
        print(f"   改版后同意率 {rate:.0f}%（n={len(post)}，样本小，只作方向）")
        # 2026-12-04：落实卡片 nurture_blocked_by_consent_gap 的反例条件——
        # 「若新询盘 consent 连续 5 条为 0 → 重做同意设计」。规则进代码，不靠人记。
        streak = 0
        for r in sorted(post, key=when, reverse=True):
            if r.get("consent") == 1:
                break
            streak += 1
        print(f"   最近连续 consent=0：**{streak}** 条")
        if streak >= 5:
            print("  🚨 连续 5 条 consent=0 → 按卡片反例条件，**重做同意设计**"
                  "（不是继续写培育邮件）")
            print("     先查：勾选框位置/文案/是否被隐私横幅遮挡/移动端是否显示")
    return 0


if __name__ == "__main__":
    sys.exit(main())
