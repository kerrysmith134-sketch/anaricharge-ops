#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""monthly_due.py — 本月「该做但容易忘」的月度事项清单

## 为什么
1 日有「知识循环」定时档，但还有几件人工/半自动的月度事项散在文档里：
- 月度目标校准（targets-YYYY-MM.json）
- GSC 生成式 AI 报告抄数（API 取不到）
- 月度归因（A37 档位，1 日 11:17）
- 实验复测（内链/窄页 28 天后）

没有任何东西会在"到点没做"时提醒 → 半年后发现"没记"。
本脚本只**列出状态**（due / ok / unknown），不做任何写入。

用法：python3 scripts/knowledge/monthly_due.py
退出码：0（信息性）
"""
import datetime as dt, glob, json, os

WS = "/Users/kerrychu/anari-charge-website"
today = dt.date.today()


def exists(*p):
    return os.path.exists(os.path.join(WS, *p))


def main():
    m = today.strftime("%Y-%m")
    print(f"  月度事项清单 · {m}（今天 {today}）\n")

    # 1) 目标校准
    tgt = exists("knowledge", f"targets-{m}.json")
    print(f"  {'✅' if tgt else '⏳'} 目标校准：knowledge/targets-{m}.json"
          + ("" if tgt else "（照 calibration-2026-12.md 的方式反算）"))

    # 2) 知识循环（LEDGER 最近一次）
    led = os.path.join(WS, "knowledge/LEDGER.jsonl")
    last = None
    if os.path.exists(led):
        rows = [json.loads(l) for l in open(led, encoding="utf-8") if l.strip()]
        if rows:
            # LEDGER 行的日期字段是 date（2026-12-06 修：原来读 at/cycle，读不到判成「无记录」）
            last = (rows[-1].get("date") or rows[-1].get("at")
                    or rows[-1].get("cycle") or "")[:10]
    if last:
        days = (today - dt.date.fromisoformat(last)).days
        print(f"  {'✅' if days <= 35 else '⏳'} 知识循环：上次 {last}（{days} 天前；月度档在 1 日 10:00）")
    else:
        print("  ⏳ 知识循环：无 LEDGER 记录")

    # 3) GSC 生成式 AI 报告（按月台账）
    hist = os.path.join(WS, "08-execution/geo/gsc-ai-history.jsonl")
    months = []
    if os.path.exists(hist):
        months = [json.loads(l).get("month") for l in open(hist, encoding="utf-8") if l.strip()]
    prev = (today.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    has_prev = prev in months
    print(f"  {'✅' if has_prev else '⏳'} GSC AI 报告（{prev}）："
          + ("已入台账" if has_prev else "未记 → 用 gsc-ai-report-template 抄数后 ingest"))

    # 4) 实验复测
    base = os.path.join(WS, "knowledge/experiments/internal-links-2026-12-baseline.json")
    if os.path.exists(base):
        b = json.load(open(base, encoding="utf-8"))
        cap = (b.get("captured_at") or "")[:10]
        if cap:
            due = (dt.date.fromisoformat(cap) + dt.timedelta(days=28)).isoformat()
            print(f"  {'✅' if today.isoformat() >= due else '⏳'} 内链实验复测：基线 {cap} → 到期 {due}")
    else:
        print("  ⏳ 内链实验：无基线")

    # 4b) 技能快照（.agents 被 gitignore → 技能文本无版本历史，靠快照）
    snap = exists("knowledge", "snapshots", "skills", today.strftime("%Y-%m"))
    snaps = sorted(__import__("glob").glob(os.path.join(WS, "knowledge/snapshots/skills/*")))
    last_snap = os.path.basename(snaps[-1]) if snaps else ""
    if last_snap and last_snap[:7] == m:
        print(f"  ✅ 技能快照：{last_snap} 已快照")
    else:
        print(f"  ⏳ 技能快照：本月未快照（上次 {last_snap or '无'}）→ python3 scripts/knowledge/snapshot_skills.py")

    # 4c) skill 采用度（2026-12-15 加：升级了 ≠ 用上了）
    adp = exists("knowledge", "skill-adoption.json")
    if adp:
        a = json.load(open(os.path.join(WS, "knowledge/skill-adoption.json"), encoding="utf-8"))
        print(f"  ✅ skill 采用度：{a.get('cards_cited')}/{a.get('cards_total')} 卡 "
              f"({a.get('adoption_pct_cards')}%) · 文件 {a.get('files_citing')} · 方法 {a.get('methods_cited')} "
              f"（since {a.get('since')}）→ 月报第 5 个数字")
    else:
        print("  ⏳ skill 采用度：未读 → python3 scripts/knowledge/skill_adoption.py --write")
    # 4d) skill 升级验证到期
    try:
        reg = json.load(open(os.path.join(WS, "knowledge/experiments/registry.json"), encoding="utf-8"))
        for e in reg.get("experiments") or []:
            if e.get("kind") == "skill_upgrade" and e.get("status") not in ("judged", "complete"):
                print(f"  {'✅' if today.isoformat() >= e.get('judge_on','') else '⏳'} skill 升级验证 "
                      f"{e.get('id')}：到期 {e.get('judge_on')}")
    except Exception:
        pass

    # 5) 第二批窗口
    print(f"  {'✅' if today >= dt.date(2026, 12, 27) else '⏳'} 第二批队列窗口：2026-12-27 起"
          + ("（已到）" if today >= dt.date(2026, 12, 27) else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
