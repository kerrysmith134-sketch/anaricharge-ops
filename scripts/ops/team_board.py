#!/usr/bin/env python3
"""team_board.py — 团队每日管理：结果导向派单 + 数据反馈调整

用法:
  python3 scripts/ops/team_board.py daily       # 每日简报：完成/逾期/今日派单
  python3 scripts/ops/team_board.py sync        # 按证据文件存在性自动勾完成
  python3 scripts/ops/team_board.py adjust      # 按真实数据反馈调整优先级/新增任务/标记无效
  python3 scripts/ops/team_board.py dispatch [date]
  python3 scripts/ops/team_board.py render      # 渲染滚动任务板 markdown
"""
import glob
import json
import os
import re
import subprocess
import sys
import datetime as dt

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOARD = os.path.join(WS, "ops", "team-board.json")
HIST = os.path.join(WS, "ops", "board-history.jsonl")


def load():
    with open(BOARD, encoding="utf-8") as f:
        return json.load(f)


def save(b):
    b["updated_at"] = dt.date.today().isoformat()
    json.dump(b, open(BOARD, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def evidence_ok(paths):
    return bool(paths) and all(os.path.exists(os.path.join(WS, p)) for p in paths)


def sync(b):
    changed = []
    for t in b["tasks"]:
        if t["status"] != "open":
            continue
        if evidence_ok(t.get("evidence")):
            t["status"] = "done"
            changed.append(t["id"])
    if changed:
        save(b)
    return changed


def open_tasks(b):
    return [t for t in b["tasks"] if t["status"] == "open"]


def dispatch(b, day):
    plan = {}
    pool = [t for t in open_tasks(b)
            if not (t.get("postponed_reason") and t.get("priority") != "P1")]
    # 被拆分的大任务排在子任务之后（先做最小动作）
    ordered = sorted(pool, key=lambda x: (0 if x.get("priority") == "P1" else 1,
                                          1 if x.get("split_into") else 0,
                                          x.get("due") or "9999", x["id"]))
    for t in ordered:
        owner = t["owner"]
        if len(plan.get(owner, [])) >= 2:
            continue
        plan.setdefault(owner, []).append(t)
    return plan


def fmt_task(t):
    return "[%s] %s（due %s）" % (t["id"], t["subject"], t.get("due", "-"))


def cmd_daily(b):
    today = dt.date.today()
    synced = sync(b)
    op = open_tasks(b)
    overdue = [t for t in op if t.get("due") and t["due"] < today.isoformat()]
    done = [t for t in b["tasks"] if t["status"] == "done"]
    print("📋 团队管理简报 · %s（%s）" % (today.isoformat(), b.get("cycle", "")))
    print("完成 %d / 未完成 %d / 逾期 %d%s" % (len(done), len(op), len(overdue),
          ("；自动勾选: " + ",".join(synced)) if synced else ""))
    if overdue:
        for t in overdue:
            print("  逾期: " + fmt_task(t) + " owner=" + t["owner"])
    print("")
    for g in b["weekly_goals"]:
        flag = {"on_track": "✅", "at_risk": "⚠️", "off_track": "❌"}.get(g["status"], "·")
        print("  %s %s: %s（目标 %s / %s）" % (flag, g["metric"], g["current"], g["target"], g["owner"]))
    print("")
    print("今日派单：")
    for owner, tasks in dispatch(b, today).items():
        print("  %s: %s" % (owner, " + ".join(t["id"] for t in tasks)))


def _latest(pattern):
    fs = glob.glob(os.path.join(WS, pattern))
    return max(fs, key=os.path.getmtime) if fs else None


def collect_metrics():
    m = {"date": dt.date.today().isoformat()}
    f = _latest("08-execution/tech/index-coverage*.json")
    if f:
        d = json.load(open(f, encoding="utf-8"))
        inspected = d.get("inspected") or 0
        # 2026-12-06：兼容新审计 schema（summary.by_verdict），否则收录显示 "?"
        _sum = d.get("summary") or {}
        idx = ((d.get("verdict_dist") or {}).get("PASS")
               or (_sum.get("by_verdict") or {}).get("PASS"))
        m["indexed_pct"] = d.get("indexed_pct") or (idx / inspected * 100 if inspected and idx is not None else None)
        m["inspected"] = inspected
        m["sitemap_urls"] = d.get("sitemap_urls")
        m["index_audit"] = os.path.basename(f)
    try:
        out = subprocess.run([sys.executable, os.path.join(WS, "scripts", "metrics", "d1_query.py"), "counts"],
                             capture_output=True, text=True, timeout=90).stdout
        mm = re.search(r'"total"\s*:\s*(\d+)', out)
        m["inquiries"] = int(mm.group(1)) if mm else None
    except Exception:
        m["inquiries"] = None
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
        import outreach_actions as oa
        m["outreach_actions"] = oa.summarize(oa.load_rows())["total"]
    except Exception:
        m["outreach_actions"] = None
    try:
        d = json.load(open(os.path.join(WS, "08-execution", "backlink", "referring-domains.json"), encoding="utf-8"))
        rows = d.get("rows") if isinstance(d, dict) else d
        m["referring_domains"] = len(rows or [])
    except Exception:
        m["referring_domains"] = None
    try:
        d = json.load(open(os.path.join(WS, "08-execution", "content", "content-ledger.json"), encoding="utf-8"))
        entries = d.get("entries") if isinstance(d, dict) else d
        m["content_week"] = len([e for e in entries or []
                                 if str(e.get("date", "")) >= "2026-11-24" and e.get("slug")])
    except Exception:
        m["content_week"] = None
    try:
        d = dt.date.today()
        wk = (d - dt.timedelta(days=d.weekday())).isoformat()
        n = 0
        for f in glob.glob(os.path.join(WS, "08-execution/community/published/*")):
            if dt.date.fromtimestamp(os.path.getmtime(f)).isoformat() >= wk:
                n += 1
        m["social_week"] = n
    except Exception:
        m["social_week"] = None
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
        import ga4_query as gq
        today = dt.date.today().isoformat()
        r = gq.post("runReport", {"dateRanges": [{"startDate": today, "endDate": today}],
                                  "dimensions": [{"name": "eventName"}],
                                  "metrics": [{"name": "eventCount"}], "limit": 10})
        ev = {row["dimensionValues"][0]["value"]: int(row["metricValues"][0]["value"])
              for row in r.get("rows", [])}
        m["ga4_events"] = ev
        m["ga4_pageviews_today"] = ev.get("page_view", 0)
        # GA4 标准报表 T+24h：今天通常为空，判定用昨天
        y = (dt.date.today() - dt.timedelta(days=1)).isoformat()
        r2 = gq.post("runReport", {"dateRanges": [{"startDate": y, "endDate": y}],
                                   "dimensions": [{"name": "eventName"}],
                                   "metrics": [{"name": "eventCount"}], "limit": 10})
        ev2 = {row["dimensionValues"][0]["value"]: int(row["metricValues"][0]["value"])
               for row in r2.get("rows", [])}
        m["ga4_events_yesterday"] = ev2
        m["ga4_pageviews_yesterday"] = ev2.get("page_view", 0)
    except Exception:
        m["ga4_events"] = None
        m["ga4_pageviews_today"] = None
    return m


def adjust(b):
    m = collect_metrics()
    os.makedirs(os.path.dirname(HIST), exist_ok=True)
    with open(HIST, "a", encoding="utf-8") as f:
        f.write(json.dumps(m, ensure_ascii=False) + "\n")
    changes = []
    tasks = {t["id"]: t for t in b["tasks"]}

    def boost(tid, reason):
        t = tasks.get(tid)
        if t and t["status"] == "open" and t.get("priority") != "P1":
            t["priority"] = "P1"
            t["boost_reason"] = reason
            changes.append("提权 %s：%s" % (tid, reason))

    def add_task(tid, subject, owner, result, due):
        if tid in tasks:
            return
        t = {"id": tid, "subject": subject, "owner": owner, "due": due, "status": "open",
             "evidence": [], "result": result, "started": m["date"], "expect_metric": "",
             "priority": "P1", "boost_reason": "数据反馈新增"}
        b["tasks"].append(t)
        tasks[tid] = t
        changes.append("新增 %s（%s）：%s" % (tid, owner, subject))

    if m.get("indexed_pct") is not None and m["indexed_pct"] < 90:
        boost("P1-1", "收录 %.1f%% <90%%" % m["indexed_pct"])
        if m.get("sitemap_urls") and m.get("inspected") and m["sitemap_urls"] - m["inspected"] > 10:
            add_task("D-%s-1" % m["date"].replace("-", ""), "补录：剩余未审计 URL（增量审计清单）", "R2",
                     "inspected 覆盖 ≥ sitemap-5", "2026-11-30")
    if m.get("outreach_actions") is not None and m["outreach_actions"] < 40:
        boost("P1-4", "外联动作 %d/40" % m["outreach_actions"])
    if m.get("referring_domains") is not None and m["referring_domains"] < 5:
        boost("P2-7", "引用域 %d/5" % m["referring_domains"])
    if m.get("inquiries") is not None and m["inquiries"] < 2:
        add_task("D-%s-2" % m["date"].replace("-", ""), "询盘复查：D1 低于目标，逐条确认状态与下一步", "R1",
                 "每条询盘有 next step + owner", "2026-11-29")
    if m.get("ga4_pageviews_yesterday") == 0 and m.get("ga4_pageviews_today") == 0:
        add_task("D-%s-3" % m["date"].replace("-", ""), "GA4 事件核查：今日 page_view=0，复测链路", "R6",
                 "当日 page_view ≥1 或给出断点", "2026-11-28")
    if m.get("content_week") is not None and m["content_week"] < 5:
        boost("P1-3", "本周内容 %d <5" % m["content_week"])
    for t in b["tasks"]:
        if t["status"] != "open" or not t.get("expect_metric"):
            continue
        cur = m.get(t["expect_metric"])
        if cur is None:
            continue
        # 2026-12-04 修：先记基线，只有"当前 ≤ 基线"才算无效（旧逻辑把 34→36 的改善误判成无效）
        if "baseline" not in t:
            t["baseline"] = cur
            continue
        try:
            age = (dt.date.today() - dt.date.fromisoformat(t.get("started", m["date"]))).days
        except Exception:
            continue
        if age >= 7 and cur <= t["baseline"]:
            t["status"] = "review"
            t["effect_none"] = "%s 未见改善（%s）" % (t["expect_metric"], m.get(t["expect_metric"]))
            changes.append("标记无效 %s：%s" % (t["id"], t["effect_none"]))
    # ---- 结果目标自动回填（每天用真实数据更新 current/status）----
    def set_goal(gid, current, status):
        for g in b["weekly_goals"]:
            if g["id"] == gid:
                if g.get("current") != current:
                    changes.append("目标 %s 更新：%s（%s）" % (gid, current, status))
                g["current"] = current
                g["status"] = status

    if m.get("indexed_pct") is not None:
        set_goal("G1", "%.1f%% (%s/%s, %s)" % (m["indexed_pct"], m.get("inspected"), m.get("sitemap_urls"), m.get("index_audit", "")),
                 "on_track" if m["indexed_pct"] >= 90 else "at_risk")
    if m.get("inquiries") is not None:
        set_goal("G2", "%s 条" % m["inquiries"], "on_track" if m["inquiries"] >= 2 else "at_risk")
    if m.get("outreach_actions") is not None:
        set_goal("G3", "%s/40" % m["outreach_actions"], "on_track" if m["outreach_actions"] >= 40 else "at_risk")
    if m.get("referring_domains") is not None:
        set_goal("G4", "%s" % m["referring_domains"], "on_track" if m["referring_domains"] >= 5 else "at_risk")
    if m.get("content_week") is not None:
        set_goal("G5", "本周 %s 篇" % m["content_week"], "on_track" if m["content_week"] >= 5 else "at_risk")
    if m.get("social_week") is not None:
        set_goal("G7", "本周 %s 条" % m["social_week"], "on_track" if m["social_week"] >= 3 else "at_risk")
    if m.get("ga4_pageviews_today") is not None:
        set_goal("G6", "昨日 page_view %s / form_start %s" % (m.get("ga4_pageviews_yesterday"), (m.get("ga4_events_yesterday") or {}).get("form_start")),
                 "on_track" if (m.get("ga4_pageviews_yesterday") or 0) > 0 else "at_risk")

    # ---- 落后目标 → 抽走该 owner 的 P2 任务（把产能还给 P1）----
    behind = []
    if m.get("indexed_pct") is not None and m["indexed_pct"] < 90:
        behind.append(("R2", "收录 %.1f%% <90%%" % m["indexed_pct"]))
    if m.get("outreach_actions") is not None and m["outreach_actions"] < 40:
        behind.append(("R4", "外联 %s/40" % m["outreach_actions"]))
    if m.get("referring_domains") is not None and m["referring_domains"] < 5:
        behind.append(("R4", "引用域 %s/5" % m["referring_domains"]))
    if m.get("content_week") is not None and m["content_week"] < 5:
        behind.append(("R3", "内容 %s<5" % m["content_week"]))
    for owner, why in behind:
        for t in [x for x in b["tasks"] if x["status"] == "open" and x["owner"] == owner
                  and x.get("priority") == "P2" and not x.get("postponed_reason")]:
            try:
                old = t.get("due") or m["date"]
                t["due"] = (dt.date.fromisoformat(old) + dt.timedelta(days=7)).isoformat()
            except Exception:
                pass
            t["postponed_reason"] = why
            changes.append("顺延 %s（%s）：%s" % (t["id"], owner, why))

    opens = [t for t in b["tasks"] if t["status"] == "open"]
    p1 = [t for t in opens if t.get("priority") == "P1"]
    if len(p1) < 5:
        for t in sorted([x for x in opens if x.get("priority") != "P1"], key=lambda x: x["id"]):
            t["priority"] = "P1"
            p1.append(t)
            changes.append("P1 不足 5，提升 %s" % t["id"])
            if len(p1) >= 5:
                break
    save(b)
    return m, changes


def _prev_metrics():
    try:
        lines = [l for l in open(HIST, encoding="utf-8") if l.strip()]
    except Exception:
        return None
    if not lines:
        return None
    try:
        return json.loads(lines[-1])
    except Exception:
        return None


def cmd_adjust(b):
    prev = _prev_metrics()
    m, changes = adjust(b)
    keys = [("indexed_pct", "收录%"), ("inquiries", "D1"), ("outreach_actions", "外联动作"),
            ("referring_domains", "引用域"), ("content_week", "内容/周"), ("social_week", "社媒/周"),
            ("ga4_pageviews_today", "GA4 page_view")]
    if prev:
        delta = []
        for k, label in keys:
            a, bb = prev.get(k), m.get(k)
            if isinstance(a, (int, float)) and isinstance(bb, (int, float)) and a != bb:
                delta.append("%s %s→%s" % (label, a, bb))
        if delta:
            print("📈 与上次相比：" + " · ".join(delta))
            print("")
    print("📊 数据反馈调整 · %s" % m["date"])
    print("信号：收录 %s%% · D1 %s · 外联 %s · 引用域 %s · 内容/周 %s · 社媒/周 %s · GA4 今日 page_view %s" % (
        ("%.1f" % m["indexed_pct"]) if m.get("indexed_pct") is not None else "?",
        m.get("inquiries"), m.get("outreach_actions"), m.get("referring_domains"),
        m.get("content_week"), m.get("social_week"), m.get("ga4_pageviews_today")))
    print("")
    if changes:
        print("本次调整：")
        for c in changes:
            print("  - " + c)
    else:
        print("本次无需调整")
    print("")
    print("调整后明日派单：")
    for owner, tasks in dispatch(b, dt.date.today() + dt.timedelta(days=1)).items():
        for t in tasks:
            print("  %s → %s [%s] %s" % (owner, t["id"], t.get("priority", ""), t["subject"]))


def cmd_dispatch(b, day):
    try:
        d = dt.date.fromisoformat(day)
    except Exception:
        d = dt.date.today()
    print("派单 · %s" % d.isoformat())
    for owner, tasks in dispatch(b, d).items():
        for t in tasks:
            print("  %s → %s" % (owner, fmt_task(t)))


def cmd_assign(b, day):
    try:
        d = dt.date.fromisoformat(day)
    except Exception:
        d = dt.date.today()
    plan = dispatch(b, d)
    path = os.path.join(WS, "08-execution", "daily", "%s-assignment.md" % d.isoformat())
    L = ["# 团队派单 · %s" % d.isoformat(), "",
         "> 由 `team_board.py assign` 生成；数据源 `ops/team-board.json`。规则：P1 优先、每人 ≤2、被顺延 P2 不派。",
         "", "| 成员 | 主任务 | 备任务 | 结果标准 | due |", "|---|---|---|---|---|"]
    for owner, tasks in plan.items():
        main = tasks[0]
        backup = tasks[1] if len(tasks) > 1 else None
        L.append("| %s | %s | %s | %s | %s |" % (
            owner, "%s %s" % (main["id"], main["subject"]),
            ("%s %s" % (backup["id"], backup["subject"])) if backup else "—",
            main.get("result", ""), main.get("due", "-")))
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("assigned", os.path.relpath(path, WS))


def cmd_render(b):
    path = os.path.join(WS, "08-execution", "plan", "rolling-backlog.md")
    L = ["# 滚动任务板（动态生成）", "",
         "> 由 `scripts/ops/team_board.py render` 生成；唯一数据源 `ops/team-board.json`。", "",
         "更新：%s · 周期 %s" % (b.get("updated_at"), b.get("cycle", "")), "",
         "## 结果目标", "", "| 指标 | 目标 | 当前 | 状态 | owner |", "|---|---|---|---|---|"]
    for g in b["weekly_goals"]:
        L.append("| %s | %s | %s | %s | %s |" % (g["metric"], g["target"], g["current"], g["status"], g["owner"]))
    L += ["", "## 任务（结果导向）", "",
          "| ID | 任务 | 结果标准 | owner | due | 状态 |", "|---|---|---|---|---|---|"]
    for t in sorted(b["tasks"], key=lambda x: x["id"]):
        L.append("| %s | %s | %s | %s | %s | %s |" % (
            t["id"], t["subject"], t.get("result", ""), t["owner"], t.get("due", "-"), t["status"]))
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("rendered", os.path.relpath(path, WS))


def main():
    if not os.path.exists(BOARD):
        raise SystemExit("缺 ops/team-board.json")
    b = load()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "daily"
    if cmd == "daily":
        cmd_daily(b)
    elif cmd == "sync":
        print("synced:", sync(b))
    elif cmd == "adjust":
        cmd_adjust(b)
    elif cmd == "assign":
        cmd_assign(b, sys.argv[2] if len(sys.argv) > 2 else "")
    elif cmd == "dispatch":
        cmd_dispatch(b, sys.argv[2] if len(sys.argv) > 2 else "")
    elif cmd == "render":
        cmd_render(b)
    else:
        raise SystemExit("用法: daily | sync | adjust | dispatch [date] | render")


if __name__ == "__main__":
    main()
