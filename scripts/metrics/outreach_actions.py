#!/usr/bin/env python3
"""outreach_actions.py — 外联有效动作计数（M1 KPI 重定义 2026-11-25）

## 定义
「外联有效动作」= 所有**可验证的对外触达**，按渠道分别计数：
  - cold_email        冷邮件实发（Instantly analytics sent，不含队列）
  - media_pitch       媒体/编辑首触（Gmail Sent 实核）
  - guest_post_submission  客稿投递（Gmail Sent + 交付件截图）
  - form_submission   表单/目录提交（提交回执/确认页）
  - partner_first_touch   伙伴/集成商首触（Gmail Sent 实核）

## 证据规则
每条 ledger 行必须带 evidence（文件路径/截图/API）与 verified_by；没有证据的不计数。
账本：ops/outreach-ledger.jsonl（append-only）；本脚本只读并汇总。

用法：python3 scripts/metrics/outreach_actions.py [--json]
输出：08-execution/dashboard/outreach-actions-<date>.json
"""
import argparse
import datetime as dt
import json
import os
import sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEDGER = os.path.join(WS, "ops", "outreach-ledger.jsonl")
OUT_DIR = os.path.join(WS, "08-execution", "dashboard")

CHANNELS = ["cold_email", "media_pitch", "guest_post_submission", "form_submission", "partner_first_touch"]
LABELS = {
    "cold_email": "冷邮件实发",
    "media_pitch": "媒体/编辑首触",
    "guest_post_submission": "客稿投递",
    "form_submission": "表单/目录提交",
    "partner_first_touch": "伙伴/集成商首触",
}


def load_rows():
    rows = []
    if not os.path.exists(LEDGER):
        return rows
    for line in open(LEDGER, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("evidence") and r.get("verified_by") and r.get("channel") in CHANNELS:
            r["count"] = int(r.get("count") or 0)
            rows.append(r)
    return rows


def summarize(rows):
    by = {c: 0 for c in CHANNELS}
    entries = []
    for r in rows:
        by[r["channel"]] += r["count"]
        entries.append({
            "date": r.get("date"), "channel": r["channel"], "count": r["count"],
            "evidence": r.get("evidence"), "verified_by": r.get("verified_by"),
            "note": r.get("note"),
        })
    total = sum(by.values())
    return {
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "definition": "M1 外联有效动作（2026-11-25 重定义）：冷邮件 + 媒体首触 + 客稿投递 + 表单提交 + 伙伴首触，逐条须有证据",
        "by_channel": by,
        "labels": LABELS,
        "total": total,
        "entries": entries,
        "ledger": os.path.relpath(LEDGER, WS),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    data = summarize(load_rows())
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "outreach-actions-%s.json" % dt.date.today().isoformat())
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
    else:
        print("外联有效动作（M1 重定义）：%d" % data["total"])
        for c in CHANNELS:
            print("  %-22s %3d  %s" % (LABELS[c], data["by_channel"][c], c))
        print("  → %s" % os.path.relpath(out, WS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
