#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""attribution_ledger.py — 「技能/卡片 → 动作 → KPI 结果」归因台账

## 为什么（③ 的最后一环）
③ 要求「用真实数据验证 skill 升级是否带来 KPI 改善」。但当前链路是：
卡片 → 实验 → 判定，**没有一张表把「哪个技能改动 → 哪个动作 → 哪个 KPI → 结果如何」串起来**。
于是月度复盘只能说「我们做了很多」，说不出「哪次升级真的有效」。

## 台账格式（knowledge/attribution/ledger.jsonl，一行一条）
{"at":"2026-12-06","skill":"geo-ai-visibility","card_ids":["..."],"action":"...",
 "expect":"clicks_14d","baseline":"...","result":"pending|pass|fail|inconclusive","evidence":"...",
 "experiment":"cohort-2026-12-titles"}

## 用法
  python3 scripts/knowledge/attribution_ledger.py add --skill geo-ai-visibility \
      --action "12-13 标题+摘要对齐（11 页）" --expect clicks_14d --baseline "11 页 28d 0 点击" \
      --experiment cohort-2026-12-titles
  python3 scripts/knowledge/attribution_ledger.py list
  python3 scripts/knowledge/attribution_ledger.py update --experiment cohort-2026-12-titles \
      --result pass --evidence "12-28 判定：7 点击 ≥6"
"""
import argparse
import datetime as dt
import json
import os
import sys
import tempfile

OPS_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORKSPACE_ENV = "ANARICHARGE_OPS_WORKSPACE"


def workspace_from_env(environ=None):
    environ = os.environ if environ is None else environ
    value = (environ.get(WORKSPACE_ENV) or "").strip()
    return os.path.abspath(os.path.expanduser(value)) if value else OPS_ROOT


WS = workspace_from_env()
LEDGER = os.path.join(WS, "knowledge", "attribution", "ledger.jsonl")
REGISTRY = os.path.join(WS, "knowledge", "experiments", "registry.json")
FIELDS = ("at", "skill", "card_ids", "action", "expect", "baseline",
          "result", "evidence", "experiment")


def read():
    if not os.path.exists(LEDGER):
        return []
    return [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]


def write(rows):
    directory = os.path.dirname(LEDGER)
    os.makedirs(directory, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".ledger-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, LEDGER)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--skill", required=True)
    a.add_argument("--action", required=True)
    a.add_argument("--expect", required=True)
    a.add_argument("--baseline", default="")
    a.add_argument("--experiment", default="")
    a.add_argument("--card-ids", nargs="*", default=[])
    u = sub.add_parser("update")
    u.add_argument("--experiment", required=True)
    u.add_argument("--result", required=True,
                   choices=["pending", "pass", "fail", "inconclusive"])
    u.add_argument("--evidence", default="")
    sub.add_parser("list")
    sub.add_parser("check")
    args = ap.parse_args()

    rows = read()
    if args.cmd == "add":
        rec = {"at": dt.date.today().isoformat(), "skill": args.skill,
               "card_ids": args.card_ids, "action": args.action, "expect": args.expect,
               "baseline": args.baseline, "result": "pending", "evidence": "",
               "experiment": args.experiment}
        rows.append(rec)
        write(rows)
        print(f"  ✅ 已登记 → {LEDGER}（共 {len(rows)} 条）")
        return 0
    if args.cmd == "update":
        hit = 0
        for r in rows:
            if r.get("experiment") == args.experiment:
                r["result"] = args.result
                r["evidence"] = args.evidence
                r["updated_at"] = dt.date.today().isoformat()
                hit += 1
        write(rows)
        print(f"  ✅ 更新 {hit} 条（{args.experiment} → {args.result}）" if hit
              else f"  ❌ 没找到 experiment={args.experiment}")
        return 0 if hit else 1

    if args.cmd == "check":
        reg = {}
        if os.path.exists(REGISTRY):
            with open(REGISTRY, encoding="utf-8") as handle:
                reg = {e["id"]: e for e in (json.load(handle).get("experiments") or [])}
        bad = []
        for r in rows:
            eid = r.get("experiment") or ""
            if not eid:
                bad.append((r.get("action", "?")[:40], "缺 experiment 字段"))
                continue
            e = reg.get(eid)
            if not e:
                bad.append((eid, "登记表里没有这个实验"))
                continue
            if e.get("status") in ("judged", "complete") and r.get("result") == "pending":
                bad.append((eid, "实验已判定，但台账仍为 pending"))
        if bad:
            print("  ❌ 归因台账与实验登记表不一致：")
            for a, why in bad:
                print(f"     {a} · {why}")
            return 1
        print(f"  ✅ 归因台账一致（{len(rows)} 条，实验均在登记表内，无「已判定但仍 pending」）")
        return 0

    if not rows:
        print("  （台账为空）")
        return 0
    print(f"  {'日期':<11} {'结果':<12} {'期望指标':<12} 技能 / 动作")
    for r in rows:
        print(f"  {r.get('at',''):<11} {r.get('result',''):<12} {r.get('expect','')[:11]:<12} "
              f"{r.get('skill','')} · {r.get('action','')[:52]}")
    pend = sum(1 for r in rows if r.get("result") == "pending")
    print(f"\n  合计 {len(rows)} 条 · 待判定 {pend} 条")
    return 0


if __name__ == "__main__":
    sys.exit(main())
