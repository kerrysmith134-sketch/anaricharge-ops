#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skill_binding_check.py — 每张已绑定卡是否真的出现在技能文件里（防「知识丢失」）

## 为什么
`applied.json` 记录「卡 → 技能」绑定，但那只是登记；**技能文件里是否真的写了这张卡**是另一回事。
重建索引、手改技能、并行团队覆盖都可能让绑定与实际内容脱节。
2026-12-03 实测：165 处绑定全部能在技能段里找到（0 丢失）——所以这个检查现在是基线。

## 检查
1. applied.json 里每张卡的 id 是否出现在对应 SKILL.md
2. SKILL.md 里「2026-12 知识更新」段提到的 id 是否都在 applied.json 里（反向）

用法：python3 scripts/knowledge/skill_binding_check.py [--strict]
退出码：0 / 1（--strict 且有问题）
"""
import json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"


def skill_path(rn, name):
    root = ".agents/skills"
    return os.path.join(WS, root, name, "SKILL.md")


def main():
    strict = "--strict" in sys.argv
    applied = json.load(open(os.path.join(WS, "knowledge/applied.json"), encoding="utf-8"))
    cards = {c["id"] for c in json.load(open(os.path.join(WS, "knowledge/cards/2026-12.json"),
                                             encoding="utf-8"))["cards"]}
    missing, total = [], 0
    for key, ids in applied.items():
        rn, name = key.split("/", 1)
        p = skill_path(rn, name)
        if not os.path.exists(p):
            missing.append(f"{key}: 技能文件缺失")
            continue
        t = open(p, encoding="utf-8").read()
        for cid in ids:
            total += 1
            if cid not in t:
                missing.append(f"{key}: 绑定卡 {cid} 未出现在技能文件")
    # 反向：技能段里提到、但 applied 里没有
    extra = []
    for key in applied:
        rn, name = key.split("/", 1)
        p = skill_path(rn, name)
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8").read()
        m = re.search(r"## 2026-12 知识更新[\s\S]*?(?=\n## |\Z)", t)
        if not m:
            continue
        for cid in re.findall(r"\*\*([a-z0-9_]+)\*\*", m.group(0)):
            if cid in cards and cid not in applied[key]:
                extra.append(f"{key}: 段里提到 {cid} 但未绑定")
    print(f"  绑定 {total} 处 · 缺失 {len(missing)} · 段内未绑定 {len(extra)}")
    if missing:
        print("  ❌ 缺失：")
        for x in missing[:8]:
            print("   ·", x)
    if extra:
        print("  ⚠️ 段内未绑定：")
        for x in extra[:8]:
            print("   ·", x)
    if not missing and not extra:
        print("  ✅ 绑定与技能文件完全一致")
    return 1 if (strict and (missing or extra)) else 0


if __name__ == "__main__":
    sys.exit(main())
