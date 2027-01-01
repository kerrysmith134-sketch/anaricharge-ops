#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""freshness.py — 知识时效审计（两个维度分开看：年龄 与 复核状态）

## 为什么分两个维度
- **年龄**：来源多旧（fresh <12m / aging 12–24m / stale >24m；foundational 阈值 ×3）
- **复核状态**：我们有没有按计划复核（reviewed / scheduled / overdue）
年龄旧 ≠ 不可用；年龄旧且**复核逾期**才必须处理。

## 处置
| 情况 | 动作 |
|---|---|
| overdue | **必须复核后才可继续指导动作**（本轮就做） |
| stale + 未复核 | 排进下次循环的复核队列 |
| scheduled | 按 review_due 到期再复核 |
| reviewed | 本轮已复核，标注支持来源 |

用法：python3 scripts/knowledge/freshness.py [--json]
"""
import datetime as dt, json, os, re, sys
from collections import Counter

WS = "/Users/kerrychu/anari-charge-website"
CARDS_DIR = os.path.join(WS, "knowledge/cards")
TODAY = dt.date.today()


def year_of(pub):
    if not pub or pub == "book-summary":
        return None
    ys = [int(x) for x in re.findall(r"(?:19|20)\d{2}", str(pub))]
    return max(ys) if ys else None


def main():
    cards = []
    for fn in sorted(os.listdir(CARDS_DIR)):
        if fn.endswith(".json") and re.match(r"^\d{4}-\d{2}$", fn[:-5]):
            cards.extend(json.load(open(os.path.join(CARDS_DIR, fn), encoding="utf-8")).get("cards", []))
    rows = []
    for c in cards:
        dur = c.get("durability", "time_sensitive")
        y = year_of(c["source"].get("published"))
        if y is None:
            # 2026-12-03：书籍摘要卡 published="book-summary" 无版本年份 → 单独归类，
            # 不混进 undated（否则看着像漏填，其实无从得知）
            age = "undated_book" if str(c["source"].get("published")) == "book-summary" else "undated"
            months = None
        else:
            months = (TODAY.year - y) * 12 + TODAY.month - 1
            fresh_lim, stale_lim = (36, 60) if dur == "foundational" else (12, 24)
            age = "fresh" if months < fresh_lim else ("aging" if months < stale_lim else "stale")
        due = c.get("review_due")
        if due and due <= TODAY.isoformat():
            review = "overdue"
        elif c.get("reviewed_at"):
            review = "reviewed"
        elif due:
            review = "scheduled"
        else:
            review = "unplanned"
        rows.append({"id": c["id"], "domain": c["domain"], "tier": c["source"]["tier"],
                     "durability": dur, "published": c["source"].get("published"),
                     "age_months": months, "age": age, "review": review, "due": due})
    actionable = [r for r in rows if r["review"] == "overdue"]
    stale_unreviewed = [r for r in rows if r["age"] == "stale" and r["review"] != "reviewed"]
    if "--json" in sys.argv:
        print(json.dumps({"counts": {"age": dict(Counter(r["age"] for r in rows)),
                                     "review": dict(Counter(r["review"] for r in rows))},
                          "actionable": actionable, "stale_unreviewed": stale_unreviewed},
                         ensure_ascii=False, indent=1))
        return 0
    ca, cr = Counter(r["age"] for r in rows), Counter(r["review"] for r in rows)
    print(f"  年龄：fresh {ca['fresh']} · aging {ca['aging']} · stale {ca['stale']} · "
          f"undated {ca['undated']} · **undated_book {ca.get('undated_book', 0)}**"
          f"（书籍无版本年份，无从计算年龄；共 {len(rows)}）")
    print(f"  复核：reviewed {cr['reviewed']} · scheduled {cr['scheduled']} · overdue {cr['overdue']} · unplanned {cr['unplanned']}")
    if actionable:
        print(f"\n  ⛔ 复核逾期（必须先复核才能继续指导动作）—— {len(actionable)} 张：")
        for r in actionable[:10]:
            print(f"   {r['id']:<32} {r['published']} · {r['review']}")
    if stale_unreviewed:
        print(f"\n  ⚠️ 年龄 stale 且未复核（排进下次复核队列）—— {len(stale_unreviewed)} 张")
    if not actionable and not stale_unreviewed:
        print("\n  ✅ 无逾期项：所有卡都在复核计划内或已复核")
    return 0


if __name__ == "__main__":
    sys.exit(main())
