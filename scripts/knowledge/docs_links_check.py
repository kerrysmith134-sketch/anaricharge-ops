#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docs_links_check.py — 文档里提到的脚本/链接是否存在（docs as tests 的静态版）

## 为什么
PLAYBOOK 里写的命令是给"下一个会话"用的。命令名写错（例：`feedback.py --list`
实际是 `feedback.py list`）或脚本被改名，读文档的人会卡住，而任何门禁都不会报。

## 检查（只做存在性，不执行命令——避免运行任意文本）
1. 文档里出现的 `scripts/...py` / `scripts/...sh` 路径必须存在
2. 相对 markdown 链接（`[x](y.md)`）必须存在

用法：python3 scripts/knowledge/docs_links_check.py [--strict]
退出码：0 / 1（--strict 且有问题）
"""
import os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
DOCS = ["knowledge/PLAYBOOK.md", "knowledge/INDEX.md", "knowledge/STATUS.md",
        "knowledge/decisions/DECISION-SHEET.md"]


def main():
    strict = "--strict" in sys.argv
    bad = []
    for rel in DOCS:
        p = os.path.join(WS, rel)
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8").read()
        for m in re.finditer(r"(scripts/[A-Za-z0-9_./-]+\.(?:py|sh))", t):
            if not os.path.exists(os.path.join(WS, m.group(1))):
                bad.append((rel, "脚本不存在", m.group(1)))
        for m in re.finditer(r"\[[^\]]*\]\(([^)#]+\.(?:md|json))\)", t):
            target = m.group(1)
            if target.startswith("http"):
                continue
            full = os.path.normpath(os.path.join(os.path.dirname(p), target))
            if not os.path.exists(full):
                bad.append((rel, "链接目标不存在", target))
    if bad:
        print(f"  ❌ {len(bad)} 处文档指向不存在的文件：")
        for rel, why, target in bad[:10]:
            print(f"   {rel}  {why}  {target}")
        return 1 if strict else 0
    print(f"  ✅ {len(DOCS)} 份文档里的脚本路径与相对链接全部存在")
    return 0


if __name__ == "__main__":
    sys.exit(main())
