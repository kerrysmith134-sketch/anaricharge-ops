#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""member_health.py — 档位/成员健康度（管理的度量层）

## 为什么（2026-12-07 团队盘点）
管理不能只看"有没有产物"。此前的痛点：
- `run_log` 里 qa=unknown 占比高却没人看（等于"跑了但没验证"）
- 某档位连续空跑/失败，没有机制把它停掉
- 不知道哪些档位在 3 天里一次都没动过（沉默档位）

本脚本把三类信号合成一张表：**产出频率 · 验证质量 · 浏览器残留**，
并给出「建议动作」：保持 / 观察 / 暂停 / 退役。

## 用法
  python3 scripts/team/member_health.py            # 近 14 天
  python3 scripts/team/member_health.py --days 7
退出码：0 = 无严重问题；1 = 有「建议暂停」的档位
"""
import argparse, datetime as dt, json, os
from collections import Counter, defaultdict

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNLOG = os.path.join(WS, "08-execution/run-log.jsonl")
PATROL = os.path.join(WS, "08-execution/tech/browser-patrol.jsonl")


def load(p):
    if not os.path.exists(p):
        return []
    out = []
    for l in open(p, encoding="utf-8"):
        l = l.strip()
        if l:
            try:
                out.append(json.loads(l))
            except Exception:  # noqa: BLE001
                pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14)
    a = ap.parse_args()
    cut = (dt.date.today() - dt.timedelta(days=a.days)).isoformat()
    rows = [r for r in load(RUNLOG) if ((r.get("at") or r.get("date") or "")[:10] >= cut)]

    agg = defaultdict(lambda: {"n": 0, "qa": Counter(), "last": "", "out": set()})
    for r in rows:
        ag = r.get("agent") or "?"
        x = agg[ag]
        x["n"] += 1
        x["qa"][(r.get("qa") or "?")] += 1
        at = (r.get("at") or r.get("date") or "")[:10]
        if at > x["last"]:
            x["last"] = at
        _o = r.get("outputs")
        _o = str(_o[0]) if isinstance(_o, list) and _o else str(r.get("output") or "")
        if _o:
            x["out"].add(os.path.basename(_o))

    # 浏览器残留（按会话近似到 agent 名，无法精确映射的标 unowned）
    leash = Counter()
    for p in load(PATROL):
        if p.get("at", "")[:10] >= cut:
            for s in p.get("sessions") or []:
                leash[s["session"]] += s.get("count", 0)

    print(f"  近 {a.days} 天 · 有记录档位 {len(agg)} 个 · run log 条目 {len(rows)}")
    print(f"  {'档位':<20}{'次数':>4} {'pass':>5}{'unk':>5}{'fail':>5}  最后活动    判定 / 建议")
    pause = []
    for ag, x in sorted(agg.items(), key=lambda kv: -kv[1]["n"]):
        qa = x["qa"]
        total = max(1, x["n"])
        unk = qa.get("unknown", 0) / total
        fail = qa.get("fail", 0) / total
        verdict = "保持"
        # 2026-12-07：「qa=fail」不等于档位坏了——可能是它**正确报告了红线**
        # （如 A13 退信 20%、R6 守夜的 D1 中断）。看备注关键词区分。
        fail_notes = " ".join(str(r.get("note") or "") for r in rows
                              if (r.get("agent") or "") == ag and r.get("qa") == "fail")
        if any(k in fail_notes for k in ("红线", "超线", "退信", "告警", "SLA", "中断")):
            verdict = "有告警（档位正常，问题已上报）"
        elif fail >= 0.3 and x["n"] >= 3:
            verdict = "⚠️ 建议暂停（失败率≥30%，样本≥3）"
            pause.append(ag)
        elif fail >= 0.3:
            verdict = "观察（有失败但样本<3，不下结论）"
        elif unk >= 0.7 and x["n"] >= 5:
            verdict = "观察（qa=unknown 占比高，等于没验证）"
        elif x["n"] == 0:
            verdict = "沉默"
        print(f"  {ag:<20}{x['n']:>4} {qa.get('pass',0):>5}{qa.get('unknown',0):>5}"
              f"{qa.get('fail',0):>5}  {x['last'] or '-':<11} {verdict}")
    if leash:
        print("\n  浏览器残留（按会话）：" + " · ".join(f"{k} {v}" for k, v in leash.most_common()))
    silent = [ag for ag, x in agg.items() if x["n"] <= 1]
    if silent:
        print(f"\n  近 {a.days} 天只出现 ≤1 次（可能空转或已停）：{', '.join(silent[:10])}"
              + (" …" if len(silent) > 10 else ""))
    print(f"\n  结论：需暂停 {len(pause)} 个" + (f" → {', '.join(pause)}" if pause else "（无）"))
    return 1 if pause else 0


if __name__ == "__main__":
    raise SystemExit(main())
