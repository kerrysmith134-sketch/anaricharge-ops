#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sources_consistency.py — 两个来源文件是否一致（防再次「改错文件」）

## 背景（2026-12-03 事故）
- `knowledge/sources_110.json` = **来源登记册**（114 条，含 url_status/added_at）
- `knowledge/sources.json`      = **摄取清单**（35 domains + 3 papers，`ingest.py` 读它）
两个名字太像，我连续两轮改错文件，替换对摄取零影响。

## 检查
1. 只在登记册、不在摄取清单的 URL（说明「登记了但没被摄取」）
2. 只在摄取清单、不在登记册的 URL（说明「摄取了但没登记」）
3. `ingest.py` 读的到底是哪个文件（硬编码自检）

用法：python3 scripts/knowledge/sources_consistency.py [--json]
退出码：0（信息性）
"""
import argparse, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"


def urls_registry():
    d = json.load(open(os.path.join(WS, "knowledge/sources_110.json"), encoding="utf-8"))
    return {s["url"].rstrip("/") for s in d.get("sources", []) if s.get("url")}


def urls_ingest():
    d = json.load(open(os.path.join(WS, "knowledge/sources.json"), encoding="utf-8"))
    out = set()
    for dom, dv in (d.get("domains") or {}).items():
        for tier in ("A", "B"):
            for s in dv.get(tier, []):
                if s.get("url"):
                    out.add(s["url"].rstrip("/"))
    for p in d.get("papers") or []:
        if p.get("url"):
            out.add(p["url"].rstrip("/"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    reg, ing = urls_registry(), urls_ingest()
    only_reg = sorted(reg - ing)
    only_ing = sorted(ing - reg)
    # 自检：ingest.py 实际读哪个文件
    src = open(os.path.join(WS, "scripts/knowledge/ingest.py"), encoding="utf-8").read()
    m = re.search(r'SRC\s*=\s*os\.path\.join\(KB,\s*"([^"]+)"\)', src)
    read_file = m.group(1) if m else "?"
    res = {"ingest_reads": read_file, "registry": len(reg), "ingest_list": len(ing),
           "only_in_registry": only_reg, "only_in_ingest": only_ing}
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    print(f"  ingest.py 读取：knowledge/{read_file}")
    print(f"  登记册 {len(reg)} 条 · 摄取清单 {len(ing)} 条")
    if read_file != "sources.json":
        print(f"  ⚠️ 摄取源文件变了（现在读 {read_file}）——改数据前先确认")
    if only_reg:
        print(f"   ℹ️ 只在登记册 {len(only_reg)} 条 —— 属**正常**（摄取清单是精选子集）")
    if only_ing:
        print(f"  ⚠️ 只在摄取清单 {len(only_ing)} 条（**会被抓但没登记**，应补进登记册）：")
        for u in only_ing[:6]:
            print(f"   · {u[:88]}")
    if not only_reg and not only_ing:
        print("  ✅ 两个文件 URL 完全一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
