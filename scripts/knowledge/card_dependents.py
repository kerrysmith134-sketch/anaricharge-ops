#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""card_dependents.py — 改卡片前，先看谁依赖它

## 为什么（2026-12-06）
我把卡 `ai_cites_common_power_classes` 的结论从「AI 偏常见档」撤回成「零展示更难被引」，
结果**决策 #17（建 150 kW 页）的依据失效**却没被自动发现——是人工回头补的。

规则：**改一张卡的 claim 前，先列出所有引用它的文件**（决策/预注册/报告/实验/技能），一并检查。

## 用法
  python3 scripts/knowledge/card_dependents.py --card ai_cites_common_power_classes
  python3 scripts/knowledge/card_dependents.py --card-id-prefix ai_cites      # 模糊
退出码：0
"""
import argparse, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
SCAN_DIRS = ["knowledge", ".agents/skills"]
SKIP = ("knowledge/cards/", "knowledge/snapshots/", "knowledge/raw/", "node_modules")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--card", default="")
    ap.add_argument("--card-id-prefix", default="")
    a = ap.parse_args()
    key = a.card or a.card_id_prefix
    if not key:
        print("  需要 --card 或 --card-id-prefix"); return 2
    hits = []
    for d in SCAN_DIRS:
        root_d = os.path.join(WS, d)
        if not os.path.isdir(root_d):
            continue
        for root, _, files in os.walk(root_d):
            for f in files:
                p = os.path.join(root, f)
                rel = os.path.relpath(p, WS)
                if any(rel.startswith(s) for s in SKIP) or not f.endswith((".md", ".json", ".py", ".sh")):
                    continue
                try:
                    t = open(p, encoding="utf-8", errors="ignore").read()
                except Exception:  # noqa: BLE001
                    continue
                if key in t:
                    n = t.count(key)
                    hits.append((rel, n))
    if not hits:
        print(f"  （没有文件引用 `{key}`）")
        return 0
    print(f"  引用 `{key}` 的文件 {len(hits)} 个：")
    for rel, n in sorted(hits, key=lambda x: -x[1]):
        print(f"   {n:>2}×  {rel}")
    print("\n  ⚠️ 改 claim 前逐个检查：决策/预注册/实验口径是否还成立")
    return 0


if __name__ == "__main__":
    sys.exit(main())
