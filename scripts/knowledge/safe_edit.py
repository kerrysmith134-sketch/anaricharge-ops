#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""safe_edit.py — 文本替换后「回读校验」的安全编辑器

## 为什么（2026-12-02 教训，同类事故今天出现 5 次）
用 python 脚本 `t.replace(old,new)` 改文件时，**目标字符串不匹配会静默不生效**，
而脚本往往照样 print("✅ 已改")。于是"改了"和"没改"看起来一样。

本工具强制：替换 → **重新读文件** → 断言变化确实发生 → 失败则退出 1。
从此不再依赖"看打印的 ✅"。

## 用法
  python3 scripts/knowledge/safe_edit.py FILE --old "原文" --new "新文" [--all]
  python3 scripts/knowledge/safe_edit.py FILE --insert-before "锚点" --new "要插入的内容"

退出码：0 已写入且回读校验通过 / 1 未匹配（未写入）/ 2 参数或文件问题
"""
import argparse, io, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--old")
    ap.add_argument("--new", required=True)
    ap.add_argument("--all", action="store_true", help="替换所有匹配（默认只替换第一处）")
    ap.add_argument("--insert-before", help="在锚点前插入 --new")
    ap.add_argument("--insert-after", help="在锚点后插入 --new")
    a = ap.parse_args()
    try:
        t = io.open(a.file, encoding="utf-8").read()
    except Exception as e:  # noqa: BLE001
        print(f"  ❌ 读不到文件：{e}")
        return 2
    before = len(t)
    if a.insert_before or a.insert_after:
        anchor = a.insert_before or a.insert_after
        if anchor not in t:
            print(f"  ❌ 锚点不存在（未写入）：{anchor[:60]}")
            return 1
        if a.insert_before:
            t = t.replace(anchor, a.new + anchor, 1)
        else:
            t = t.replace(anchor, anchor + a.new, 1)
    else:
        if not a.old:
            print("  ❌ 需要 --old（或用 --insert-before/--insert-after）")
            return 2
        if a.old not in t:
            print(f"  ❌ 原文不存在（未写入）：{a.old[:60]}")
            return 1
        if a.all:
            t = t.replace(a.old, a.new)
        else:
            t = t.replace(a.old, a.new, 1)
    io.open(a.file, "w", encoding="utf-8").write(t)
    # === 回读校验：这是本工具存在的理由 ===
    back = io.open(a.file, encoding="utf-8").read()
    probe = a.new.strip().splitlines()[0] if a.new.strip() else ""
    if probe and probe not in back:
        print(f"  ❌ 已写入但回读找不到新内容（异常）：{probe[:60]}")
        return 1
    if probe:
        print(f"  ✅ 已写入并回读确认 · 文件 {before} → {len(back)} 字符 · 探针命中")
    else:
        print(f"  ✅ 已写入 · 文件 {before} → {len(back)} 字符（空探针，未做内容校验）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
