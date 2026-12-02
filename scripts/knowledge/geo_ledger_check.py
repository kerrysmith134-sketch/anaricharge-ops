#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_ledger_check.py — GEO 采样台账完整性检查（防「采了但没法归因」）

## 为什么
2026-12-02 查台账发现 7 次采样里 **6 次没有 per_query**——
只知道"这次没被引"，不知道是哪 9 个查询里哪个被引/没被引。
有效样本只能算"次数"（7），无法算"查询级命中率"（63）。

## 检查项
1. 每条记录必须有 `checked_at`（时间）
2. 最近一次必须有 `per_query`（逐查询结果，≥1）
3. `cited` 必须与 per_query 里被引条数一致（不一致说明记账方式不同）
4. engine 必须是已知值（perplexity；新增引擎要显式登记）

用法：python3 scripts/knowledge/geo_ledger_check.py
退出码：0 完整 / 1 有问题（仅信息性，不阻塞采样）
"""
import json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
HIST = os.path.join(WS, "08-execution/geo/geo-citations-ai-history.jsonl")
KNOWN_ENGINES = {"perplexity"}


def main():
    if not os.path.exists(HIST):
        print("  ⚠️ 台账不存在（尚未采样）")
        return 0
    rows = [json.loads(l) for l in open(HIST, encoding="utf-8") if l.strip()]
    bad = []
    for i, r in enumerate(rows, 1):
        tag = f"#{i} {r.get('checked_at') or '无时间'}"
        if not r.get("checked_at"):
            bad.append(f"{tag}: 缺 checked_at")
        eng = r.get("engine")
        if eng not in KNOWN_ENGINES:
            bad.append(f"{tag}: 未登记引擎 {eng}")
        pq = r.get("per_query")
        cited_pq = None
        if isinstance(pq, list) and pq:
            cited_pq = sum(1 for q in pq if isinstance(q, dict) and q.get("cited"))
            c = r.get("cited")
            if isinstance(c, int) and cited_pq != c:
                bad.append(f"{tag}: cited={c} 但 per_query 被引 {cited_pq}")
    last = rows[-1] if rows else {}
    if not (isinstance(last.get("per_query"), list) and last["per_query"]):
        bad.append("最近一次缺 per_query（只记了总数，无法逐查询归因）")
    print(f"  台账 {len(rows)} 次采样 · 引擎 {sorted({r.get('engine') for r in rows if r.get('engine')})}")
    has_pq = sum(1 for r in rows if isinstance(r.get("per_query"), list) and r["per_query"])
    print(f"  有 per_query 的样本：{has_pq}/{len(rows)}（缺的那些只能算次数，不能算查询级命中）")
    if bad:
        print(f"  ⚠️ {len(bad)} 项：")
        for b in bad[:8]:
            print(f"   · {b}")
        return 1
    print("  ✅ 台账完整")
    return 0


if __name__ == "__main__":
    sys.exit(main())
