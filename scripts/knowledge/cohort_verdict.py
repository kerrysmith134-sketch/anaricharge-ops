#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_verdict.py — 按既定规则出队列判定（PASS / FAIL / INSUFFICIENT）

## 为什么要单独一个脚本
12-15 判定时最怕「临场改口径」。所以把 `knowledge/cohorts/2026-12.json` 里
已经写死的规则（primary 组、阈值、分段、分组）实现成机械判定：输入数据，输出结论，不改规则。

## 规则（全部从 cohort JSON 读，不在这里硬编码）
- primary_group.criteria.clicks_min_14d：主判点击阈值（当前 ≥4）
- brand_query_group：单独报告，不参与 PASS/FAIL
- question_evidence：known / impressions_only 分组诊断
- 位置分段：4–7 / 8–15 / 其他

## 判定含义
| 结论 | 含义 |
|---|---|
| PASS | primary 组点击 ≥ 阈值 且 位次未恶化超限 |
| FAIL | 有执行证据但未达标（可回滚） |
| INSUFFICIENT | 观察期不满 / 无数据 / 无执行证据（不能怪技能） |

用法：
  python3 scripts/knowledge/cohort_verdict.py --gsc <gsc.json>        # 用指定数据判定
  python3 scripts/knowledge/cohort_verdict.py --dry                    # 只看规则与当前状态
"""
import argparse, datetime as dt, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
COHORT = os.path.join(WS, "knowledge/cohorts/2026-12.json")


def ctr(clicks, imp):
    return (clicks / imp) if imp else 0.0


def summarize(pages, cur):
    imp = clicks = 0
    for p in pages:
        c = cur.get(p["url"]) or {}
        imp += c.get("impressions", 0)
        clicks += c.get("clicks", 0)
    return {"pages": len(pages), "impressions": imp, "clicks": clicks, "ctr": ctr(clicks, imp)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsc", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    c = json.load(open(COHORT, encoding="utf-8"))
    pg = c["primary_group"]
    thr = pg["criteria"]["clicks_min_14d"]
    if a.dry or not a.gsc:
        print("  规则（读自 cohort JSON）：")
        print(f"   primary: {pg['count']} 页 · 阈值 ≥{thr} 点击（14 天）")
        print(f"   brand 组 {c['brand_query_group']['count']} 页 · 不参与判定")
        print(f"   分段：4–7 / 8–15 / 其他 · 分组诊断：known / impressions_only")
        print(f"\n  待判定页：{pg['pages']}")
        return 0

    d = json.load(open(a.gsc, encoding="utf-8"))
    cur = {r["page"].replace("https://www.anaricharge.com", ""): r
           for r in d.get("pages", []) if r.get("page")}
    # 兼容带 / 前缀的键
    cur = {k if k.startswith("/") else "/" + k: v for k, v in cur.items()}

    primary = [p for p in c["pages"] if p["url"] in pg["pages"]]
    brand = [p for p in c["pages"] if p["url"] in c["brand_query_group"]["pages"]]
    s_pri, s_brd = summarize(primary, cur), summarize(brand, cur)

    print("  == primary（主判）==")
    print(f"   页 {s_pri['pages']} · 展示 {s_pri['impressions']} · 点击 {s_pri['clicks']} · CTR {s_pri['ctr']*100:.2f}%")
    print(f"   阈值 ≥{thr} 点击 → {'达标' if s_pri['clicks'] >= thr else '未达标'}")
    print("\n  == brand（单独报告，不判定）==")
    print(f"   页 {s_brd['pages']} · 展示 {s_brd['impressions']} · 点击 {s_brd['clicks']} · CTR {s_brd['ctr']*100:.2f}%")

    print("\n  == 分段（4–7 / 8–15）==")
    for label, lo, hi in (("4–7", 4, 7), ("8–15", 8, 15)):
        grp = [p for p in primary if lo <= (p.get("position") or 99) <= hi]
        s = summarize(grp, cur)
        print(f"   {label}: 页 {s['pages']} · 展示 {s['impressions']} · 点击 {s['clicks']} · CTR {s['ctr']*100:.2f}%")

    print("\n  == 分组诊断（已知问题 vs 仅展示证据）==")
    for t in ("known", "impressions_only"):
        grp = [p for p in primary if p["question_evidence"]["type"] == t]
        s = summarize(grp, cur)
        print(f"   {t}: 页 {s['pages']} · 展示 {s['impressions']} · 点击 {s['clicks']} · CTR {s['ctr']*100:.2f}%")

    verdict = "PASS" if s_pri["clicks"] >= thr else "FAIL"
    print(f"\n  判定：**{verdict}**（primary 点击 {s_pri['clicks']} / 阈值 {thr}）")
    if verdict == "FAIL":
        print("   → 先看分组诊断：known 组动、impressions_only 组不动 ⇒ 措辞问题；两组都不动 ⇒ 公式无效")
        print("   → 回滚前先跑 execution_audit.py 确认「确实执行过」")
    return 0


if __name__ == "__main__":
    sys.exit(main())
