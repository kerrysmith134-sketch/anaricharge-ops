#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""index_scope_check.py — 最新索引审计是不是 full（防 partial 被当全量报）

## 为什么
`north_star` / `flywheel` / `daily_dashboard` 都按 **mtime 取最新的 index-coverage*.json**。
但这类文件有 `scope=full` 与 `scope=partial` 两种（partial 只查了一批，inspected 少）。
若某天 partial 更新、且 mtime 最新，看板会把**部分审计**当成全站覆盖率报出去。

## 检查
- 取 `08-execution/tech/index-coverage*.json` 里 mtime 最新的
- 若 `scope != full` → ❌ 报告：读者会误报；要么产出 full，要么在报告里注明
- 若文件名含 "full" 但 scope != full → 同样 ❌（自相矛盾）

用法：python3 scripts/knowledge/index_scope_check.py [--strict]
退出码：0 / 1（--strict 且最新不是 full）
"""
import glob, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"


def main():
    strict = "--strict" in sys.argv
    fs = glob.glob(os.path.join(WS, "08-execution/tech/index-coverage*.json"))
    if not fs:
        print("  ⚠️ 无 index-coverage 文件（不算失败）")
        return 0
    latest = max(fs, key=os.path.getmtime)
    d = json.load(open(latest, encoding="utf-8"))
    scope = d.get("scope")
    inspected = d.get("inspected")
    total = d.get("sitemap_urls")
    name = os.path.basename(latest)
    print(f"  最新审计：{name} · scope={scope} · inspected={inspected}/{total}")
    bad = []
    if scope != "full":
        bad.append(f"最新文件 scope={scope}（应为 full）—— 看板会按它算全站覆盖率")
    if "full" in name and scope != "full":
        bad.append("文件名含 full 但 scope 不是 full（自相矛盾）")
    if bad:
        for b in bad:
            print(f"  ❌ {b}")
        print("     处理：跑一次全量审计（scope=full），或在该期报告的覆盖率旁注明「部分审计」")
        return 1 if strict else 0
    print("  ✅ 最新审计是 full，看板按它算覆盖率不会失真")
    return 0


if __name__ == "__main__":
    sys.exit(main())
