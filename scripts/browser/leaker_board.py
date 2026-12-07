#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""leaker_board.py — 浏览器标签「谁留下的」排行（传达到位的依据）

## 背景（2026-12-07 用户指出）
有虚拟同事跑完不关标签。此前 patrol 台账只记 session 名（brevo/quora），
无法点名到脚本/档位。2026-12-07 起 wb.py 在 nav 时写 tab-owners.jsonl，
本脚本把「残留」与「打开者」按 argv 聚合，产出可执行的问责/提醒名单。

用法：
  python3 scripts/browser/leaker_board.py            # 近 30 天
  python3 scripts/browser/leaker_board.py --days 7
退出码 0
"""
import argparse, datetime as dt, json, os
from collections import Counter, defaultdict

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATROL = os.path.join(WS, "08-execution/tech/browser-patrol.jsonl")
OWNERS = os.path.join(WS, "08-execution/tech/tab-owners.jsonl")


def load(path):
    if not os.path.exists(path):
        return []
    out = []
    for l in open(path, encoding="utf-8"):
        l = l.strip()
        if not l:
            continue
        try:
            out.append(json.loads(l))
        except Exception:  # noqa: BLE001
            pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    cut = (dt.datetime.now() - dt.timedelta(days=a.days)).isoformat()
    patrol = [r for r in load(PATROL) if r.get("at", "") >= cut]
    owners = [r for r in load(OWNERS) if r.get("at", "") >= cut]
    by_sess = Counter()
    batches = 0
    for r in patrol:
        if r.get("leftover_total"):
            batches += 1
        for s in r.get("sessions") or []:
            by_sess[s["session"]] += s.get("count", 0)
    # 归因：优先用台账里记的 owners，其次用 tab-owners 最近记录
    by_owner = Counter()
    for r in patrol:
        for o in r.get("owners") or []:
            by_owner[o.get("last_open_by") or "?"] += 1
    last_by_sess = {}
    for r in owners:
        last_by_sess[r.get("session")] = r.get("argv") or "?"

    print(f"  近 {a.days} 天：巡检 {len(patrol)} 次 · 有残留 {batches} 次 · 残留标签 {sum(by_sess.values())} 个")
    if by_sess:
        print("  按会话：")
        for s, n in by_sess.most_common():
            who = last_by_sess.get(s, "（无打开记录）")
            print(f"   {s:<12} {n:>2} 个 · 最近打开者: {who[:90]}")
    if by_owner:
        print("  按打开者（台账归因）：")
        for o, n in by_owner.most_common(8):
            print(f"   {n:>2} 次 · {o[:100]}")
    if not by_sess:
        print("  ✅ 期间无残留")
    print("\n  传达到位清单（把这几条发到对应档位/人）：")
    for s, n in by_sess.most_common():
        who = last_by_sess.get(s, "未知")
        print(f"   · {s}：{n} 个残留来自 `{who[:70]}` → 下次跑完必须 `wb.py hygiene` 并确认 ✅")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
