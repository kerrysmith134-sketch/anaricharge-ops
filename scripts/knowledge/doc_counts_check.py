#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""doc_counts_check.py — 交接单/状态文档里的计数是否与仓库一致

## 为什么（方法论第 8 条：规则落在最接近行动的地方）
2026-12-02 我两次把 HANDOVER 的卡数/绑定数写错（93 vs 98、A 39 vs A 40）。
HANDOVER 是「下一个会话的唯一入口」——数字错了，后面全错。

## 检查
从 knowledge/cards/2026-12.json 与 knowledge/applied.json 取真值，
扫描 HANDOVER / STATUS 里的 `卡片 **N**`、`绑定 **M**`、`A 级 **X**` 字样并比对。

用法：python3 scripts/knowledge/doc_counts_check.py
退出码：0 一致 / 1 有不一致
"""
import json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
DOCS = ["knowledge/HANDOVER-2026-12-02.md", "knowledge/STATUS.md"]


def main():
    cards = json.load(open(os.path.join(WS, "knowledge/cards/2026-12.json"), encoding="utf-8"))["cards"]
    applied = json.load(open(os.path.join(WS, "knowledge/applied.json"), encoding="utf-8"))
    truth = {
        "cards": len(cards),
        "a": sum(1 for c in cards if c["source"]["tier"] == "A"),
        # 绑定数按「本文档对应月份的卡」统计：HANDOVER-2026-12-02 是 12 月快照，
        # 2027-01 起新增的卡/绑定不应让它变成「计数不符」。
        "bindings": sum(1 for v in applied.values() for x in v if x in {c["id"] for c in cards}),
    }
    print(f"  真值：卡片 {truth['cards']} · A 级 {truth['a']} · 绑定 {truth['bindings']}")
    bad = []
    for rel in DOCS:
        p = os.path.join(WS, rel)
        if not os.path.exists(p):
            continue
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            for pat, key, label in (
                (r"卡\s*\|\s*\*\*(\d+)\*\*", "cards", "卡片"),
                (r"卡片 \*\*(\d+)\*\*", "cards", "卡片"),
                (r"A 级 \*\*(\d+)\*\*", "a", "A 级"),
                (r"绑定 \*\*(\d+)\*\*", "bindings", "绑定"),
            ):
                for m in re.finditer(pat, line):
                    val = int(m.group(1))
                    if val != truth[key]:
                        bad.append((rel, n, label, val, truth[key]))
    if bad:
        print(f"  ❌ {len(bad)} 处计数不一致：")
        for rel, n, label, val, t in bad:
            print(f"   {rel}:{n}  {label} 写 {val}，实际 {t}")
        print("  → 改文档（不要改真值）")
        return 1
    print("  ✅ 文档计数与仓库一致")

    # 2026-12-04 扩展：来源质量分布 + selftest 用例数（STATUS 里曾写 81/7/5/4 与 13/13，全是旧值）
    from collections import Counter as _C
    _q = _C(str(x.get("source_quality") or "ok").split(":")[0] for x in cards)
    _st = open(os.path.join(WS, "knowledge/STATUS.md"), encoding="utf-8").read()
    _probs = []
    import re as _re
    m = _re.search(r"\| ✅ 来源与主张一致 \| \*\*(\d+)\*\*", _st)
    if m and int(m.group(1)) != _q["ok"]:
        _probs.append(f"STATUS 写 ok {m.group(1)}，实际 {_q['ok']}")
    m = _re.search(r"\| ⚠️ partial（部分可核对）\| \*\*(\d+)\*\*", _st)
    if m and int(m.group(1)) != _q["partial"]:
        _probs.append(f"STATUS 写 partial {m.group(1)}，实际 {_q['partial']}")
    for _p in _probs:
        print("  ❌ " + _p)
    if not _probs:
        print("  ✅ 来源质量分布与 STATUS 一致")


    # 2026-12-06：核对文档里的「周检 N 项」与实际项数（此前 STATUS 长期写 23/30/31，实际 32）
    wc = os.path.join(WS, "08-execution/tech/weekly-count.txt")
    if os.path.exists(wc):
        actual = open(wc).read().strip()
        bad_w = []
        for rel in ("knowledge/STATUS.md", "knowledge/MECHANISM-LIMITS.md", "knowledge/PLAYBOOK.md"):
            p = os.path.join(WS, rel)
            if not os.path.exists(p):
                continue
            for n, line in enumerate(open(p, encoding="utf-8"), 1):
                m = re.search(r"周检\s*\*{0,2}(\d+)\s*项", line)
                if m and m.group(1) != actual:
                    bad_w.append(f"{rel}:{n} 写 {m.group(1)} 项（实际 {actual}）")
        if bad_w:
            print("  ❌ 周检项数与实际不一致：")
            for b in bad_w:
                print(f"     {b}")
            return 1
        print(f"  ✅ 周检项数与实际一致（{actual}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
