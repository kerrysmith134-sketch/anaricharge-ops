#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""next_domain.py — 下个月该做透哪个领域（读 LEDGER 里的 domains）

## 为什么
月度轮换规则写的是「用 LEDGER 里上次的 domains 判断下月做哪个」，
但 2026-12-04 之前 cycle.py **没有把 domains 写进台账**（字段不存在）——
规则无法执行，每月都会默认做 seo_geo。

## 顺序（预注册在提示词里）
seo_geo → link_building → keyword_strategy → ads → online_marketing → social → site_building → 回到 seo_geo
"""
import json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
ORDER = ["seo_geo", "link_building", "keyword_strategy", "ads",
         "online_marketing", "social", "site_building"]


def main():
    path = os.path.join(WS, "knowledge/LEDGER.jsonl")
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    done = [d for r in rows for d in (r.get("domains") or []) if d in ORDER]
    last = done[-1] if done else None
    if last is None:
        nxt = ORDER[0]
        print(f"  台账里没有历史 domains → 从第一个开始：**{nxt}**")
    else:
        nxt = ORDER[(ORDER.index(last) + 1) % len(ORDER)]
        print(f"  上次做过：{last} → 下个月做：**{nxt}**")
    counted = {d: done.count(d) for d in ORDER}
    print("  各域历史次数（LEDGER 记录）：" + " · ".join(f"{k} {v}" for k, v in counted.items()))

    # 2026-12-06：LEDGER 只记录了部分域（历史缺口），只看它会误判厚薄。
    # 同时打印「卡片分布」，用来判断该域是否真的薄（卡片数才是实际积累）。
    try:
        cards = []
        cdir = os.path.join(WS, "knowledge/cards")
        for fn in sorted(os.listdir(cdir)):
            if fn.endswith(".json") and len(fn) == 12:
                cards.extend(json.load(open(os.path.join(cdir, fn), encoding="utf-8")).get("cards", []))
        from collections import Counter
        c = Counter(x.get("domain") for x in cards)
        print("  各域卡片数（实际积累）：" + " · ".join(f"{k} {c.get(k,0)}" for k in ORDER))
        thin = min(ORDER, key=lambda d: c.get(d, 0))
        if c.get(nxt, 0) <= c.get(thin, 0) + 2:
            print(f"  ⚠️ 轮换目标 `{nxt}` 也是卡片最少的域之一（{c.get(nxt,0)} 张）→ 正合适")
        else:
            print(f"  ℹ️ 轮换目标是 `{nxt}`（{c.get(nxt,0)} 张）；最薄的是 `{thin}`（{c.get(thin,0)} 张）")
    except Exception as e:  # noqa: BLE001
        print(f"  （读卡片分布失败：{str(e)[:60]}）")
    print(f"\n  建议命令：python3 scripts/knowledge/cycle.py --month <YYYY-MM> --domains {nxt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
