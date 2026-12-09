#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""slot_silence.py — 按「产物」判断档位是否沉默（比按 agent 名匹配可靠）

## 为什么（2026-12-08 实测）
retire_suggest 的 B 类用「排期标题 ↔ run log 的 agent 名」匹配，误报严重
（把「每日进度播报」判成沉默，因为它的 agent 名是 daily-brief）。
排期与 agent 名没有稳定映射，但**每个档位契约都写了 output 路径**——
用「产物文件最后一次出现的时间」判断沉默，不依赖命名约定。

## 规则（按 cadence 给不同阈值）
- DAILY  → 超过 3 天没有任何匹配产物 = 疑似沉默
- WEEKLY → 超过 10 天
- MONTHLY→ 超过 40 天
- COUNT=1 或标题含未来日期（12-13/12-28）→ 跳过（还没到执行日）

## 用法
  python3 scripts/team/slot_silence.py [--dry]
退出码 0（只报告）
"""
import argparse, datetime as dt, glob, json, os, re

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONTRACTS = os.path.join(WS, "ops/slot-contracts.json")
TODAY = dt.date.today()


def newest_mtime(pattern):
    """把契约里的 output 模式转成 glob，返回最新 mtime（找不到返回 None）。"""
    if not pattern or pattern.startswith("TODO"):
        return None
    p = pattern
    p = p.replace("<date>", "*").replace("<日期>", "*")
    p = p.replace("<域>", "*")
    if not p.endswith("*"):
        p = p.rstrip("/")
        if not glob.has_magic(p) and not os.path.exists(os.path.join(WS, p)):
            # 目录型（以 / 结尾）→ 目录内任意文件
            p = p + "/*"
        elif os.path.isdir(os.path.join(WS, p)):
            p = p + "/*"
    full = os.path.join(WS, p)
    hits = glob.glob(full, recursive=True)
    if not hits:
        # 若模式里没有通配，把它当目录再试一次
        alt = glob.glob(os.path.join(WS, os.path.dirname(p) or ".") + "/*")
        hits = [h for h in alt if os.path.basename(p).split("<")[0][:6] in os.path.basename(h)]
    if not hits:
        return None
    return max(os.path.getmtime(h) for h in hits)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    contracts = (json.load(open(CONTRACTS, encoding="utf-8")) or {}).get("slots") or []
    rows = []
    for c in contracts:
        title = str(c.get("title") or "")
        cad = str(c.get("cadence") or "")
        if "COUNT=1" in cad or re.search(r"1[12]-1[0-9]|12-28", title):
            continue
        days = 3 if "DAILY" in cad else 10 if "WEEKLY" in cad else 40 if "MONTHLY" in cad else 10
        mt = newest_mtime(str(c.get("output") or ""))
        age = None if mt is None else (TODAY - dt.date.fromtimestamp(mt)).days
        if age is None or age > days:
            rows.append({"id": c.get("id"), "title": title, "guild": c.get("guild"),
                         "output": str(c.get("output") or "")[:60], "age": age, "threshold": days})
    print(f"  契约 {len(contracts)} 条 · 疑似沉默 {len(rows)} 条（按产物时间，阈值 daily 3d / weekly 10d / monthly 40d）")
    for r in rows:
        age = "从未生成" if r["age"] is None else f"{r['age']} 天未更新"
        print(f"   · {r['title'][:36]:<36} {age:<12} 产物={r['output']}")
    if rows and not a.dry:
        outdir = os.path.join(WS, "08-execution/team")
        os.makedirs(outdir, exist_ok=True)
        p = os.path.join(outdir, f"silence-{TODAY}.md")
        lines = [f"# 沉默档位（{TODAY}，按产物时间）\n",
                 "> 判据：契约 output 的最后修改时间超过 cadence 阈值。**只报告，不暂停/不退役。**\n",
                 "| 档位 | 沉默时长 | 阈值 | 产物模式 |", "|---|---|---|---|"]
        for r in rows:
            age = "从未生成" if r["age"] is None else f"{r['age']} 天"
            lines.append(f"| {r['title'][:40]} | {age} | {r['threshold']} 天 | `{r['output']}` |")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"  已写 {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
