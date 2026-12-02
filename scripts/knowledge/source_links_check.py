#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""source_links_check.py — 卡片来源链接可达性检查（防链接腐烂）

## 为什么
卡片的"可信"依赖来源可回查。若 URL 挂了，卡片就退化成"我说的"。
2026-12-02 实测 40 张 A 级卡全部可达（1 个 PubMed 返 203，属正常反爬响应）。

## 判定
- 200/301/302/307/308 → 可达
- 403/429 → 可能反爬，标"需人工看"
- 404/410 → **死链**（必须修或换源）
- 其他（5xx/超时）→ 标记待复查

## 用法
  python3 scripts/knowledge/source_links_check.py            # 默认 A 级
  python3 scripts/knowledge/source_links_check.py --all      # 全部卡片
  python3 scripts/knowledge/source_links_check.py --json
"""
import argparse, json, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
CARDS = WS + "/knowledge/cards/2026-12.json"
OK = {"200", "301", "302", "307", "308"}
BLOCKED = {"403", "429", "203", "406"}


def check(url):
    r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "15", "-L", "-w", "%{http_code}", url],
                       capture_output=True, text=True)
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cards = json.load(open(CARDS, encoding="utf-8"))["cards"]
    sel = cards if a.all else [c for c in cards if c["source"]["tier"] == "A"]
    dead, blocked, other = [], [], []
    for c in sel:
        u = c["source"]["url"]
        code = check(u)
        if code in OK or code in BLOCKED:
            if code in BLOCKED:
                blocked.append((c["id"], code, u))
            continue
        (dead if code in ("404", "410") else other).append((c["id"], code, u))
    result = {"checked": len(sel), "dead": dead, "blocked_or_bot": blocked, "other": other}
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0 if not dead else 1
    print(f"  检查 {len(sel)} 张卡来源链接")
    print(f"   ✅ 可达：{len(sel)-len(dead)-len(blocked)-len(other)}")
    if blocked:
        print(f"   ⚠️ 反爬/非权威响应（{len(blocked)}）：需人工确认页面仍在")
        for i, code, u in blocked[:6]:
            print(f"      {i:<32} {code}  {u[:62]}")
    if other:
        print(f"   ⚠️ 其他异常（{len(other)}）：5xx/超时，稍后复查")
        for i, code, u in other[:6]:
            print(f"      {i:<32} {code or '超时'}  {u[:62]}")
    if dead:
        print(f"   ❌ 死链（{len(dead)}）：必须换源或删卡")
        for i, code, u in dead[:10]:
            print(f"      {i:<32} {code}  {u[:62]}")
        return 1
    print("   ✅ 无死链")
    return 0


if __name__ == "__main__":
    sys.exit(main())
