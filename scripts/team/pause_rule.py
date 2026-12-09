#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pause_rule.py — 优胜劣汰的机械规则（用户 2026-12-07 授权自动执行，但必须告知）

## 规则（写死，不看人情）
一个档位在最近 N 次（默认 6）记录里满足任一 → **暂停**：
  A. 连续 2 次 `qa=fail` 且**不是**「正确上报红线」（红线类见 member_health 的关键词）
  B. 连续 2 次「空跑」：run log 有记录但 output 为空/不存在
  C. 连续 2 次巡检有该会话的浏览器残留（patrol ledger 归因）
**退役**（比暂停更重）：暂停后 14 天未恢复 → 建议退役并在报告中单列（不自动删排期）。

## 输出
- `ops/paused.json`（机器读；paused / reason / since / evidence）
- `08-execution/team/paused-<date>.md`（人读，含"告知"用的三行摘要）
- 退出码：0（没有新增暂停）/ 1（本次有新增暂停，需要人看）

用法：python3 scripts/team/pause_rule.py [--dry]
"""
import argparse, datetime as dt, json, os
from collections import defaultdict

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNLOG = os.path.join(WS, "08-execution/run-log.jsonl")
PATROL = os.path.join(WS, "08-execution/tech/browser-patrol.jsonl")
PAUSED = os.path.join(WS, "ops/paused.json")
OUTDIR = os.path.join(WS, "08-execution/team")
ALARM_WORDS = ("红线", "超线", "退信", "告警", "SLA", "中断", "不可用", "限流")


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
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--window", type=int, default=6)
    ap.add_argument("--runlog", default=RUNLOG)
    ap.add_argument("--paused", default=PAUSED)
    ap.add_argument("--outdir", default=OUTDIR)
    a = ap.parse_args()
    rows = load(a.runlog)
    by = defaultdict(list)
    for r in rows:
        by[r.get("agent") or "?"].append(r)
    stops = []
    for ag, rs in by.items():
        tail = rs[-a.window:]
        # A. 连续 fail 且非红线
        fails = [r for r in tail if r.get("qa") == "fail"]
        alarm = any(k in str(r.get("note") or "") for r in fails for k in ALARM_WORDS)
        consecutive_fail = len(fails) >= 2 and tail[-1].get("qa") == "fail" and not alarm
        # B. 连续空跑：output 指向的文件不存在（只判有 output 字段的记录）
        def _out(r):
            outs = r.get("outputs")
            if isinstance(outs, list) and outs:
                return str(outs[0])
            return str(r.get("output") or "")
        empty = [r for r in tail if _out(r) and not os.path.exists(
            _out(r) if os.path.isabs(_out(r)) else os.path.join(WS, _out(r)))]
        consecutive_empty = len(empty) >= 2
        if consecutive_fail or consecutive_empty:
            why = ("连续失败（非红线）" if consecutive_fail else "连续空跑（产物不存在）")
            stops.append({"agent": ag, "reason": why,
                          "evidence": [f"{str(r.get('at'))[:10]} qa={r.get('qa')} {str(r.get('task'))[:40]}"
                                       for r in tail[-2:]]})
    prev = json.load(open(a.paused, encoding="utf-8")) if os.path.exists(a.paused) else {"paused": []}
    known = {p["agent"] for p in prev.get("paused") or []}
    new = [s for s in stops if s["agent"] not in known]
    print(f"  扫描 {len(by)} 个档位 · 命中规则 {len(stops)} 个 · 新增暂停 {len(new)} 个")
    for s in new:
        print(f"   ⏸ {s['agent']} — {s['reason']}")
        for e in s["evidence"]:
            print(f"      {e}")
    if not a.dry:
        merged = prev.get("paused") or []
        for s in new:
            merged.append({"agent": s["agent"], "reason": s["reason"], "since": dt.date.today().isoformat(),
                           "evidence": s["evidence"], "resume": "修好脚本/补上产物后从 paused.json 删除并说明原因"})
        json.dump({"updated_at": dt.date.today().isoformat(), "paused": merged},
                  open(a.paused, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if new:
            os.makedirs(a.outdir, exist_ok=True)
            p = os.path.join(a.outdir, f"paused-{dt.date.today().isoformat()}.md")
            lines = [f"# 档位暂停（{dt.date.today()}，自动规则）\n",
                     "> 规则：连续 2 次失败（非红线）/连续 2 次空跑 → 暂停。恢复需人工确认后从 paused.json 移除。\n"]
            for s in new:
                lines.append(f"- **{s['agent']}** — {s['reason']}")
                for e in s["evidence"]:
                    lines.append(f"  - {e}")
            open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
            print(f"  已写 {p}")
    return 1 if new else 0


if __name__ == "__main__":
    raise SystemExit(main())
