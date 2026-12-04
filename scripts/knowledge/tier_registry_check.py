#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tier_registry_check.py — 排期任务是否都登记了 tier（R14 第①条）

## 为什么（2026-12-04 自查事故）
R14 规定「所有排期任务必须标 tier」，`ops/TASK-TIERS.json` 是台账。
但我当天新建两条排期后**忘了登记**，没有任何检查报出来——因为 coverage.py 查的是
「权限越权」，不查「台账完整性」。

## 输入
- `ops/schedule-ids.json`：排期快照（由 `schedule_list` 全量抓取，变更后需刷新）
- `ops/TASK-TIERS.json`：tier 台账

## 检查
1. 快照里 **active** 的任务必须都在 TASK-TIERS 里 → 缺失即 ERROR
2. 快照里出现 `target.kind="new"` → ERROR（R13 禁止，每次运行新建会话）
3. TASK-TIERS 有但快照没有 → WARN（快照过期，需刷新）

用法：python3 scripts/knowledge/tier_registry_check.py [--strict]
退出码：0 / 1（--strict 且有 ERROR）
"""
import json, os, sys

WS = "/Users/kerrychu/anari-charge-website"


def main():
    strict = "--strict" in sys.argv
    snap = json.load(open(os.path.join(WS, "ops/schedule-ids.json"), encoding="utf-8"))
    tiers = json.load(open(os.path.join(WS, "ops/TASK-TIERS.json"), encoding="utf-8"))
    tier_ids = {t["id"] for t in tiers["tasks"]}
    tier_ids |= {t.get("schedule_id") for t in tiers["tasks"] if t.get("schedule_id")}
    active = [s for s in snap["items"] if s.get("status") == "active"]
    missing = [s for s in active if s["id"] not in tier_ids]
    newkind = [s for s in snap["items"] if s.get("target_kind") == "new"]
    stale = [t for t in tiers["tasks"] if t["id"] not in {s["id"] for s in snap["items"]}]
    print(f"  快照 {snap.get('total')} 条（active {len(active)}，抓取 {snap.get('captured_at')}）"
          f" · 台账 {len(tiers['tasks'])} 条")
    err = 0
    if newkind:
        err += 1
        print(f"  ❌ {len(newkind)} 个任务用 target.kind=new（违反 R13）：{[s['id'] for s in newkind]}")
    if missing:
        err += 1
        print(f"  ❌ {len(missing)} 个 active 任务未登记 tier（违反 R14）：")
        for s in missing[:8]:
            print(f"     · {s['id']}  {s.get('title')}")
    if stale:
        print(f"  ⚠️ 台账有 {len(stale)} 条不在快照里（快照可能过期，或任务已删）："
              f"{[t['id'][:22] for t in stale[:3]]}")
    if not err:
        print("  ✅ 所有 active 排期都已登记 tier，且无 target.kind=new")
    return 1 if (strict and err) else 0


if __name__ == "__main__":
    sys.exit(main())
