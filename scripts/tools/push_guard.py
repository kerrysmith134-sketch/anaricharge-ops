#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""push_guard.py — 「更新与迭代必须及时推送」的机械检查（2026-12-07 用户要求）

## 为什么
用户明确：**完成/更新/进化迭代后要 push 回 GitHub**。
但"我会记得推"靠不住——2026-11 就出现过本地领先远端多轮、远端落后无人知的情况。

## 检查两个仓库
1. 运营仓（本目录）：origin/main 落后多少 / 领先多少 / 未提交文件
2. 站点仓（06-site/anari-new-site）：同上（站点侧另有 deploy-guard 管上线）

## 用法
  python3 scripts/tools/push_guard.py            # 只读检查
  python3 scripts/tools/push_guard.py --strict   # 领先>0 或未提交>0 → exit 1
退出码：0 干净 / 1 有未推送（--strict）
"""
import argparse, os, subprocess, sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPOS = [("运营", WS), ("站点", os.path.join(WS, "06-site/anari-new-site"))]


def sh(cwd, *args):
    try:
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except Exception as e:  # noqa: BLE001
        return 99, "", str(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    dirty = 0
    for name, path in REPOS:
        if not os.path.isdir(path):
            print(f"  [{name}] 路径不存在：{path}")
            continue
        sh(path, "fetch", "-q", "origin", "main")
        _, ahead, _ = sh(path, "rev-list", "--count", "origin/main..HEAD")
        _, behind, _ = sh(path, "rev-list", "--count", "HEAD..origin/main")
        _, st, _ = sh(path, "status", "--porcelain")
        _, head, _ = sh(path, "rev-parse", "--short", "HEAD")
        _, org, _ = sh(path, "rev-parse", "--short", "origin/main")
        unpushed = [l for l in st.split("\n") if l.strip()]
        status = "✅ 已同步" if ahead == "0" and behind == "0" else f"⚠️ 领先 {ahead} / 落后 {behind}"
        print(f"  [{name}] HEAD {head} · origin {org} · {status} · 未提交 {len(unpushed)}")
        for l in unpushed[:6]:
            print(f"      {l[:90]}")
        if ahead != "0" or (a.strict and unpushed):
            dirty += 1
    if dirty:
        print(f"\n  ❌ 有 {dirty} 个仓库需要推送/提交 —— 迭代完成即推，不要攒")
        return 1 if a.strict else 0
    print("\n  ✅ 两个仓库均已推送、无未提交变更")
    return 0


if __name__ == "__main__":
    sys.exit(main())
