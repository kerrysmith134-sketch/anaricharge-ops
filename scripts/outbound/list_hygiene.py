#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""list_hygiene.py — 外联名单卫生检查（去重 / 抑制 / 格式 / 陈旧）。

为什么要有它（2026-11-23 复盘补齐 P0 缺口）：
  抑制台账 `ops/suppression.json` 和 `suppression.py` 早就有，但**没有周期性检查**：
  名单跨 4 个来源（prospect-pool / leads-ready / media-targets / reply-triage），
  同一邮箱可能既在池子里又在抑制表里；也没人查邮箱格式和"半年没动"的僵尸条目。
  WAVE3 退信 30% 之后，这件事不能再靠自觉。

检查项：
  1. duplicate   同一邮箱出现在多个来源（发送时会重复触达）
  2. suppressed  在抑制台账里却仍在活跃名单（发送前必须剔除）
  3. invalid     邮箱格式明显非法（无 @ / 空格 / 常见错字域）
  4. stale       超过 180 天未更新的条目（建议重新验证或下线）

输出：ops/list-hygiene.json（插件 anari_list_hygiene 读它）
用法：python3 scripts/outbound/list_hygiene.py [--json]
退出码：0 无严重问题 / 1 有 suppressed 命中（必须在发送前处理）
"""
import argparse
import json
import os
import re
import sys
import datetime as dt

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(WS, "ops", "list-hygiene.json")
SOURCES = [
    ("prospect-pool", os.path.join(WS, "08-execution", "marketing-outbound", "prospect-pool.jsonl")),
    ("leads-ready", os.path.join(WS, "08-execution", "marketing-outbound", "leads-ready-20261107.json")),
    ("reply-triage", os.path.join(WS, "08-execution", "marketing-outbound", "reply-triage.json")),
    ("suppression", os.path.join(WS, "ops", "suppression.json")),
]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
STALE_DAYS = 180


def load_emails():
    """返回 [(source, email, last_seen_date)]。"""
    rows = []
    for name, path in SOURCES:
        if not os.path.exists(path):
            continue
        try:
            if path.endswith(".jsonl"):
                for line in open(path, encoding="utf-8"):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        d = json.loads(line)
                    except Exception:  # noqa: BLE001
                        continue
                    e = d.get("email") or d.get("to") or d.get("address")
                    if e:
                        rows.append((name, str(e).lower().strip(), d.get("updated_at") or d.get("added_at") or ""))
            else:
                d = json.load(open(path, encoding="utf-8"))
                if name == "suppression":
                    for x in d.get("entries") or []:
                        v = x.get("value") or x.get("email")
                        if v:
                            rows.append((name, str(v).lower().strip(), x.get("at") or d.get("updated_at") or ""))
                elif name == "reply-triage":
                    for x in d.get("rows") or []:
                        rows.append((name, str(x.get("email") or "").lower().strip(), x.get("last_seen") or ""))
                else:
                    items = d if isinstance(d, list) else (d.get("leads") or d.get("rows") or [])
                    for x in items:
                        e = x.get("email") or x.get("to")
                        if e:
                            rows.append((name, str(e).lower().strip(), x.get("added_at") or x.get("created_at") or ""))
        except Exception:  # noqa: BLE001
            continue
    return [r for r in rows if r[1]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    rows = load_emails()
    by_email = {}
    for src, email, seen in rows:
        by_email.setdefault(email, []).append({"source": src, "last_seen": seen})

    supp_path = os.path.join(WS, "ops", "suppression.json")
    suppressed = set()
    try:
        sd = json.load(open(supp_path, encoding="utf-8"))
        for x in sd.get("entries") or []:
            v = (x.get("value") or x.get("email") or "").lower().strip()
            if v:
                suppressed.add(v)
    except Exception:  # noqa: BLE001
        pass

    today = dt.date.today()
    duplicates, hits, invalid, stale = [], [], [], []
    for email, refs in by_email.items():
        active = [r for r in refs if r["source"] != "suppression"]
        if len({r["source"] for r in active}) > 1:
            duplicates.append({"email": email, "sources": sorted({r["source"] for r in active})})
        if email in suppressed and active:
            hits.append({"email": email, "active_sources": sorted({r["source"] for r in active})})
        if not EMAIL_RE.match(email):
            invalid.append({"email": email, "sources": sorted({r["source"] for r in refs})})
        for r in active:
            s = str(r.get("last_seen") or "")
            if len(s) >= 10:
                try:
                    age = (today - dt.date.fromisoformat(s[:10])).days
                except Exception:  # noqa: BLE001
                    continue
                if age > STALE_DAYS:
                    stale.append({"email": email, "source": r["source"], "age_days": age})
                    break

    out = {
        "at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "total_emails": len(by_email),
        "duplicates": duplicates,
        "suppressed_but_active": hits,
        "invalid": invalid,
        "stale": stale,
        "thresholds": {"stale_days": STALE_DAYS},
        "note": ("suppressed_but_active 是最严重的一项：发送前必须剔除。"
                 "invalid 多为抓取错误；stale 只是提醒重新验证，不等于删除。"),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print("名单 %d 个邮箱：重复 %d / 抑制未剔 %d / 格式非法 %d / 陈旧 %d"
              % (len(by_email), len(duplicates), len(hits), len(invalid), len(stale)))
        for x in hits[:5]:
            print("  ⛔ 抑制未剔:", x["email"], x["active_sources"])
        for x in duplicates[:5]:
            print("  ⚠️  重复:", x["email"], x["sources"])
        for x in invalid[:5]:
            print("  ⚠️  非法:", x["email"])
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
