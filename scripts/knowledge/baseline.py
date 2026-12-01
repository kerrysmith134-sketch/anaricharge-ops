#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""baseline.py — skill 变更前的 KPI 基线快照（验证闭环的前置条件）

## 为什么必须有
没有基线的"改善"都是感觉。2026-12-01 我改了 20 个技能（团队 9 + 遗留 11），
如果 14 天后不对比基线，就无法判断这批学习到底有没有用 —— 那这套机制就退化成"读了很多书"。

## 它抓什么
- GSC 28 天（页面维度总量）：clicks / impressions / ctr / avg_position
- D1 询盘总数、账本 SAL / SAQO / pipeline
- 站点规模（sitemap URL 数）、索引覆盖（若有）
- 当前 git HEAD（用于绑定"改了什么版本的站"）

## 用法
  python3 scripts/knowledge/baseline.py            # 写 knowledge/baselines/<date>.json
  python3 scripts/knowledge/baseline.py --compare knowledge/baselines/2026-12-01.json
退出码：0 正常
"""
import argparse, datetime as dt, json, os, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site")
BD = os.path.join(WS, "knowledge/baselines")


def run(args, cwd=WS, timeout=300):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return f"<err {e}>"


def gsc_28d():
    # bash -lc 会把 .bash_profile 的报错混进 stdout，只取形如日期的第一行
    import re as _re
    pt = run(["bash", "-lc", "TZ=America/Los_Angeles date +%Y-%m-%d"])
    m = _re.search(r"\d{4}-\d{2}-\d{2}", pt)
    today = dt.date.fromisoformat(m.group(0)) if m else dt.date.today()
    end = today - dt.timedelta(days=2)          # T+2
    start = end - dt.timedelta(days=27)
    out = os.path.join(WS, "08-execution/daily", f"gsc-baseline-{end}.json")
    if not os.path.exists(out):
        run(["python3", "scripts/gsc_pull.py", "--start", str(start), "--end", str(end), "--out", out])
    try:
        t = json.load(open(out, encoding="utf-8")).get("page_totals") or {}
    except Exception:
        t = {}
    return {"window": f"{start}~{end}", "clicks": t.get("clicks"), "impressions": t.get("impressions"),
            "ctr": t.get("ctr"), "position": t.get("avg_position_weighted")}


def d1_counts():
    out = run(["python3", "scripts/metrics/d1_query.py", "counts"], timeout=180)
    total = sum(int(x) for x in __import__("re").findall(r'"n":\s*(\d+)', out)) or None
    return {"raw": out.strip().splitlines()[-2:] if out else [], "total": total}


def ledger():
    out = run(["python3", "scripts/metrics/lead_lifecycle.py", "report"], timeout=180)
    vals = {}
    for line in out.splitlines():
        for k in ("SAQO", "SAL", "MQL", "Pipeline"):
            if line.strip().startswith(k) or f" {k}" in line:
                nums = __import__("re").findall(r"\d+(?:\.\d+)?", line)
                if nums:
                    vals.setdefault(k, nums[0])
    return vals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare")
    a = ap.parse_args()

    if a.compare:
        base = json.load(open(a.compare if os.path.isabs(a.compare) else os.path.join(WS, a.compare), encoding="utf-8"))
        cur = snapshot()
        print(f"  基线 {base['date']} → 当前 {cur['date']}")
        for k in ("clicks", "impressions", "ctr", "position"):
            b, c = (base.get("gsc") or {}).get(k), (cur.get("gsc") or {}).get(k)
            if isinstance(b, (int, float)) and isinstance(c, (int, float)) and b:
                d = (c - b) / b * 100
                print(f"   {k:<12} {b} → {c}  ({d:+.1f}%)")
            else:
                print(f"   {k:<12} {b} → {c}")
        for k in ("saqo", "sal", "inquiries"):
            print(f"   {k:<12} {base.get(k)} → {cur.get(k)}")
        return 0

    s = snapshot()
    os.makedirs(BD, exist_ok=True)
    p = os.path.join(BD, f"{s['date']}.json")
    json.dump(s, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ✅ 基线已存 {os.path.relpath(p, WS)}")
    print(f"   GSC {s['gsc']['window']}: 点击 {s['gsc']['clicks']} · 展示 {s['gsc']['impressions']} · "
          f"CTR {s['gsc']['ctr']}% · 位次 {s['gsc']['position']}")
    print(f"   询盘 {s['inquiries']} · SAL {s['sal']} · SAQO {s['saqo']} · HEAD {s['head'][:8]}")
    return 0


def snapshot():
    head = run(["git", "rev-parse", "HEAD"], cwd=SITE).strip()
    led = ledger()
    d1 = d1_counts()
    return {"date": dt.date.today().isoformat(), "head": head,
            "gsc": gsc_28d(),
            "inquiries": d1.get("total"), "d1_raw": d1.get("raw"),
            "sal": led.get("SAL"), "saqo": led.get("SAQO"), "mql": led.get("MQL"),
            "pipeline": led.get("Pipeline")}


if __name__ == "__main__":
    sys.exit(main())
