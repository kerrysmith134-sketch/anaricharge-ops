#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""batch2_report.py — 第二批（6 页 CTR 修复）判定骨架

## 为什么
第一批（12-13）有 `verdict_report.py`；第二批（12-14）没有对应工具，12-29 会临时手算。
本脚本把预注册里的口径写死：基线 7 点击、PASS ≥14、部分 8–13、FAIL ≤7，窗口 12-14~12-27。

## 用法
  python3 scripts/knowledge/batch2_report.py --gsc 08-execution/daily/gsc-cohort-2026-12-27.json --out knowledge/reports/2026-12-29-batch2-verdict.md
退出码：0
"""
import argparse, json, os, sys

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from workspace_config import resolve_workspace  # noqa: E402

WS = str(resolve_workspace())
PAGES = [
    "/blog/ev-charging-station-maintenance",
    # 2026-12-12 修正案 A：该页在 12-14 执行前已被存量刷新档位改过 title → 剔除主判
    # "/blog/ev-charger-maintenance-contracts",
    "/regulations/eu-afir",
    "/blog/ev-charging-business-plan",
    "/blog/gas-station-ev-charging-retrofit",
    "/blog/ev-charger-uptime-sla-measurement",
]
BASELINE_CLICKS = 7          # 11-08~12-05，6 页合计
PASS_MIN, PARTIAL_MIN, FAIL_MAX = 14, 8, 7
WINDOW = ("2026-12-14", "2026-12-27")
JUDGE_DAY = "2026-12-29"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsc", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--prereg", default="knowledge/preregistration-batch2-2026-12.md")
    a = ap.parse_args()

    if not os.path.isabs(a.gsc):
        a.gsc = os.path.join(WS, a.gsc)
    if not os.path.isfile(a.gsc):
        ap.error(f"GSC evidence file does not exist: {a.gsc}")

    d = json.load(open(a.gsc, encoding="utf-8"))
    rows = {r["page"].replace("https://www.anaricharge.com", ""): r for r in (d.get("pages") or [])}
    win = d.get("window") or {}
    lines = ["# 第二批 6 页 CTR 判定（骨架由 batch2_report.py 生成）\n",
             "> **结论与措辞由人写**；脚本只做机械汇总，不替你下判断。\n",
             f"- 数据文件：`{a.gsc}`",
             f"- 窗口：{win.get('start','?')} ~ {win.get('end','?')}（预注册要求 {WINDOW[0]}~{WINDOW[1]}）",
             f"- 判定日：{JUDGE_DAY}",
             f"- 预注册：`{a.prereg}`",
             f"- 基线：**5 页**合计点击 **{BASELINE_CLICKS}**（11-08~12-05；第 6 页 maintenance-contracts 因窗口前被改 title，已剔除主判）",
             f"- 阈值：PASS ≥{PASS_MIN} · 部分 {PARTIAL_MIN}–{PASS_MIN-1} · FAIL ≤{FAIL_MAX}\n",
             "## 逐页数据\n",
             "| 页面 | 点击 | 展示 | CTR | 位次 |",
             "|---|---|---|---|---|"]
    total_clicks = total_imp = 0
    missing = []
    for p in PAGES:
        r = rows.get(p)
        if not r:
            missing.append(p)
            lines.append(f"| `{p}` | — | — | — | — |")
            continue
        total_clicks += r.get("clicks", 0)
        total_imp += r.get("impressions", 0)
        lines.append(f"| `{p}` | {r.get('clicks',0)} | {r.get('impressions',0)} | "
                     f"{r.get('ctr',0):.2f}% | {r.get('position',0):.1f} |")
    lines += ["", f"**合计点击：{total_clicks} · 合计展示：{total_imp}**"
              + (f" · 缺数据页 {len(missing)}" if missing else ""), "",
              "## 机械判定\n"]
    if total_clicks >= PASS_MIN:
        lines.append(f"- 合计 {total_clicks} ≥ {PASS_MIN} → **PASS（机械口径）**")
    elif total_clicks >= PARTIAL_MIN:
        lines.append(f"- 合计 {total_clicks} 在 {PARTIAL_MIN}–{PASS_MIN-1} → **部分**")
    else:
        lines.append(f"- 合计 {total_clicks} ≤ {FAIL_MAX} → **FAIL（机械口径）**")
    lines += ["", "## 判读前必须排除的混淆（预注册写死）",
              "- 位次跌 >3 的页 → 从主判剔除",
              "- 被并行团队改过 title 的页 → 剔除",
              "- 位次 ≤3 却 0 点击 → 疑被 AI 概览吸收（改标题无效）",
              "- FAIL 时先查上述三项，再写「未测出」，**不写「标题优化无效」**",
              "", "## 结论（**人来写**）",
              "- 判定：PASS / 部分 / FAIL（与机械口径一致或说明差异）",
              "- 若剔除页：列明哪些、原因",
              "- 一句话：这批改动是否值得推广"]
    text = "\n".join(lines) + "\n"
    if a.out:
        open(os.path.join(WS, a.out), "w", encoding="utf-8").write(text)
        print(f"  已写 {a.out}")
    else:
        print(text)
    print(f"  合计点击 {total_clicks}（基线 {BASELINE_CLICKS}）· 缺数据页 {len(missing)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
