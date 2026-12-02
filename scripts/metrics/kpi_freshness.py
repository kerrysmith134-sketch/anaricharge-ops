#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kpi_freshness.py — 防止「读数冻在旧文件」的事故复发。

为什么要有它（2026-11-22 真实事故）：
  flywheel.py 的 gsc_latest() 曾用 `sorted(glob(...))[-1]` 按**文件名**取最新，
  而 `gsc-cannibal-20261110.json` 字母序排在 `gsc-2026xxxx.json` 之后，
  于是 A.org_impressions_28d / clicks / 页均展示 被冻在 11-10 的数据上 12 天
  （3502/30/12.8，真实 6223/44/22.8）。这类错误不会报错，只会静默给出旧数字。

本脚本做三件事：
  1. 用「文件名日期」找出真正最新的 GSC 拉数文件；
  2. 由该文件重算 展示 / 点击 / 页均展示；
  3. 与 state.json 最后一次快照对比，偏差 > 2% 即报警（exit 1），提示重跑 snapshot。

用法：python3 scripts/metrics/kpi_freshness.py [--json]
退出码：0 一致 / 1 不一致或数据缺失
"""
import argparse
import glob
import json
import os
import re
import sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FW = os.path.join(WS, "08-execution", "flywheel")
TOL = 0.02


def latest_gsc():
    best, best_d = None, ""
    for f in glob.glob(os.path.join(WS, "08-execution", "gsc-*.json")):
        m = re.search(r"gsc-(\d{8})\.json$", os.path.basename(f))
        if m and m.group(1) > best_d:
            best, best_d = f, m.group(1)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    f = latest_gsc()
    if not f:
        print("❌ 找不到 GSC 拉数文件 08-execution/gsc-YYYYMMDD.json")
        return 1
    g = json.load(open(f, encoding="utf-8"))
    pt = g.get("page_totals") or {}
    imp, clk = pt.get("impressions"), pt.get("clicks")

    st = json.load(open(os.path.join(FW, "state.json"), encoding="utf-8"))
    hist = st.get("history") or []
    if not hist:
        print("❌ state.json 没有 history，先跑 flywheel snapshot")
        return 1
    last = hist[-1]
    kv = last.get("kpis") or last.get("values") or {}
    pages = (st.get("kpis", {}).get("A.indexable_pages") or {})
    n_pages = kv.get("A.indexable_pages") or pages.get("value")
    page_avg = round(imp / n_pages * 30 / 28, 1) if (imp and n_pages) else None

    checks = [
        ("A.org_impressions_28d", kv.get("A.org_impressions_28d"), imp),
        ("A.org_clicks_28d", kv.get("A.org_clicks_28d"), clk),
        ("A.impressions_per_page_month", kv.get("A.impressions_per_page_month"), page_avg),
    ]
    bad = []
    for name, recorded, fresh in checks:
        if recorded is None or fresh is None:
            bad.append({"kpi": name, "recorded": recorded, "fresh": fresh, "why": "缺值"})
            continue
        diff = abs(recorded - fresh) / max(1.0, abs(fresh))
        if diff > TOL:
            bad.append({"kpi": name, "recorded": recorded, "fresh": fresh,
                        "diff_pct": round(diff * 100, 1)})

    out = {"gsc_file": os.path.basename(f), "snapshot_at": last.get("at") or last.get("date"),
           "page_avg": page_avg, "mismatches": bad}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print("数据文件: %s | 快照: %s" % (out["gsc_file"], out["snapshot_at"]))
        for name, recorded, fresh in checks:
            print("  %-32s 快照=%-8s 重算=%-8s" % (name, recorded, fresh))
        if bad:
            print("\n❌ 不一致（>%.0f%%）：KPI 读数可能冻在旧文件上，请跑 "
                  "`python3 scripts/metrics/flywheel.py snapshot` 后复查" % (TOL * 100))
        else:
            print("\n✅ KPI 与最新 GSC 文件一致")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
