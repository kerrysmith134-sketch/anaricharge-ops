#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""goal_activation.py — v8 结果目标激活（2026-12-15 用户：数据全面下滑 → 迭代团队）

## 为什么
12-15 的 team-board 7 条周目标全是 on_track（收录 94.4%、内容 57 篇、外联 41 动作…），
同时 GSC 周点击 23→11（−52%）、CTR 0.59%→0.34%、位次 22.12→23.19、最后三天 0 点击。
**仪表盘亮绿灯往下掉 → 目标量错了**。v8 把"结果目标"激活为主目标：

| 目标 | 基线(12-07~13) | 止跌线(12-20) | 恢复线(01-05) |
|---|---:|---:|---:|
| 周曝光 | 3,199 | ≥3,199 | ≥3,800 |
| 周点击 | 11 | ≥11 | ≥23 |
| CTR | 0.34% | ≥0.34% | ≥0.59% |
| 加权位次 | 23.19 | ≤23.19 | ≤22.12 |

另加 `freeze_violations = 0`（freeze_check 必须 exit 0）。

## 输出
- `ops/goal-activation.json`（机器可读）
- `08-execution/team/goal-activation-<date>.md`
用法: python3 scripts/team/goal_activation.py [--write]
退出码 0
"""
import json, os, subprocess, sys, datetime as dt

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def latest_dashboard():
    d = os.path.join(WS, "08-execution/daily")
    fs = [f for f in os.listdir(d) if f.startswith("dashboard-") and f.endswith(".json")]
    # 2026-12-15 修：按文件名 max 会选到旧的 dashboard-20261110（'1' > '-'）→ 用 mtime
    return os.path.join(d, max(fs, key=lambda f: os.path.getmtime(os.path.join(d, f))))


def main():
    write = "--write" in sys.argv
    dash_path = latest_dashboard()
    d = json.load(open(dash_path, encoding="utf-8"))
    ws = [w for w in (d.get("weekly_series") or []) if w.get("complete")]
    ws.sort(key=lambda x: x["week_start"])
    cur, prev = ws[-1], ws[-2]

    def st_num(latest, stop, recover, higher_better=True):
        if higher_better:
            if latest >= recover: return "recovered"
            if latest >= stop: return "holding"
            return "breached"
        if latest <= recover: return "recovered"
        if latest <= stop: return "holding"
        return "breached"

    goals = [
        {"id": "O1", "metric": "周曝光", "unit": "impressions",
         "value": cur["impressions"], "prev": prev["impressions"],
         # 2026-12-24 修：stop_line 原先 = cur（自己比自己）→ 永远 holding、breached 恒空，
         # 连续下滑从不触发 R18 的复盘线。止跌线改成「不低于上周」。
         "stop_line": prev["impressions"], "recovery_line": 3800,
         "owner": "R1/R2",
         "status": st_num(cur["impressions"], prev["impressions"], 3800),
         "why": "12-05 前水位 3,800（FREEZE.json decision）"},
        {"id": "O2", "metric": "周点击", "unit": "clicks",
         "value": cur["clicks"], "prev": prev["clicks"],
         "stop_line": prev["clicks"], "recovery_line": 23, "owner": "R1/R3",
         "status": st_num(cur["clicks"], prev["clicks"], 23)},
        {"id": "O3", "metric": "CTR", "unit": "pct",
         "value": cur["ctr"], "prev": prev["ctr"],
         "stop_line": prev["ctr"], "recovery_line": 0.59, "owner": "R2/R3",
         "status": st_num(cur["ctr"], prev["ctr"], 0.59)},
        {"id": "O4", "metric": "加权位次", "unit": "position",
         "value": cur["avg_position_weighted"], "prev": prev["avg_position_weighted"],
         "stop_line": prev["avg_position_weighted"], "recovery_line": 22.12,
         "owner": "R2", "higher_better": False,
         "status": st_num(cur["avg_position_weighted"], prev["avg_position_weighted"], 22.12, False)},
    ]

    _act = {
        "O1": "R2：12-17 前核对 sitemap 310 vs 414 的收录/展示差（0 展示 noindex 之后），只读，不碰内容",
        "O2": "R3：12-18 前对 49 条商业意图词做查询级复盘（只读），标出位次 10–20 的 5 个机会",
        "O3": "R2：12-18 前核 12-13 队列 11 页 / 12-14 批的收录与 CTR 是否变化（只读）",
        "O4": "R2：跟踪 12-13 队列页位次（12-20 方向读数，不下结论）",
    }
    for _g in goals:
        _g["first_action"] = _act.get(_g["id"], "R1：每天 freeze_check exit 0")
        _g["reactivated_at"] = "2026-12-15"
        _g["review_on"] = "2026-12-22"

    # 冻结合规
    try:
        rc = subprocess.run([sys.executable, os.path.join(WS, "scripts/tools/freeze_check.py")],
                            capture_output=True, text=True, cwd=WS, timeout=120).returncode
    except Exception:  # noqa: BLE001
        rc = 1
    goals.append({"id": "O5", "metric": "冻结合规", "unit": "violations",
                  "value": 0 if rc == 0 else 1, "prev": 0, "stop_line": 0,
                  "recovery_line": 0, "owner": "R1", "status": "ok" if rc == 0 else "breached",
                  "why": "freeze_check exit %s" % rc})

    out = {"as_of": dt.date.today().isoformat(), "dashboard": os.path.relpath(dash_path, WS),
           "window": {"current": [cur["week_start"], cur["week_end"]],
                      "previous": [prev["week_start"], prev["week_end"]]},
           "goal_set": "v8 outcome-first (2026-12-15 activated)",
           "goals": goals,
           "breached": [g["id"] for g in goals if g["status"] == "breached"],
           "note": "结果目标替代活动目标成为主目标；活动指标(收录/发稿/外联)只作辅证"}
    if write:
        json.dump(out, open(os.path.join(WS, "ops/goal-activation.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        os.makedirs(os.path.join(WS, "08-execution/team"), exist_ok=True)
        p = os.path.join(WS, "08-execution/team", "goal-activation-%s.md" % dt.date.today())
        lines = ["# v8 结果目标激活 · %s" % dt.date.today(), "",
                 "窗口: 本周 `%s~%s` · 上周 `%s~%s`" % (cur["week_start"], cur["week_end"], prev["week_start"], prev["week_end"]), "",
                 "| 目标 | 上周 | 本周 | 止跌线 | 恢复线 | 状态 | 负责 |", "|---|---:|---:|---:|---:|---|---|"]
        for g in goals:
            lines.append("| %s %s | %s | **%s** | %s | %s | **%s** | %s |" % (
                g["id"], g["metric"], g.get("prev"), g.get("value"), g.get("stop_line"),
                g.get("recovery_line"), g["status"], g.get("owner")))
        lines += ["", "红项: " + (", ".join(out["breached"]) or "无"), "",
                  "> 12-22 复看是否止跌；01-05 复看是否到恢复线；未到则继续冻结（解冻需用户书面批准）"]
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("  v8 goal activation · %s" % out["as_of"])
    for g in goals:
        print("   %s %-8s %-10s → %-10s [%s]" % (g["id"], g["metric"], g.get("prev"), g.get("value"), g["status"]))
    print("  breached:", ", ".join(out["breached"]) or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
