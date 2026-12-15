#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""goal_reactivation.py — 受阻目标重新激活（2026-12-15 用户：受阻的目标重新激活）

扫描 team-board 的 blocked / postponed / blocked_by_authorization 任务 → 按当前事实
（收录 94.4% ≥90、外联 41≥40、12-13 队列已执行、R16 冻结仍在）逐条重判：

- reactivate：blocker 已解除（多为「收录<90%」「外联<40」等旧条件）→ status=open + blocked 清空
- keep_blocked_freeze：被 R16 冻结阻塞（内容/301/内链）→ blocked_by 更新为 R16，resume_on=2027-01-06
- await_user：需用户对外授权 → 保留，不擅自解除（R6）
- close_superseded：已被后续产出覆盖 → done

输出：ops/goal-reactivation.json + 08-execution/team/goal-reactivation-<date>.md
用法: python3 scripts/team/goal_reactivation.py [--write]
"""
import json, os, sys, datetime as dt

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOARD = os.path.join(WS, "ops/team-board.json")

# 事实锚（2026-12-15，dashboard-2026-12-15 / index-coverage-full-20261215）
FACTS = {"indexed_pct": 94.4, "outreach_actions": 41, "referring_domains": 6,
         "inquiries": 2, "cohort_executed": "2026-12-13", "freeze_until": "2027-01-05"}

# 逐条决定：id -> (decision, reason, extra)
DECISIONS = {
    # 因「收录<90% / 外联<40」等已失效的旧 blocker 被顺延的
    "P2-3": ("reactivate", "postponed_reason=收录 89.8%<90 已解除：现在 94.4%（391/414, 12-15 审计）。但内容改版仍受 R16 冻结 → 只做只读评估，解冻后动手", {"resume_on": "2027-01-06"}),
    "P2-8": ("reactivate", "postponed_reason=收录 89.8%<90 已解除：94.4%。hreflang 软门禁是工具/文档，不碰内容 → 可立即做", {}),
    "D-20261203-3": ("reactivate", "postponed_reason=收录 85.2%<90 已解除：94.4%。NEUTRAL 16 条 unknown 页 → 只读分析可立即做", {}),
    # 被 R16 冻结阻塞
    "P2-10": ("keep_blocked_freeze", "FREEZE-12-12 已过期，但 R16（2026-12-15~2027-01-05）仍禁 301/合并；队列已执行 12-13。解冻后重评", {"blocked_by": ["R16-FREEZE-2027-01-05"], "resume_on": "2027-01-06"}),
    # 需用户对外授权（R6）
    "P1-4": ("await_user", "外联发信/表单属对外动作，需用户逐次授权；本轮不擅自解除", {}),
    "P2-6": ("await_user", "A33 广告需用户授权（R3：广告需单次确认）", {}),
    "D-20261203-1": ("await_user", "GEO 停项需用户确认（blocked_by_authorization）", {}),
    # 已被后续产出覆盖
    "P1-8": ("close_superseded", "W49 编排复核已被 12-14 周编排覆盖（weekly/2026-12-14-weekly-orchestration.md）", {}),
    "M-20261201-1": ("close_superseded", "11 月归因已产出：08-execution/metrics/monthly/2026-11-attribution.md", {}),
    "D-20261201-1": ("close_superseded", "Gmail 预热清理已恢复（12-10~12-15 天天有记录；12-15 因桥断未跑已另记）", {}),
    "D-20261203-1X": ("noop", "", {}),
}


def main():
    write = "--write" in sys.argv
    b = json.load(open(BOARD, encoding="utf-8"))
    rows = []
    for t in b.get("tasks", []):
        tid = t.get("id")
        if tid not in DECISIONS:
            continue
        dec, reason, extra = DECISIONS[tid]
        if dec == "noop":
            continue
        before = t.get("status")
        if write:
            if dec == "reactivate":
                t["status"] = "open"
                t["blocked_by"] = []
                t["reactivated_at"] = "2026-12-15"
                t["reactivation_reason"] = reason
                t["blocked_by_authorization"] = None
                t.pop("postponed_reason", None)
            elif dec == "keep_blocked_freeze":
                t["status"] = "blocked"
                t["blocked_by"] = extra.get("blocked_by", ["R16-FREEZE-2027-01-05"])
                t["resume_on"] = extra.get("resume_on", "2027-01-06")
                t["blocked_reason"] = reason
            elif dec == "await_user":
                t["status"] = "open"
                t["blocked_by_authorization"] = t.get("blocked_by_authorization") or reason
            elif dec == "close_superseded":
                t["status"] = "done"
                t["closure_note"] = reason
        rows.append({"id": tid, "subject": t.get("subject"), "owner": t.get("owner"),
                     "before": before, "decision": dec, "reason": reason})
    out = {"as_of": "2026-12-15", "facts": FACTS, "rows": rows,
           "counts": {k: sum(1 for r in rows if r["decision"] == k) for k in set(r["decision"] for r in rows)}}
    if write:
        json.dump(out, open(os.path.join(WS, "ops/goal-reactivation.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(b, open(BOARD, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.makedirs(os.path.join(WS, "08-execution/team"), exist_ok=True)
        p = os.path.join(WS, "08-execution/team", "goal-reactivation-2026-12-15.md")
        lines = ["# 受阻目标重新激活 · 2026-12-15", "",
                 "用户：『受阻的目标重新激活』。按当前事实（收录 94.4% · 外联 41 · 引用域 6 · 12-13 队列已执行 · R16 冻结仍在）逐条重判。", "",
                 "| 任务 | owner | 之前 | 决定 | 理由 |", "|---|---|---|---|---|"]
        for r in rows:
            lines.append("| %s %s | %s | %s | **%s** | %s |" % (
                r["id"], str(r.get("subject"))[:40], r.get("owner"), r.get("before"), r["decision"], r["reason"][:90]))
        lines += ["", "## 仍被冻结挡住的", "- P2-10 pSEO 301 合并 → blocked_by R16，resume_on 2027-01-06",
                  "- geo-inbound-links-30kw（experiment）→ 等解冻（队列已 12-13 执行）",
                  "- 24 条 deferred_by_site_freeze 机会 → 2027-01-06 再看",
                  "", "## 需要用户授权的（未擅自解除）", "- P1-4 外联发信 · P2-6 广告 · D-20261203-1 GEO 停项"]
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("  reactivation:", out["counts"])
    for r in rows:
        print("   %-14s %-26s → %s" % (r["id"], r["before"], r["decision"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
