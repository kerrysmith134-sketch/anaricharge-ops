#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_baseline_probe.py — 批量探测「某查询是否把我们的页列入来源」

## 为什么
v4 内链实验需要一个**基线未被引**的窄页做干预。手工一条条跑太慢且易漏。

## 关键经验（2026-12-06 实测）
**每条查询必须用新浏览器会话**：同一会话连续跑，第 2 条起必抓空（chars=0）；
单条独立跑却能拿到 2,000+ 字。所以每个 case 建一个 WB(session=...) 并 close。

## 判定
- `cited`      ：来源里有 anaricharge/anariev
- `not_cited`  ：正文 >300 字且有来源，但来源里没有我们
- `unknown`    ：3 次尝试都拿不到有效正文（**不当 0**）

用法：python3 scripts/knowledge/geo_baseline_probe.py [--max-attempts 3] [--only /cost/30-kw...]
"""
import argparse, datetime as dt, json, os, sys, time

WS = "/Users/kerrychu/anari-charge-website"
sys.path.insert(0, os.path.join(WS, "scripts/metrics"))
sys.path.insert(0, os.path.join(WS, "scripts/browser"))

CASES = [
    ("/cost/30-kw-dc-fast-charging-station", "30 kW DC fast charger cost"),
    ("/cost/40-kw-dc-fast-charging-station", "40 kW DC fast charger cost"),
    ("/cost/60-kw-dc-fast-charging-station", "60 kW DC fast charger cost"),
    ("/cost/240-kw-dc-fast-charging-station", "240 kW DC fast charger cost"),
    ("/cost/200-kw-dc-fast-charging-station", "200 kW DC fast charger cost"),
    ("/cost/360-kw-dc-fast-charging-station", "360 kW DC fast charger cost"),
    ("/cost/480-kw-dc-fast-charging-station", "480 kW DC fast charger cost"),
]


def probe_one(page, q, max_attempts, idx):
    import geo_ai_layer as g
    from wb import WB
    verdict, detail = "unknown", ""
    wb = WB(session=f"geobase{idx}")
    try:
        for attempt in range(1, max_attempts + 1):
            try:
                txt, links = g.ask(wb, q)
            except Exception as e:  # noqa: BLE001
                detail = f"ask error: {str(e)[:70]}"
                time.sleep(6)
                continue
            ours = [l for l in (links or []) if any(
                o in (l or "").lower() for o in ("anaricharge", "anariev", "anari energy"))]
            if len(txt or "") > 300 and links:
                verdict = "cited" if ours else "not_cited"
                detail = f"attempt={attempt} chars={len(txt)} sources={len(links)} ours={len(ours)}"
                break
            detail = f"attempt={attempt} chars={len(txt or '')} sources={len(links or [])}（无效/生成中）"
            time.sleep(8)
    finally:
        try:
            wb.close_session()
        except Exception:  # noqa: BLE001
            pass
    # 2026-12-06：区分「被限流」与「抓取失败」。实测限流时 main 只有 ~69 字且卡在
    # 「进行中 55秒」（计时不再增长），生成永远不完成 —— 这不是渲染问题，是引擎拒绝服务。
    if verdict == "unknown" and "<200" not in detail and "chars=0" not in detail:
        pass
    if verdict == "unknown":
        try:
            _c = int(detail.split("chars=")[1].split(" ")[0])
        except Exception:  # noqa: BLE001
            _c = 0
        if _c < 200:
            verdict = "rate_limited"
            detail = detail + " → 疑似限流（生成卡住，非抓取失败）"
    return verdict, detail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-attempts", type=int, default=3)
    ap.add_argument("--only", default="", help="只探某个 page 前缀")
    ap.add_argument("--delay", type=int, default=30,
                    help="每条查询之间的等待秒数（Perplexity 连续查询易被限流，实测 8s 不够）")
    ap.add_argument("--out", default="knowledge/experiments/geo-baseline.json")
    a = ap.parse_args()

    out_path = os.path.join(WS, a.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    try:
        res = (json.load(open(out_path, encoding="utf-8")).get("probed") or {})
    except Exception:  # noqa: BLE001
        res = {}

    for idx, (page, q) in enumerate(CASES):
        if a.only and a.only not in page:
            continue
        if res.get(page, {}).get("verdict") in ("cited", "not_cited"):
            print(f"  ⏭  {page} 已有结论：{res[page]['verdict']}")
            continue
        time.sleep(a.delay)
        verdict, detail = probe_one(page, q, a.max_attempts, idx)
        res[page] = {"query": q, "verdict": verdict, "detail": detail,
                     "at": dt.datetime.now().isoformat(timespec="seconds")}
        print(f"  {verdict:<9} {page.replace('/cost/', ''):<42} | {detail}")
        json.dump({"generated_at": dt.datetime.now().isoformat(timespec="seconds"), "probed": res},
                  open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    cnt = {}
    for v in res.values():
        cnt[v["verdict"]] = cnt.get(v["verdict"], 0) + 1
    print(f"\n  汇总：{cnt} → {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
