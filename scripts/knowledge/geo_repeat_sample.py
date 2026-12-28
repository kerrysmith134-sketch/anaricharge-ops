#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_repeat_sample.py — 同一查询重复采样，算「被引次数 / 有效采样次数」

## 为什么
2026-12-06 发现单次采样不可归因：30/40/60 kW 三页结构几乎相同，却「不被引/被引/被引」
（40 kW 比 60 kW 更小众反而被引）→ 单次结果是噪声。

规则：**任何被引归因都要重复 ≥3 次**，报「被引次数/有效次数」，不报二元被引。

## 限流现实
一次成功查询后，紧接着的查询常被限流（main ~70 字、卡「进行中 55 秒」）。
所以本脚本：每次采样之间 `--cooldown` 秒（默认 600），被限流则再加长。

用法：
  python3 scripts/knowledge/geo_repeat_sample.py --page /cost/30-kw-dc-fast-charging-station \
      --query "30 kW DC fast charger cost" --times 3 --cooldown 600
退出码：0
"""
import argparse, datetime as dt, json, os, sys, time

WS = "/Users/kerrychu/anari-charge-website"
OUT = os.path.join(WS, "knowledge/experiments/geo-repeat-samples.jsonl")
sys.path.insert(0, os.path.join(WS, "scripts/metrics"))
sys.path.insert(0, os.path.join(WS, "scripts/browser"))


def one(query, idx, wait=120):
    import geo_ai_layer as g
    from wb import WB
    wb = WB(session=f"repeat{idx}")
    try:
        for attempt in range(1, 4):
            try:
                txt, links = g.ask(wb, query, wait=wait)
            except Exception as e:  # noqa: BLE001
                # 2026-12-06：navigate 超时（page load timeout）会把整批采集中断 →
                # 当成可重试错误，退避后重开会话标签再试。
                if attempt < 3:
                    try:
                        wb.nav("about:blank", new_tab=False)
                    except Exception:  # noqa: BLE001
                        pass
                    time.sleep(20)
                    continue
                return {"verdict": "browser_error", "chars": 0, "sources": 0, "ours": 0,
                        "attempt": attempt, "error": str(e)[:80]}
            ours = [l for l in (links or []) if any(
                o in (l or "").lower() for o in ("anaricharge", "anariev", "anari energy"))]
            if len(txt or "") > 300 and links:
                return {"verdict": "cited" if ours else "not_cited",
                        "chars": len(txt), "sources": len(links), "ours": len(ours),
                        # 2026-12-25：来源 ≤1 是“少检索模式”，不是页面被击败；标注后不计入分母
                        "low_retrieval": len(links) <= 1,
                        "attempt": attempt}
            if attempt < 3:
                time.sleep(30)      # 被限流 → 等更久再试同一条
        return {"verdict": "rate_limited", "chars": len(txt or ""), "sources": len(links or []), "ours": 0, "attempt": 3}
    finally:
        try:
            wb.close_session()
        except Exception:  # noqa: BLE001
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", required=True)
    ap.add_argument("--query", required=True)
    ap.add_argument("--times", type=int, default=3)
    ap.add_argument("--cooldown", type=int, default=600)
    ap.add_argument("--wait", type=int, default=120, help="单次生成等待上限（秒）")
    ap.add_argument("--deadline-min", type=int, default=40, help="本次调用总时长上限（分钟）")
    a = ap.parse_args()

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    started = time.time()
    got = []
    for i in range(1, a.times + 1):
        if (time.time() - started) / 60 > a.deadline_min:
            print(f"  ⏹ 已达到总时长上限 {a.deadline_min} 分钟，停止本次调用（已采 {len(got)} 次）")
            break
        r = one(a.query, i, wait=a.wait)
        r.update({"page": a.page, "query": a.query, "at": dt.datetime.now().isoformat(timespec="seconds")})
        with open(OUT, "a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"  [{i}/{a.times}] {r['verdict']:<12} chars={r['chars']} sources={r['sources']} ours={r['ours']}")
        got.append(r)
        if i < a.times:
            wait = a.cooldown if r["verdict"] != "rate_limited" else max(a.cooldown, 900)
            print(f"     冷却 {wait}s …")
            time.sleep(wait)

    valid = [r for r in got if r["verdict"] in ("cited", "not_cited")]
    cited = sum(1 for r in valid if r["verdict"] == "cited")
    print(f"\n  {a.page} ← {a.query}")
    print(f"  被引 {cited} / 有效采样 {len(valid)}（限流 {len(got)-len(valid)} 次）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
