#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""feedback.py — 卡片反馈通道（把"这条不对"变成可追踪的复核任务）

## 为什么（机制自评第 7 条第 1 项）
此前**没有用户/同事反馈回路**：有人说某张卡不对，只能口头说，卡片不会变。
这个脚本把外部反馈写进台账，并把卡片标记为需要复核，让 freshness/周检接管。

## 用法
  python3 scripts/knowledge/feedback.py add --card <id> --note "客户说 X 不成立" --by kerry
  python3 scripts/knowledge/feedback.py list           # 未关闭的反馈
  python3 scripts/knowledge/feedback.py close --card <id> --resolution "已按新证据改写"

写文件：
  knowledge/feedback.jsonl          （append-only 台账）
  knowledge/cards/2026-12.json      （打 needs_review / review_due=today）
"""
import argparse, datetime as dt, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
FB = os.path.join(WS, "knowledge/feedback.jsonl")
CARDS = os.path.join(WS, "knowledge/cards/2026-12.json")


def load_fb():
    rows = []
    if os.path.exists(FB):
        for line in open(FB, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:  # noqa: BLE001
                    pass
    return rows


def append(rec):
    with open(FB, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def cards():
    return json.load(open(CARDS, encoding="utf-8"))


def save_cards(d):
    json.dump(d, open(CARDS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("add"); a1.add_argument("--card", required=True)
    a1.add_argument("--note", required=True); a1.add_argument("--by", default="user")
    a2 = sub.add_parser("list")
    a3 = sub.add_parser("close"); a3.add_argument("--card", required=True)
    a3.add_argument("--resolution", required=True)
    a = ap.parse_args()

    if a.cmd == "list":
        rows = load_fb()
        open_rows = {}
        for r in rows:
            if r.get("kind") == "close":
                open_rows.pop(r["card"], None)
            else:
                open_rows[r["card"]] = r
        if not open_rows:
            print("  没有未关闭的反馈")
            return 0
        print(f"  未关闭反馈 {len(open_rows)} 条：")
        for cid, r in open_rows.items():
            print(f"   · {cid} · {r['by']} · {r['at'][:10]} · {r['note'][:70]}")
        return 0

    if a.cmd == "change":
        return 0

    d = cards()
    card = next((c for c in d["cards"] if c["id"] == a.card), None)
    if a.cmd == "add":
        if not card:
            print(f"  ❌ 没有这张卡：{a.card}")
            return 1
        append({"kind": "add", "card": a.card, "note": a.note, "by": a.by,
                "at": dt.datetime.now().isoformat(timespec="seconds")})
        card["needs_review"] = True
        card.setdefault("feedback_history", []).append(
            {"at": dt.date.today().isoformat(), "by": a.by, "note": a.note})
        save_cards(d)
        print(f"  ✅ 已登记反馈并标记复核：{a.card}")
        print("     → 周检的 freshness 会把它列为需复核；处理完用 `feedback.py close`")
        return 0

    if a.cmd == "close":
        if not card:
            print(f"  ❌ 没有这张卡：{a.card}")
            return 1
        append({"kind": "close", "card": a.card, "note": a.resolution,
                "at": dt.datetime.now().isoformat(timespec="seconds")})
        card["needs_review"] = False
        card["reviewed_at"] = dt.date.today().isoformat()
        card["review_note"] = (card.get("review_note") or "") + f" | 反馈处理：{a.resolution}"
        save_cards(d)
        print(f"  ✅ 已关闭反馈：{a.card}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
