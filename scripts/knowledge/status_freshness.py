#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""status_freshness.py — 两个 STATUS 文件的「过期」检查（提示性，不判失败）

## 为什么
工作区有两个状态文件：
- `08-execution/STATUS.md`（运营状态）
- `knowledge/STATUS.md`（知识机制）
两者都可能过期。2026-12-02 实测：运营 STATUS 停在 12-01，机制 STATUS 已是 12-02。
新会话若读到旧的那份，会基于错误前提行动。

## 判定
- 文件里能找到「YYYY-MM-DD 更新 / 最后更新」→ 与今天比较
- 超过 N 天（默认 3）→ ⚠️ 提示（退出码仍 0，属信息性）
"""
import argparse, datetime as dt, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
FILES = ["08-execution/STATUS.md", "knowledge/STATUS.md"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-age", type=int, default=3)
    a = ap.parse_args()
    today = dt.date.today()
    stale = 0
    for rel in FILES:
        p = os.path.join(WS, rel)
        if not os.path.exists(p):
            print(f"  · {rel} 不存在")
            continue
        # 2026-12-02：原实现取前 10 行第一个日期——我加了「2026-12-02 加」的注释后
        # 把 12-01 的旧内容误判成"今天更新"。改用文件 mtime 作主判据（真实改动时间）。
        mtime = dt.date.fromtimestamp(os.path.getmtime(p))
        age = (today - mtime).days
        flag = "⚠️" if age > a.max_age else "✅"
        if age > a.max_age:
            stale += 1
        print(f"  {flag} {rel} · 最后改动 {mtime} · 距今 {age} 天")
    if stale:
        print(f"  ⚠️ {stale} 个状态文件可能过期（> {a.max_age} 天）——更新或标注「已让位给」")
    return 0


if __name__ == "__main__":
    sys.exit(main())
