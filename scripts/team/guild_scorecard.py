#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guild_scorecard.py — v7 Guild 层记分卡（管理层的「谁对什么负责」）

## 为什么
三层结构里 Control / Guild / Executor 都有了，但**KPI 没归到 Guild**——
出问题时只能追到"某个档位"，追不到"哪个领域负责人没兜住"。

## 做什么（只读）
对 4 个 Guild 各出一行：负责的 KPI 现值/目标/状态 + 该 Guild 的档位数 + 档位健康（失败/空跑）
Guild-KPI 归属写在 `ops/guild-kpis.json`（一个 KPI 只归一个 Guild）。

用法：python3 scripts/team/guild_scorecard.py [--write]
退出码 0
"""
import argparse, datetime as dt, json, os
from collections import Counter, defaultdict

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load(p, default=None):
    fp = p if os.path.isabs(p) else os.path.join(WS, p)
    if not os.path.exists(fp):
        return default
    try:
        return json.load(open(fp, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def runlog():
    rows = []
    p = os.path.join(WS, "08-execution/run-log.jsonl")
    if not os.path.exists(p):
        return rows
    for l in open(p, encoding="utf-8"):
        l = l.strip()
        if l:
            try:
                rows.append(json.loads(l))
            except Exception:  # noqa: BLE001
                pass
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    board = load("ops/team-board.json", {}) or {}
    goals = {g.get("id"): g for g in (board.get("weekly_goals") or [])}
    contracts = (load("ops/slot-contracts.json", {}) or {}).get("slots") or []
    gk = (load("ops/guild-kpis.json", {}) or {}).get("guilds") or {}
    rows = runlog()
    cut = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    recent = [r for r in rows if (str(r.get("at"))[:10] >= cut)]

    by_guild = defaultdict(list)
    for c in contracts:
        by_guild[c.get("guild") or "?"].append(c)

    # 档位健康：用 slot_id → guild；历史无 slot_id 的用 slot-agent-map 反查 agent
    amap = (load("ops/slot-agent-map.json", {}) or {}).get("map") or {}
    slot_guild = {c.get("id"): (c.get("guild") or "?") for c in contracts}
    agent_guild = {ag: slot_guild.get(sid, "?") for ag, sid in amap.items()}
    guild_runs = Counter()
    guild_fail = Counter()
    for r in recent:
        g = slot_guild.get(r.get("slot_id") or "") or agent_guild.get(r.get("agent") or "", "?")
        guild_runs[g] += 1
        if r.get("qa") == "fail":
            guild_fail[g] += 1
    ag_qa = Counter()
    for r in recent:
        ag_qa[(r.get("agent"), r.get("qa"))] += 1

    print(f"  Guild 记分卡 · {dt.date.today()} · 周期 {board.get('cycle')}")
    print(f"  {'Guild':<12}{'档位':>4} {'近7天记录':>8} {'fail':>5} {'负责 KPI 与状态'}")
    out_rows = []
    for g, meta in (gk or {}).items():
        slots = by_guild.get(g, [])
        kpi_ids = [str(s).split(":")[-1] for s in (meta.get("sources") or [])]
        parts = []
        for k in kpi_ids:
            goal = goals.get(k)
            if goal:
                parts.append(f"{goal.get('metric')} {goal.get('current')} / {goal.get('target')} [{goal.get('status')}]")
        n_rec = guild_runs.get(g, 0)
        fails = guild_fail.get(g, 0)
        out_rows.append({"guild": g, "slots": len(slots), "kpis": parts})
        print(f"  {g:<12}{len(slots):>4} {n_rec:>8} {fails:>5} " + ("；".join(parts)[:96] if parts else "—"))

    # G-Ops 用系统信号
    patrol = load("08-execution/tech/browser-patrol.jsonl", []) or []
    leash = sum(sum(s.get("count", 0) for s in (p.get("sessions") or []))
                for p in patrol if str(p.get("at"))[:10] >= cut)
    fails_7d = sum(v for (ag, qa), v in ag_qa.items() if qa == "fail")
    print(f"  {'G-Ops(系统)':<12}{len(by_guild.get('G-Ops', [])):>4} {len(recent):>8} {fails_7d:>5} "
          f"浏览器残留 {leash} · 近 7 天记录 {len(recent)} · fail {fails_7d}")

    if a.write:
        outdir = os.path.join(WS, "08-execution/team")
        os.makedirs(outdir, exist_ok=True)
        p = os.path.join(outdir, f"guild-scorecard-{dt.date.today()}.md")
        lines = [f"# Guild 记分卡（{dt.date.today()} · {board.get('cycle')}）\n",
                 "> KPI 归属见 `ops/guild-kpis.json`；一个 KPI 只归一个 Guild。\n",
                 "| Guild | 档位数 | 负责 KPI（现值/目标/状态）|", "|---|---|---|"]
        for r in out_rows:
            lines.append(f"| {r['guild']} | {r['slots']} | {'；'.join(r['kpis']) or '—'} |")
        lines.append(f"| G-Ops（系统信号）| {len(by_guild.get('G-Ops', []))} | 近 7 天记录 {len(recent)} · fail {fails_7d} · 浏览器残留 {leash} |")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"  已写 {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
