#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_baseline_probe.py — 批量探测「某查询是否把我们的页列入来源」

## 为什么
v4 内链实验需要一个**基线未被引**的窄页做干预。手工一条条跑太慢且易漏。

## 做法
对每条 (page, query)：最多 3 次尝试（首次常抓到生成中页面），
记录 cited / not_cited / unknown，写 `knowledge/experiments/geo-baseline.json`。
**未知不当成 0**（渲染失败算 unknown）。

用法：python3 scripts/knowledge/geo_baseline_probe.py [--max-attempts 3]
"""
import argparse, datetime as dt, json, os, sys, time

WS = "/Users/kerrychu/anari-charge-website"
sys.path.insert(0, os.path.join(WS, "scripts/metrics"))
sys.path.insert(0, os.path.join(WS, "scripts/browser"))

CASES = [
    ("/cost/30-kw-dc-fast-charging-station", "30 kW DC fast charger cost"),
    ("/cost/40-kw-dc-fast-charging-station", "40 kW DC fast charger cost"),
    ("/cost/60-kw-dc-fast-charging-station", "60 kW DC fast charger cost"),
    ("/cost/200-kw-dc-fast-charging-station", "200 kW DC fast charger cost"),
    ("/cost/360-kw-dc-fast-charging-station", "360 kW DC fast charger cost"),
    ("/cost/480-kw-dc-fast-charging-station", "480 kW DC fast charger cost"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-attempts", type=int, default=3)
    ap.add_argument("--out", default="knowledge/experiments/geo-baseline.json")
    a = ap.parse_args()
    import geo_ai_layer as g
    from wb import WB

    out_path = os.path.join(WS, a.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    try:
        prev = json.load(open(out_path, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        prev = {"probed": {}}
    res = prev.get("probed") or {}

    wb = WB(session="geobase")
    try:
        for page, q in CASES:
            if res.get(page, {}).get("verdict") in ("cited", "not_cited"):
                print(f"  ⏭  {page} 已有结论：{res[page]['verdict']}")
                continue
            verdict, detail = "unknown", ""
            for attempt in range(1, a.max_attempts + 1):
                try:
                    txt, links = g.ask(wb, q)
                except Exception as e:  # noqa: BLE001
                    detail = f"ask error: {str(e)[:80]}"
                    time.sleep(5)
                    continue
                ours = [l for l in links if any(o in (l or "").lower()
                                               for o in ("anaricharge", "anariev", "anari energy"))]
                if len(txt or "") > 300 and links:
                    verdict = "cited" if ours else "not_cited"
                    detail = f"attempt={attempt} chars={len(txt)} sources={len(links)} ours={len(ours)}"
                    break
                detail = f"attempt={attempt} chars={len(txt or '')} sources={len(links or [])}（未完成/无效）"
                time.sleep(6)
            res[page] = {"query": q, "verdict": verdict, "detail": detail,
                         "at": dt.datetime.now().isoformat(timespec="seconds")}
            print(f"  {verdict:<9} {page} ← {q} | {detail}")
            json.dump({"generated_at": dt.datetime.now().isoformat(timespec="seconds"),
                       "probed": res}, open(out_path, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
    finally:
        try:
            wb.close_session()
        except Exception:  # noqa: BLE001
            pass
    cnt = {}
    for v in res.values():
        cnt[v["verdict"]] = cnt.get(v["verdict"], 0) + 1
    print(f"\n  汇总：{cnt} → {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
