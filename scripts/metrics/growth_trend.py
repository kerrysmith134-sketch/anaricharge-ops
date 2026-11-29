#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""growth_trend.py — 增长趋势监控 + 变更预算（2026-11-29 新增）

## 为什么有这个
2026-11-29 用户反馈「数据增长趋势下滑」。查下去不是单点问题，而是两件事叠在一起：
1. **曝光迁移**：老页（首页 −92、维修页 −60 …）掉的曝光被新生成的低排名长尾页补上，
   日均曝光还在涨，但**加权位次 17.45 → 19.95 → 23.31 一路变差**，CTR 被稀释；
2. **变更过密**：11-14~11-24 这 10 天里，`site/blog/*.html` 被改了 **962 次**，
   首页改了 16 次，外加 32 页国别合并 / CSS+JS 全站哈希 / 产品规格改写同时进行 ——
   **变量太多，任何观察都无法归因**。

所以本脚本做三件事（只读，不改站点）：
  1. 按周算「点击/日 · 展示/日 · 加权位次」，并把「曝光在长尾与老页之间的迁移」摊开；
  2. 算**变更预算**：统计窗口内被改动的页面数与改版次数（git），超过阈值就报警；
  3. 输出人读报告 + JSON，并在越线时 exit 2（供排期档/CI 调用）。

用法：
  python3 scripts/metrics/growth_trend.py                 # 最近 6 个完整周
  python3 scripts/metrics/growth_trend.py --weeks 10
  python3 scripts/metrics/growth_trend.py --json          # 只输出 JSON
退出码：0 正常 / 2 触发告警
"""
import argparse, collections, datetime as dt, json, os, re, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site")
DAILY = os.path.join(WS, "08-execution/daily")
OUT_MD = os.path.join(WS, "08-execution/tech/trend/growth-trend.md")
OUT_JSON = os.path.join(WS, "08-execution/tech/trend/growth-trend.json")

# 告警阈值（写死，别临时放宽）
TH_WOW_IMPR = -0.12     # 周曝光（按日均）环比跌幅超 12% → 告警
TH_WOW_CLICK = -0.30    # 周点击（按日均）环比跌幅超 30% → 告警
TH_POS = 2.0            # 加权位次变差超 2 位 → 告警
TH_CHURN_PAGES = 60     # 单周被改动的页面数超过 60 → 变更过密
TH_CHURN_EDITS = 150    # 单周页面改版次数超过 150 → 变更过密


def sh(args, cwd=SITE):
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=180).stdout.strip()
    except Exception:
        return ""


def pt_today():
    t = sh(["bash", "-lc", "TZ=America/Los_Angeles date +%Y-%m-%d"], cwd=WS)
    return dt.date.fromisoformat(t) if t else dt.date.today()


def week_windows(n):
    d = pt_today()
    last_sun = d - dt.timedelta(days=((d.weekday() + 1) % 7) or 7)
    out = []
    for i in range(n - 1, -1, -1):
        end = last_sun - dt.timedelta(days=7 * i)
        out.append((end - dt.timedelta(days=6), end))
    return out


def ensure_pull(start, end):
    f = os.path.join(DAILY, f"gsc-wk-{end}.json")
    if not os.path.exists(f):
        sh(["python3", "scripts/gsc_pull.py", "--start", str(start), "--end", str(end), "--out", f], cwd=WS)
    return f


def load(f):
    try:
        return json.load(open(f, encoding="utf-8"))
    except Exception:
        return {}


def group_of(url):
    p = url.replace("https://www.anaricharge.com", "") or "/"
    if p in ("/", ""):
        return "首页"
    seg = p.strip("/").split("/")[0]
    if seg in ("es", "ru"):
        rest = p.strip("/").split("/")
        return f"{seg}/" + (rest[1] if len(rest) > 1 else "")
    return seg


def git_churn(start, end):
    """窗口内被改动的页面数 / 改版次数 / 首页改动次数"""
    files = sh(["git", "log", "--name-only", "--format=", f"--since={start} 00:00", f"--until={end} 23:59"]).split("\n")
    files = [f for f in files if f.startswith("site/") and f.endswith(".html")]
    return {"files_changed": len(set(files)), "edits": len(files),
            "home_edits": sum(1 for f in files if f == "site/index.html")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int, default=6)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    weeks = week_windows(a.weeks)
    rows, alerts = [], []
    prev = None
    for start, end in weeks:
        f = ensure_pull(start, end)
        d = load(f)
        tot = d.get("page_totals") or {}
        days = (end - start).days + 1
        rec = {
            "start": str(start), "end": str(end), "days": days,
            "clicks": tot.get("clicks", 0), "impressions": tot.get("impressions", 0),
            "ctr": tot.get("ctr"), "position": tot.get("avg_position_weighted"),
            "clicks_per_day": round((tot.get("clicks", 0) or 0) / days, 2),
            "impr_per_day": round((tot.get("impressions", 0) or 0) / days, 1),
        }
        rec.update(git_churn(start, end))
        # 分组份额（本期）
        g = collections.defaultdict(lambda: {"i": 0, "c": 0, "n": 0})
        for p in (d.get("pages") or []):
            u = p.get("page")
            if not u:
                continue
            k = group_of(u)
            g[k]["i"] += p.get("impressions", 0)
            g[k]["c"] += p.get("clicks", 0)
            g[k]["n"] += 1
        rec["groups"] = {k: v for k, v in sorted(g.items(), key=lambda x: -x[1]["i"])[:6]}
        rows.append(rec)

        if prev:
            di = (rec["impr_per_day"] - prev["impr_per_day"]) / max(prev["impr_per_day"], 1)
            dc = (rec["clicks_per_day"] - prev["clicks_per_day"]) / max(prev["clicks_per_day"], 0.01)
            dp = (rec["position"] or 0) - (prev["position"] or 0)
            if di < TH_WOW_IMPR:
                alerts.append(f"{start}~{end}: 曝光/日环比 {di*100:+.1f}%（阈值 {TH_WOW_IMPR*100:.0f}%）")
            if dc < TH_WOW_CLICK:
                alerts.append(f"{start}~{end}: 点击/日环比 {dc*100:+.1f}%（阈值 {TH_WOW_CLICK*100:.0f}%）")
            if dp > TH_POS:
                alerts.append(f"{start}~{end}: 加权位次变差 {dp:+.2f} 位（阈值 {TH_POS}）")
        if rec["files_changed"] > TH_CHURN_PAGES or rec["edits"] > TH_CHURN_EDITS:
            alerts.append(f"{start}~{end}: 变更过密——改动页面 {rec['files_changed']}（阈值 {TH_CHURN_PAGES}）"
                          f"、改版 {rec['edits']} 次（阈值 {TH_CHURN_EDITS}）、首页 {rec['home_edits']} 次")
        prev = rec

    payload = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "weeks": rows, "alerts": alerts,
               "thresholds": {"wow_impressions": TH_WOW_IMPR, "wow_clicks": TH_WOW_CLICK,
                              "position": TH_POS, "churn_pages": TH_CHURN_PAGES, "churn_edits": TH_CHURN_EDITS}}
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    open(OUT_JSON, "w", encoding="utf-8").write(json.dumps(payload, ensure_ascii=False, indent=1))

    if a.json:
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return 2 if alerts else 0

    lines = ["# 增长趋势监控（自动生成）", "", f"生成时间：{payload['generated_at']}", "",
             "| 窗口 | 点击/日 | 展示/日 | CTR | 加权位次 | 改动页面 | 改版次数 | 首页改动 |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['start']}~{r['end']} | {r['clicks_per_day']} | {r['impr_per_day']} | "
                     f"{r['ctr']}% | {r['position']} | {r['files_changed']} | {r['edits']} | {r['home_edits']} |")
    lines += ["", "## 最新一周的分组曝光份额", ""]
    last = rows[-1]
    tot_i = sum(v["i"] for v in last["groups"].values()) or 1
    lines += ["| 分组 | 页数 | 展示 | 占比 | 点击 |", "|---|---|---|---|---|"]
    for k, v in last["groups"].items():
        lines.append(f"| {k} | {v['n']} | {v['i']} | {v['i']/tot_i*100:.1f}% | {v['c']} |")
    lines += ["", "## 告警", ""]
    lines += [f"- ⚠️ {x}" for x in alerts] or ["- ✅ 无告警"]
    lines += ["", "阈值（写死）：曝光/日环比 <12% · 点击/日环比 <30% · 位次变差 >2 · 单周改动页面 >60 或改版 >150"]
    os.makedirs(os.path.dirname(OUT_MD), exist_ok=True)
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 2 if alerts else 0


if __name__ == "__main__":
    sys.exit(main())
