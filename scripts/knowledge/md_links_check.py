#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""md_links_check.py — 知识库内 markdown 相对链接的失效检查

## 为什么
`docs_links_check.py` 只覆盖 4 份核心文档；knowledge/ 下还有几十份报告/预注册/决策文档，
今天一天就新增十几份，链接写错没人发现。

## 用法
  python3 scripts/knowledge/md_links_check.py [--include-snapshots]
退出码：0 通过 / 1 有失效
"""
import argparse, glob, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-snapshots", action="store_true")
    a = ap.parse_args()
    total, missing = 0, []
    for f in glob.glob(os.path.join(WS, "knowledge/**/*.md"), recursive=True):
        rel = os.path.relpath(f, WS)
        if not a.include_snapshots and rel.startswith("knowledge/snapshots/"):
            continue
        base = os.path.dirname(f)
        t = open(f, encoding="utf-8", errors="ignore").read()
        for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", t):
            link = m.group(2).split("#")[0].strip()
            if not link or link.startswith(("http", "mailto:", "#")):
                continue
            total += 1
            p = os.path.normpath(os.path.join(base, link))
            if not os.path.exists(p) and not os.path.exists(os.path.normpath(os.path.join(WS, link))):
                missing.append((rel, link))
    print(f"  knowledge 内相对链接 {total} 个 · 失效 {len(missing)}")
    for f, l in missing[:15]:
        print(f"   ✗ {f} → {l}")
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
