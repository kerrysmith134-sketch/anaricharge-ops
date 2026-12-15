#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""card_search.py — 按关键词找 knowledge 卡片（让「用卡」变成 3 秒的事）

为什么：12-15 的采用度读数 = 131 张卡只有 2 张被产物引用（1.5%）。
读 skill 全文找卡片太慢 → 很多人就不引了。本脚本按词检索，输出卡 id / claim / action / skill_target，
产物里写 `cards: <id>`，run_log 加 `--cards <id>`（R19）。

用法：
  python3 scripts/knowledge/card_search.py 缩放内容 scaled
  python3 scripts/knowledge/card_search.py ai 引用 --domain seo_geo --limit 3
  python3 scripts/knowledge/card_search.py --json ctr
"""
import argparse, json, os, re, sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CARDS = os.path.join(WS, "knowledge/cards/2026-12.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("terms", nargs="+")
    ap.add_argument("--domain", default="")
    ap.add_argument("--tier", default="")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cards = json.load(open(CARDS, encoding="utf-8")).get("cards") or []
    out = []
    for c in cards:
        if a.domain and c.get("domain") != a.domain:
            continue
        if a.tier and (c.get("source") or {}).get("tier") != a.tier:
            continue
        hay = " ".join(str(c.get(k, "")) for k in ("id", "claim", "conditions", "action", "skill_target", "metric")).lower()
        score = 0
        for t in a.terms:
            score += hay.count(t.lower())
        if score:
            out.append((score, c))
    out.sort(key=lambda x: (-x[0], x[1].get("id", "")))
    out = out[:a.limit]
    if a.json:
        print(json.dumps([{"score": s, "id": c["id"], "domain": c.get("domain"), "claim": c.get("claim"),
                           "action": c.get("action"), "skill_target": c.get("skill_target"),
                           "source": (c.get("source") or {}).get("url")} for s, c in out], ensure_ascii=False, indent=1))
        return 0
    if not out:
        print("  （没有命中；换词或看 knowledge/cards/2026-12.json）")
        return 1
    for s, c in out:
        print("  [%s] %s · %s" % (s, c.get("id"), c.get("domain")))
        print("     claim : %s" % str(c.get("claim"))[:200])
        print("     action: %s" % str(c.get("action"))[:200])
        print("     skills: %s" % ",".join(c.get("skill_target") or []))
        print("     source: %s" % ((c.get("source") or {}).get("url") or "")[:140])
    print("\n  → 用这些卡时：产物写 `cards: %s`，run_log 加 `--cards %s`" % (
        out[0][1]["id"], out[0][1]["id"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
