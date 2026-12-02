#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_absorption.py — 判断 AI 回答是否「吸收」了我们的独有内容（而不只是被引）

## 为什么（知识卡 citation_absorption）
被引 ≠ 被采用。答案里出现我们的域名，但没出现我们的数字/定义，就是无效引用。
所以要看回答正文里是否包含**只有我们才有的表述**。

## 前提
需要回答正文：`geo_ai_layer.py --save-answers`（2026-12-02 新增，默认关）。
旧采样只存 answer_chars，无法回溯 → 只能等下一次采样。

## 判据（OURS_MARKS：我们的独有事实）
- 数字：418 / 261 / 120 kWh（液冷 BESS 三档）、22 countries、90-second
- 表述：OCPP 2.0.1、ISO 15118、split DC、liquid-cooled BESS

## 用法
  python3 scripts/metrics/geo_absorption.py
"""
import json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
SRC = os.path.join(WS, "08-execution/geo/geo-citations-ai.json")
OURS_MARKS = [
    (r"\b418\s*kwh", "418 kWh BESS"),
    (r"\b261\s*kwh", "261 kWh BESS"),
    (r"\b120\s*kwh", "120 kWh BESS"),
    (r"\b22\s+countries", "22 国口径"),
    (r"90[\s-]?second", "90 秒故障分诊"),
    (r"iso\s*15118", "ISO 15118"),
    (r"ocpp\s*2\.0\.1", "OCPP 2.0.1"),
]


def main():
    if not os.path.exists(SRC):
        print("  缺少 geo-citations-ai.json"); return 1
    d = json.load(open(SRC, encoding="utf-8"))
    rows = d.get("rows") or []
    with_text = [r for r in rows if (r.get("answer") or "").strip()]
    print(f"  查询 {len(rows)} · 带回答正文 {len(with_text)}")
    if not with_text:
        print("\n  ⚠️ 本次采样未存回答正文 → 无法判断「吸收」")
        print("     下次采样用：python3 scripts/metrics/geo_ai_layer.py --per-cluster 1 --save-answers")
        return 0
    absorbed = []
    for r in with_text:
        ans = (r.get("answer") or "").lower()
        hits = [label for pat, label in OURS_MARKS if re.search(pat, ans)]
        if hits:
            absorbed.append((r.get("q"), hits, bool(r.get("cited"))))
    print(f"\n  含我方独有表述的回答：{len(absorbed)}/{len(with_text)}")
    for q, hits, cited in absorbed:
        tag = "被引+吸收" if cited else "**未引但吸收**（品牌进入答案，链接没进来源）"
        print(f"   · {q[:56]} → {', '.join(hits)} · {tag}")
    if not absorbed:
        print("   → 无吸收：AI 回答里没有我们的数字/定义（即使被引也不算有效引用）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
