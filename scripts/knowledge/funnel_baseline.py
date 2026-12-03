#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""funnel_baseline.py — D1 第一方漏斗基线（样本不足就拒绝算比率）

## 为什么
cro-inquiry 技能里有一组「经验参考区间」（8–15% / 40–60% / ≥98% / 30–50%），
没有来源。要换成**本站自己的数字**，就得先看 D1 的事件量够不够。

## 规则（防止又造一组假基线）
- 只统计 D1 `site_events`
- 若某层入口事件 < 20 → **不输出该层比率**，只报计数与「样本不足」
- 输出窗口与拉取时点

用法：python3 scripts/knowledge/funnel_baseline.py [--days 30]
"""
import argparse, json, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
MIN_N = 20
LAYERS = [("page_view", "form_start"), ("form_start", "submit_attempt"),
          ("submit_attempt", "generate_lead")]


def q(sql):
    r = subprocess.run(["python3", "scripts/metrics/d1_query.py", "sql", sql],
                       cwd=WS, capture_output=True, text=True, timeout=180)
    out = r.stdout
    rows = []
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                rows.append(json.loads(line))
            except Exception:  # noqa: BLE001
                pass
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    # 2026-12-03：D1 新增 is_bot（UA 粗分类）与 form_name 两列 → 漏斗只算「非 bot」，
    # 但部署前的行 is_bot 为 NULL（未分类），单独计数，不混进"人类"。
    rows = q(f"SELECT name, COUNT(*) n, SUM(COALESCE(is_bot,0)) bots, "
             f"SUM(CASE WHEN is_bot IS NULL THEN 1 ELSE 0 END) unclassified, "
             f"MIN(created_at) first, MAX(created_at) last "
             f"FROM site_events WHERE created_at >= datetime('now','-{a.days} days') GROUP BY name")
    if not rows:
        print("  ⚠️ 查不到 site_events（或 D1 不可用）")
        return 0
    n = {r["name"]: int(r["n"]) for r in rows}
    # 2026-12-03 加：page_view 含自测与基建流量——先看国家分布再谈漏斗
    crows = q(f"SELECT country, COUNT(*) n FROM site_events WHERE name='page_view' "
              f"AND created_at >= datetime('now','-{a.days} days') GROUP BY country ORDER BY n DESC LIMIT 8")
    if crows:
        mix = {r["country"]: int(r["n"]) for r in crows}
        print(f"  page_view 国家分布（前 8）：{mix}")
        own = sum(v for k, v in mix.items() if k in ("TZ",))
        if own:
            print(f"   ⚠️ 其中 {own} 条来自 TZ（本会话所在时区/操作者）——"
                  f"**D1 page_view 不能当真实访问量**")

    first = min((r.get("first") or "") for r in rows)
    last = max((r.get("last") or "") for r in rows)
    print(f"  D1 site_events · 最近 {a.days} 天 · {first[:10]} ~ {last[:10]}")
    bots = {r["name"]: int(r.get("bots") or 0) for r in rows}
    unc = {r["name"]: int(r.get("unclassified") or 0) for r in rows}
    for k in ("page_view", "form_start", "submit_attempt", "generate_lead", "submit_failure"):
        tot = n.get(k, 0)
        b = bots.get(k, 0); u = unc.get(k, 0)
        human = tot - b - u
        print(f"   {k:<16} 总 {tot:<4} · bot {b:<3} · 未分类(部署前) {u:<4} → **非 bot {human}**")
    print()
    print("  分层通过率：")
    # 2026-12-03：比率只用「非 bot 且已分类」的计数；未分类（部署前）不算人类
    human = {k: n.get(k, 0) - bots.get(k, 0) - unc.get(k, 0) for k in n}
    for top, bot in LAYERS:
        t, b = human.get(top, 0), human.get(bot, 0)
        if t < MIN_N:
            print(f"   {top} → {bot}: ⛔ 样本不足（入口 {t} < {MIN_N}），不算比率")
            continue
        print(f"   {top} → {bot}: {b/t*100:.1f}%（{b}/{t}）")
    if n.get("form_start", 0) < MIN_N:
        print("\n  结论：D1 事件量不足以校准漏斗通过率；**不要用外部经验区间当达标线**。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
