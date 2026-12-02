#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_coverage.py — 来源核对覆盖率（避免重复核对、暴露未核对面）

## 为什么
2026-12-02 用七批把 A 级 37/39 张与原文核对完。若不记录「哪些已核对」，
下一个会话会从头再来一遍（工作量翻倍且无收益）。

## 输出
- 按 tier 统计：已核对 / 未核对 / 自有数据（无外部对象）
- 列出未核对清单（便于滚动安排）
- B 级卡单独列出（书本层，无原文可抓）

用法：python3 scripts/knowledge/verify_coverage.py [--json]
退出码：0 总是（这是信息性检查）
"""
import argparse, json, os, sys
from collections import Counter

WS = "/Users/kerrychu/anari-charge-website"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cards = json.load(open(os.path.join(WS, "knowledge/cards/2026-12.json"), encoding="utf-8"))["cards"]
    own = {c["id"] for c in cards if c["source"].get("role") == "own_data"
           or "anaricharge.com" in c["source"]["url"]}
    rows = []
    for c in cards:
        tier = c["source"]["tier"]
        verified = bool(c.get("reviewed_at"))
        kind = "own_data" if c["id"] in own else ("external" if tier in ("A", "B", "C") else "?")
        rows.append({"id": c["id"], "tier": tier, "verified": verified, "kind": kind})
    res = {}
    for tier in ("A", "B", "C"):
        sub = [r for r in rows if r["tier"] == tier]
        ext = [r for r in sub if r["kind"] == "external"]
        res[tier] = {"total": len(sub), "external": len(ext),
                     "verified_external": sum(1 for r in ext if r["verified"]),
                     "unverified": [r["id"] for r in ext if not r["verified"]]}
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    print("  来源核对覆盖率")
    for tier, v in res.items():
        pct = (v["verified_external"] / v["external"] * 100) if v["external"] else 0
        print(f"   {tier} 级：{v['total']} 张（可核对 {v['external']}）· "
              f"已核对 {v['verified_external']} = {pct:.0f}%")
        if v["unverified"]:
            print(f"      未核对 {len(v['unverified'])}：{v['unverified'][:8]}")
    total_ext = sum(res[t]["external"] for t in res)
    total_ver = sum(res[t]["verified_external"] for t in res)
    print(f"\n  合计可核对 {total_ext} 张 · 已核对 {total_ver} = {total_ver/total_ext*100:.0f}%")
    # 来源质量分布（2026-12-02 全量核对后加）
    from collections import Counter as _C
    q = _C()
    for c in cards:
        s = str(c.get("source_quality") or "ok")
        if s.startswith("ok"): q["一致"] += 1
        elif s.startswith("partial"): q["弱支持"] += 1
        elif s.startswith("weak:page-mismatch"): q["不支持"] += 1
        elif s.startswith("weak:blocked"): q["反爬未核"] += 1
        elif s.startswith("weak:dead-link"): q["死链"] += 1
        else: q["书本层/其他"] += 1
    print("  来源质量：" + " · ".join(f"{k} {v}" for k, v in q.items()))
    if res["B"]["external"] and res["B"]["verified_external"] == 0:
        print("  B 级多为书本层（书摘），无原文可抓 —— 建议抽样核对书中原文而非 URL。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
