#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""slot_contracts_check.py — 档位契约与依赖图校验（v7 协作层）

规则：
1) 每个 active 排期都必须有契约（8 字段齐全）
2) 契约的 tier 必须与 ops/TASK-TIERS.json 一致
3) 依赖图里的 from/to 必须能在契约标题里匹配到（模糊匹配），否则报红
4) 已暂停的档位（ops/paused.json）必须在契约里标 paused=true

用法：python3 scripts/team/slot_contracts_check.py
退出码：0 通过 / 1 有问题
"""
import json, os, sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIELDS = ("id", "title", "guild", "tier", "cadence", "upstream", "output", "assertion", "write_scope")


def load(p, d=None):
    if not os.path.exists(p):
        return d
    return json.load(open(p, encoding="utf-8"))


def main():
    snap = load(os.path.join(WS, "ops/schedule-ids.json"), {})
    tiers = {x["id"]: x for x in (load(os.path.join(WS, "ops/TASK-TIERS.json"), {"tasks": []}).get("tasks") or [])}
    contracts = load(os.path.join(WS, "ops/slot-contracts.json"), {})
    graph = load(os.path.join(WS, "ops/slot-graph.json"), {"edges": []})
    paused = load(os.path.join(WS, "ops/paused.json"), {"paused": []}) or {"paused": []}
    slots = {s["id"]: s for s in (contracts.get("slots") or [])}
    bad = []

    act = [x for x in (snap.get("items") or []) if x.get("status") == "active"]
    for x in act:
        s = slots.get(x["id"])
        if not s:
            bad.append((x["title"][:30], "缺契约"))
            continue
        for f in FIELDS:
            if f not in s or s.get(f) in (None, "", "?", "TODO"):
                bad.append((s["title"][:30], f"字段缺失/待补：{f}"))
        t = tiers.get(x["id"], {}).get("tier")
        if t and s.get("tier") != t:
            bad.append((s["title"][:30], f"tier 不一致：契约 {s.get('tier')} vs 台账 {t}"))

    titles = [s["title"] for s in slots.values()]
    for e in graph.get("edges") or []:
        src = e.get("from", "")
        if not any(src in t for t in titles):
            bad.append((f"graph:{src}", "from 在契约标题里找不到"))
        for dst in e.get("to") or []:
            if not any(dst in t for t in titles):
                bad.append((f"graph:{dst}", "to 在契约标题里找不到"))

    pmap = {p.get("id"): p for p in (paused.get("paused") or [])}
    for sid, p in pmap.items():
        s = slots.get(sid)
        if s and not s.get("paused"):
            bad.append((s["title"][:30], "已暂停但契约未标 paused=true"))

    print(f"  契约 {len(slots)} 条 · active {len(act)} · 依赖边 {len(graph.get('edges') or [])} · 已暂停 {len(pmap)}")
    if bad:
        print(f"  ❌ 问题 {len(bad)} 处：")
        for t, why in bad[:15]:
            print(f"   · {t} — {why}")
        return 1
    print("  ✅ 契约/依赖/暂停状态一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
