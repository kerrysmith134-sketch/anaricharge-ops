#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""targets_check.py — 本月目标校准文件是否存在且未过期

## 为什么
2026-12-05 前，north_star 的目标对照表一直显示 **M1（至 2026-11-30）**——
那个周期已过期 5 天，看板却在拿旧目标算"落后项"。
现在 north_star 优先读 `knowledge/targets-YYYY-MM.json`；本脚本确保它存在。

退出码：0 存在（信息性提示）/ 1 缺失（每月 1 日应生成）
"""
import datetime as dt, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"


def main():
    today = dt.date.today()
    p = os.path.join(WS, "knowledge", "targets-%s.json" % today.strftime("%Y-%m"))
    if not os.path.exists(p):
        print(f"  ⚠️ 缺本月校准目标：{os.path.basename(p)}")
        print("     生成方式：照 knowledge/calibration-2026-12.md 的方法（实测单位经济反算）写一份")
        print("     在补上之前，north_star 会回落到 flywheel state 的旧目标（可能是过期周期）")
        return 1
    d = json.load(open(p, encoding="utf-8"))
    tg = d.get("targets") or {}
    print(f"  本月校准：{d.get('cycle')} · {len(tg)} 项 · 依据 {str(d.get('basis'))[:50]}")
    for k in ("D.saqo", "D.pipeline_usd", "B.inquiries"):
        if k in tg:
            print(f"     {k} = {tg[k]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
