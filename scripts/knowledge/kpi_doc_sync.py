#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kpi_doc_sync.py — 文档里的 GSC 数字是否与最新拉取一致

## 为什么（2026-12-06）
`gsc-20261206.json` 在 16:00 被重新拉取（窗口后移一天：70→73 点击、10,547→11,060 展示），
而 4 份文档仍写旧数字——**没有任何检查会发现**。KPI 数字过期会让读者对现状误判。

## 规则
- 读最新一次 `08-execution/daily/gsc-2*.json` 的 clicks/impressions
- 扫描关键文档里的 `N 点击 ... M 展示` 断言
- **与最新一致 → OK**；**等于上一次拉取 → 警告（滞后一天，需注明窗口）**；其它 → 失败

用法：python3 scripts/knowledge/kpi_doc_sync.py [--strict]
退出码：0 / 1（--strict 且有失败）
"""
import argparse, glob, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
DOCS = ["knowledge/STATUS.md", "knowledge/HANDOFF-INDEX.md",
        "knowledge/reports/2026-12-06-final-state.md",
        "knowledge/reports/2026-12-06-closing-statement.md",
        "knowledge/reports/2026-12-06-objective-evidence-map.md"]


def pulls():
    fs = sorted(glob.glob(os.path.join(WS, "08-execution/daily/gsc-2*.json")), key=os.path.getmtime)
    out = []
    for f in fs[-2:]:
        try:
            d = json.load(open(f, encoding="utf-8"))
            clicks = sum(r.get("clicks", 0) for r in (d.get("pages") or []))
            imps = sum(r.get("impressions", 0) for r in (d.get("pages") or []))
            out.append((os.path.basename(f), clicks, imps))
        except Exception:  # noqa: BLE001
            continue
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    ps = pulls()
    if not ps:
        print("  （没有 GSC 拉取文件）"); return 0
    latest = ps[-1]
    prev = ps[-2] if len(ps) > 1 else None
    print(f"  最新拉取：{latest[0]} · {latest[1]} 点击 / {latest[2]} 展示"
          + (f" · 上次：{prev[0]} {prev[1]}/{prev[2]}" if prev else ""))
    fails, lags = [], []
    for rel in DOCS:
        p = os.path.join(WS, rel)
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8").read()
        for m in re.finditer(r"(\d{1,3})\s*点击\s*[/·]?\s*(\d{1,3},?\d{3})\s*展示", t):
            c = int(m.group(1)); i = int(m.group(2).replace(",", ""))
            if (c, i) == (latest[1], latest[2]):
                continue
            if prev and (c, i) == (prev[1], prev[2]):
                lags.append((rel, c, i)); continue
            fails.append((rel, c, i))
    if lags:
        print(f"  ⚠️ {len(lags)} 处是上一次拉取的数字（需注明窗口/来源）：")
        for rel, c, i in lags[:5]:
            print(f"     {rel} · {c} 点击 / {i} 展示")
    if fails:
        print(f"  ❌ {len(fails)} 处既非最新也非上一次（数字过期或写错）：")
        for rel, c, i in fails[:5]:
            print(f"     {rel} · {c} 点击 / {i} 展示")
    if not lags and not fails:
        print("  ✅ 文档 KPI 与最新拉取一致")
    return 0 if not (a.strict and fails) else 1


if __name__ == "__main__":
    sys.exit(main())
