#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rules_coverage_check.py — 文档里写的规则，是否真的在代码里（防"规则幽灵"）

## 为什么（2026-12-04）
一天内发现 6 条「预注册写了、代码没实现」的规则：
方向读数窗口 / 轮换 domains / 连续 consent / 执行证据 / 窗口污染 / 主判页数<5。
它们的共同点：文档读起来像已生效，实际一个都没拦。

## 机制
`knowledge/rules.json` 登记每条规则 → 实现位置（文件 + 标记字符串）：
- status=implemented：文件存在且标记出现 → 视为已实现
- status=manual：人工步骤，不要求代码（打印提示）
- status=missing：已知未实现 → 报告里点名（不算失败，但不许忘记）

用法：python3 scripts/knowledge/rules_coverage_check.py [--strict]
退出码：0 / 1（--strict 且 implemented 的规则找不到标记）
"""
import json, os, sys

WS = "/Users/kerrychu/anari-charge-website"


def main():
    strict = "--strict" in sys.argv
    reg = json.load(open(os.path.join(WS, "knowledge/rules.json"), encoding="utf-8"))
    broken, manual, missing = [], [], []
    for r in reg["rules"]:
        st = r.get("status")
        if st == "manual":
            manual.append(r); continue
        if st == "missing":
            missing.append(r); continue
        path = os.path.join(WS, r.get("impl_file") or "")
        if not os.path.exists(path):
            broken.append((r["id"], f"实现文件不存在：{r.get('impl_file')}")); continue
        txt = open(path, encoding="utf-8", errors="ignore").read()
        if (r.get("impl_marker") or "") not in txt:
            broken.append((r["id"], f"标记未找到：{r.get('impl_marker')}"))
    print(f"  规则登记 {len(reg['rules'])} 条：implemented "
          f"{sum(1 for r in reg['rules'] if r.get('status')=='implemented')} · "
          f"manual {len(manual)} · missing {len(missing)}")
    for r in manual:
        print(f"   🖐 人工：{r['id']}（{r.get('since','')}）— {r['rule']}")
    for r in missing:
        print(f"   ⚠️ 未实现：{r['id']} — {r['rule']}（要在文档里标「未实现」或尽快写）")
    if broken:
        print(f"  ❌ {len(broken)} 条声称已实现但找不到标记：")
        for rid, why in broken:
            print(f"     · {rid}: {why}")
        return 1 if strict else 0
    print("  ✅ 所有标为 implemented 的规则都能在代码里找到落地标记")
    return 0


if __name__ == "__main__":
    sys.exit(main())
