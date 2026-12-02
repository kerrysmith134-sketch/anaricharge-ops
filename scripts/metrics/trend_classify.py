#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""trend_classify.py — 给周趋势加上「可解释状态」归类（只读 growth-trend.json，不改原脚本）

## 为什么单独写而不是改 growth_trend.py
2026-12-02：我直接改 growth_trend.py 时把缩进写坏、脚本变成语法错误，只能 git 还原。
那是个已验证在用的脚本 —— 为了加一个「归类」功能去动它，风险大于收益。
所以改成：**读它的输出，另写一个归类层。**

## 归类（来自知识卡 ai_summary_click_collapse）
| class | 判据 | 含义 |
|---|---|---|
| ai_absorption | 曝光/日 +10% 以上，但点击未跟涨 | AI 摘要吸收流量，可解释，不是事故 |
| broad_decline | 曝光/日 与 点击/日 双降 | 真下滑（排名/收录/需求）|
| churn_risk | 单周改动页面 >60 或改版 >150 | 变更过密（11 月事故根因）|
| normal | 其余 | — |

用法：python3 scripts/metrics/trend_classify.py [--weeks 6]
"""
import argparse, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
SRC = os.path.join(WS, "08-execution/tech/trend/growth-trend.json")


def classify(cur, prev):
    if not prev:
        return "baseline"
    di = (cur["impr_per_day"] - prev["impr_per_day"]) / max(prev["impr_per_day"], 1)
    dc = (cur["clicks_per_day"] - prev["clicks_per_day"]) / max(prev["clicks_per_day"], 0.01)
    if cur.get("files_changed", 0) > 60 or cur.get("edits", 0) > 150:
        return "churn_risk"
    if di > 0.10 and cur["clicks_per_day"] <= prev["clicks_per_day"]:
        return "ai_absorption"
    if di < -0.05 and dc < -0.10:
        return "broad_decline"
    return "normal"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int, default=6)
    a = ap.parse_args()
    if not os.path.exists(SRC):
        print("  缺少 growth-trend.json，先跑 growth_trend.py")
        return 1
    d = json.load(open(SRC, encoding="utf-8"))
    weeks = d.get("weeks") or []
    print("  | 周 | 点击/日 | 曝光/日 | 位次 | 归类 |")
    print("  |---|---|---|---|---|")
    prev = None
    for w in weeks[-a.weeks:]:
        c = classify(w, prev)
        print(f"  | {w['start']}~{w['end']} | {w['clicks_per_day']} | {w['impr_per_day']} | "
              f"{w.get('position', '—')} | **{c}** |")
        prev = w
    ic = {}
    prev = None
    for w in weeks:
        ic[classify(w, prev)] = ic.get(classify(w, prev), 0) + 1
        prev = w
    print(f"\n  分布：{ic}")
    print("  读法：ai_absorption 不是事故，别当异常处理；churn_risk 才是 11 月下滑的真凶。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
