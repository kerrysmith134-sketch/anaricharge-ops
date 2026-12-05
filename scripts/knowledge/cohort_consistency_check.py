#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_consistency_check.py — 队列关键数字在文档里是否一致

## 为什么（2026-12-04 教训）
阈值曾同时存在于 `primary_group.criteria`（≥4）与 `success_criteria`（≥6），
判定脚本读前者 → 会用 4 判。同类风险还有页数（14/11/8/7）。

## 检查
以 `knowledge/cohorts/2026-12.json` 为真源，扫描关键文档里出现的：
- 「14 页」「8 页」等**已知过期页数**（排除/原 等变更说明行豁免）
- 「≥4 点击」（过期阈值，真源是 ≥6）

用法：python3 scripts/knowledge/cohort_consistency_check.py [--strict]
退出码：0 / 1（--strict 且有问题）
"""
import json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
# 2026-12-04：从 5 个固定文档扩到 knowledge 全目录（*.md），
# 因为页数/阈值漂移散落在执行清单、行动队列、各类报告里。
# 2026-12-04：只查「会被照着执行」的 operative 文档。
# reports/ 下的历史报告**豁免**——它们记录的是当时的状态，改写等于篡改历史；
# 需要更正时在报告里加「注记」，而不是改数字（例：cohort-question-alignment）。
DOCS = [os.path.join(WS, p) for p in (
    "knowledge/preregistration-2026-12-15.md",
    "knowledge/reports/2026-12-execution-runbook.md",
    "knowledge/reports/2026-12-13-execution-checklist.md",
    "knowledge/STATUS.md",
    "knowledge/PLAYBOOK.md",
    "knowledge/HANDOVER-2026-12-02.md",
    "knowledge/post-freeze-action-queue.md",
)]
ALLOW = ("排除", "原", "已改", "旧", "→", "从 1", "14 →", "14→", "降到", "当时", "现在", "可判")


def main():
    strict = "--strict" in sys.argv
    c = json.load(open(os.path.join(WS, "knowledge/cohorts/2026-12.json"), encoding="utf-8"))
    thr = c["success_criteria"]["cohort_clicks_min"]
    prim = len(c["primary_group"]["pages"])
    pages = len([p for p in c["pages"] if p.get("patch") and not p.get("excluded")])
    print(f"  真源：可执行 {pages} 页 · 主判 {prim} 页 · 阈值 ≥{thr} 点击")
    bad = []
    stale_pages = [str(x) for x in (14, 8, 6) if x not in (pages, prim)]
    for rel in DOCS:
        p = os.path.join(WS, rel)
        if not os.path.exists(p):
            continue
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            if any(m in line for m in ALLOW):
                continue
            for sp in stale_pages:
                if re.search(rf"\b{sp}\s*页", line) and any(k in line for k in ("主判", "可执行", "队列", "判据", "阈值")):
                    bad.append((rel, n, f"页数 {sp}（真源 {pages}/{prim}）", line.strip()[:80]))
                    break
            if re.search(rf"≥\s*4\s*点击", line) and thr != 4 and "12-04" not in line:
                bad.append((rel, n, "阈值 ≥4（真源 ≥%d）" % thr, line.strip()[:80]))
    if bad:
        print(f"  ❌ {len(bad)} 处与真源不一致：")
        for rel, n, why, line in bad[:12]:
            print(f"   {rel}:{n}  {why}  | {line}")
        return 1 if strict else 0
    print("  ✅ 文档里的页数/阈值与队列 JSON 一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
