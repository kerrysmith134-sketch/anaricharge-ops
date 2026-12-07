#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""board_refresh.py — 周一首件事：把团队板周期/目标刷成真实数字

## 为什么（2026-12-07 团队盘点发现）
`ops/team-board.json` 的 `cycle` 停在 **W48（11-24→11-30）**，而今天已 W50；
7 个周目标里 `current` 是手写的旧值。**管理层的第 0 步是"目标和周期是对的"**，
否则每周复盘都在对着一周前的数字讨论。

## 做什么（幂等，只改三处）
1. `cycle` → 今天所在 ISO 周与区间
2. `weekly_goals[].current` → 从 `north_star.py` 最新看板按 metric 映射刷新
3. `updated_at` / `refreshed_by`

映射（metric 关键词 → northstar 字段）：
  收录率 → indexing.coverage_pct · D1 询盘 → inquiries_d1.count · 外联有效动作 → marketing_outbound.sent
  引用域 → referring_domains.domains · 内容上线 → 不动（周内累积）· 社媒 → 不动

用法：
  python3 scripts/team/board_refresh.py --dry
  python3 scripts/team/board_refresh.py
退出码 0
"""
import argparse, datetime as dt, glob, json, os

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOARD = os.path.join(WS, "ops/team-board.json")


def latest_north():
    fs = glob.glob(os.path.join(WS, "08-execution/dashboard/north-star-*.json"))
    if not fs:
        return {}
    return json.load(open(max(fs, key=os.path.getmtime), encoding="utf-8"))


def pick(ns, keys, default=None):
    cur = ns
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    b = json.load(open(BOARD, encoding="utf-8"))
    ns = latest_north()
    s = ns.get("sections") or {}
    today = dt.date.today()
    iso = today.isocalendar()
    monday = today - dt.timedelta(days=iso.weekday - 1)
    sunday = monday + dt.timedelta(days=6)
    new_cycle = f"W{iso.week} ({monday.isoformat()} → {sunday.isoformat()})"

    mapping = [
        ("收录率", ["indexing", "coverage_pct"], "%"),
        ("询盘", ["inquiries_d1", "count"], " 条"),
        ("外联", ["marketing_outbound", "sent"], "/40"),
        ("引用域", ["referring_domains", "domains"], ""),
    ]
    changed = []
    for g in b.get("weekly_goals") or []:
        metric = str(g.get("metric") or "")
        for kw, path, suffix in mapping:
            if kw in metric:
                v = pick(s, path)
                if v is None:
                    continue
                cur = f"{v}{suffix}" if suffix != "%" else f"{v:.1f}%"
                if str(g.get("current")) != cur:
                    changed.append((g.get("id"), metric, g.get("current"), cur))
                    g["current"] = cur
                break
    # 目标状态按数字重判（只处理「≥N」这种简单目标；其它保持原样）
    import re as _re
    for g in b.get("weekly_goals") or []:
        m = _re.match(r"\s*≥\s*([\d.]+)", str(g.get("target") or ""))
        nums = _re.findall(r"[\d.]+", str(g.get("current") or ""))
        if m and nums:
            try:
                if float(nums[0]) < float(m.group(1)):
                    g["status"] = "at_risk"
                elif g.get("status") == "at_risk":
                    g["status"] = "on_track"
            except ValueError:
                pass

    old_cycle = b.get("cycle")
    b["cycle"] = new_cycle
    b["updated_at"] = today.isoformat()
    b["refreshed_by"] = "board_refresh.py"
    print(f"  cycle: {old_cycle} → {new_cycle}")
    if changed:
        print("  目标 current 变更：")
        for gid, metric, old, new in changed:
            print(f"   {gid} {metric}: {str(old)[:22]} → {new}")
    else:
        print("  目标 current 无需变更")
    if a.dry:
        print("  （--dry，未写入）")
        return 0
    json.dump(b, open(BOARD, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ✅ 已写 {BOARD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
