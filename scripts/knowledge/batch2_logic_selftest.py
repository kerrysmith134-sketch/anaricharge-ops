#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""batch2_logic_selftest.py — 反例自测：summarize_queries 的近位/吸收判定

## 为什么（2026-12-06）
这批逻辑曾因上游存元组（无 position）导致「近位查询恒 0」，13 个候选全被误杀。
方法论要求：**新规则上线前用已知数据反证**。这里把三种输入都钉住。

用法：python3 scripts/knowledge/batch2_logic_selftest.py
退出码：0 全部符合预期 / 1 有不符合
"""
import os, sys

WS = "/Users/kerrychu/anari-charge-website"
sys.path.insert(0, os.path.join(WS, "scripts/knowledge"))
from cohort_batch2_candidates import summarize_queries  # noqa: E402

cases = []
# A) 正常字典 + 位次 12 展示 39 → near 1、absorbed 0
_, near, absorbed = summarize_queries(
    [{"impressions": 39, "query": "ev charger maintenance contract", "position": 12.3, "clicks": 0}])
cases.append(("A 正常近位", len(near) == 1 and len(absorbed) == 0))
# B) 位次 1.7 展示 35 点击 0 → 判为吸收
_, near, absorbed = summarize_queries(
    [{"impressions": 35, "query": "how to manage ev charging service contracts?", "position": 1.7, "clicks": 0}])
cases.append(("B 零点击吸收", len(absorbed) == 1))
# C) 旧元组格式 → position 记 99（不可用）→ near 0，且带 legacy 标记
norm, near, absorbed = summarize_queries([(39, "x query")])
cases.append(("C 旧元组不静默", near == [] and norm[0].get("legacy") is True))
# D) 展示 <3 不算近位
_, near, _ = summarize_queries(
    [{"impressions": 2, "query": "q", "position": 5, "clicks": 0}])
cases.append(("D 展示过少不算", near == []))

bad = [n for n, ok in cases if not ok]
for n, ok in cases:
    print(f"  {'✅' if ok else '❌'} {n}")
print(f"\n  batch2 判定逻辑自测：{len(cases)-len(bad)}/{len(cases)} 通过")
sys.exit(0 if not bad else 1)
