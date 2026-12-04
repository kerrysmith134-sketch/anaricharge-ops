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
    print("  各域历史次数：" + " · ".join(f"{k} {v}" for k, v in counted.items()))
    print(f"\n  建议命令：python3 scripts/knowledge/cycle.py --month <YYYY-MM> --domains {nxt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
