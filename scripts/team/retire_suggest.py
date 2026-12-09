#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""retire_suggest.py — 「优胜劣汰」的退役建议（只出建议，不删排期）

## 规则（2026-12-07 用户：「团队进化就应该进行优胜劣汰」）
一个档位满足任一条 → **建议退役**（不是暂停，暂停是可恢复）：
  A. 在 `ops/paused.json` 里且已暂停 ≥14 天，无人恢复
  B. 近 21 天 run log 0 次记录，**且**契约里的 output 路径从未生成过文件（真正空转）
  C. 已被合并/替代（paused_reason 含「合并」）——由人确认后删除排期

**本脚本永不删除排期**；只写 `08-execution/team/retire-suggestions-<date>.md` 与会话报告。
恢复/退役都必须人工：从 paused.json 删除（恢复）或 schedule_edit delete（退役）。

用法：python3 scripts/team/retire_suggest.py [--dry]
退出码：0（有建议也返回 0，避免误当作错误）
"""
import argparse, datetime as dt, json, os

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAUSED = os.path.join(WS, "ops/paused.json")
RUNLOG = os.path.join(WS, "08-execution/run-log.jsonl")
CONTRACTS = os.path.join(WS, "ops/slot-contracts.json")
OUTDIR = os.path.join(WS, "08-execution/team")
TODAY = dt.date.today()


def load(p, default):
    if not os.path.exists(p):
        return default
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--include-silent", action="store_true",
                    help="同时列出「日/周档位近 21 天无记录」——该判定需要 排期↔agent 映射，"
                         "当前按标题分词匹配误报率高（2026-12-08 实测把「每日进度播报」误判），默认关闭")
    a = ap.parse_args()
    paused = (load(PAUSED, {"paused": []}) or {}).get("paused") or []
    rows = []
    if os.path.exists(RUNLOG):
        for l in open(RUNLOG, encoding="utf-8"):
            l = l.strip()
            if l:
                try:
                    rows.append(json.loads(l))
                except Exception:  # noqa: BLE001
                    pass
    by_agent = {}
    for r in rows:
        by_agent.setdefault(r.get("agent") or "?", []).append(r)
    contracts = (load(CONTRACTS, {"slots": []}) or {}).get("slots") or []

    sugg = []
    # A. 暂停 ≥14 天
    for p in paused:
        try:
            since = dt.date.fromisoformat(str(p.get("since"))[:10])
        except Exception:  # noqa: BLE001
            continue
        days = (TODAY - since).days
        if days >= 14:
            sugg.append({"id": p.get("id") or p.get("agent"), "title": p.get("agent"),
                         "reason": f"已暂停 {days} 天未恢复 · 原由：{str(p.get('reason'))[:60]}",
                         "action": "确认退役（schedule_edit delete）或恢复（从 paused.json 移除并说明）"})
        elif "合并" in str(p.get("reason") or ""):
            sugg.append({"id": p.get("id") or p.get("agent"), "title": p.get("agent"),
                         "reason": f"功能已合并（{str(p.get('reason'))[:40]}）",
                         "action": "确认退役：该档位的职责已由合并后的档位承担"})
    # B.（默认关闭，见 --include-silent）高频档位近 21 天无记录
    # 为什么默认关：排期标题与 run log 的 agent 名没有稳定映射（如「每日进度播报」→ daily-brief），
    # 2026-12-08 实测按标题分词匹配会把正常档位误判成沉默。需要先建 ops/slot-agents.json。
    if a.include_silent:
        cut = (TODAY - dt.timedelta(days=21)).isoformat()
        import re as _re

        def tokens(title):
            parts = _re.split(r"[（）()·,，、/\s]+", title)
            return [x for x in parts if len(x) >= 2][:6]

        # 2026-12-09：优先用 slot_id（run_log 自本日起记录）；没有 slot_id 的记录不参与沉默判定，
        # 避免"标题分词匹配"的误报（实测把每日进度播报误判）。
        tasks = [(str(r.get("at") or "")[:10], str(r.get("slot_id") or "")) for r in rows
                 if r.get("slot_id")]
        for c in contracts:
            cad = str(c.get("cadence") or "")
            if "MONTHLY" in cad or "COUNT=1" in cad:
                continue  # 月度/一次性不按"沉默"判退役
            title = str(c.get("title") or "")
            toks = tokens(title)
            if not toks:
                continue
            sid = str(c.get("id") or "")
            hit = any(at >= cut and task == sid for at, task in tasks)
            if not hit:
                sugg.append({"id": c.get("id"), "title": title,
                             "reason": "日/周档位近 21 天无 run log 记录",
                             "action": "观察一周；仍无记录再确认是否退役"})

    print(f"  暂停台账 {len(paused)} 条 · 契约 {len(contracts)} 条 · 退役建议 {len(sugg)} 条")
    for s in sugg:
        print(f"   · {str(s['title'])[:40]:<40} {s['reason'][:48]}")
    if not a.dry:
        os.makedirs(OUTDIR, exist_ok=True)
        p = os.path.join(OUTDIR, f"retire-suggestions-{TODAY}.md")
        lines = [f"# 退役建议（{TODAY}，自动生成）\n",
                 "> **只出建议，不删排期。** 退役需人工 `schedule_edit delete`，恢复需从 `ops/paused.json` 移除。\n"]
        if sugg:
            lines.append("| 档位 | 理由 | 建议动作 |")
            lines.append("|---|---|---|")
            for s in sugg:
                lines.append(f"| {str(s['title'])[:44]} | {s['reason']} | {s['action']} |")
        else:
            lines.append("本轮无退役建议。")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"  已写 {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
