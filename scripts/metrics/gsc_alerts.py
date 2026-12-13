#!/usr/bin/env python3
"""gsc_alerts.py — GSC 官方提醒的每日自检（2026-12-07 起因「Blocked by robots.txt」新建）

GSC 的邮件提醒没有公开 API，但提醒背后的三类事实都能用官方 API/线上文件核对：
  1) Sitemap 状态：sitemaps().list → errors / warnings / lastDownloaded 是否过期
  2) robots.txt vs sitemap：抓线上 robots，按 **Googlebot** 规则逐条测 sitemap URL，
     发现「被 robots 挡住的 sitemap 页」→ 这正是 GSC「Blocked by robots.txt」的来源
  3) 收录变化：比对最近两次全量审计，收录率跌 >2 个点、或 robots 阻断行出现 → 告警

用法：
  python3 scripts/metrics/gsc_alerts.py            # 打印 + 写 08-execution/gsc/gsc-alerts-<date>.md
  python3 scripts/metrics/gsc_alerts.py --quiet    # 只打印一行
退出码：0 无告警 / 1 有告警（供 watchdog/简报调用）
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
import urllib.parse
import urllib.request

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(WS, "scripts"))
SITE = "sc-domain:anaricharge.com"
BASE = "https://www.anaricharge.com"


def token():
    from gsc_pull import access_token
    return access_token()


def get(url, at, data=None):
    req = urllib.request.Request(url, data=data, headers={
        "Authorization": "Bearer " + at, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def sitemaps():
    at = token()
    q = urllib.parse.quote(SITE, safe="")
    d = get(f"https://searchconsole.googleapis.com/webmasters/v3/sites/{q}/sitemaps", at)
    out = []
    for s in d.get("sitemap", []) or []:
        out.append({"path": s.get("path"), "errors": int(s.get("errors") or 0),
                    "warnings": int(s.get("warnings") or 0),
                    "lastDownloaded": s.get("lastDownloaded"),
                    "lastSubmitted": s.get("lastSubmitted")})
    return out


def fetch(url):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; AnariOpsCheck/1.0)"})
    with urllib.request.urlopen(r, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def parse_robots(text, ua="Googlebot"):
    """极简 robots 解析：返回 (allow_all_rules, disallow_rules)，按最长匹配语义足够本站用。"""
    lines = [l.split("#")[0].strip() for l in text.splitlines()]
    groups = []  # [{'agents':[...], 'rules':[(allow,path)]}]
    cur = None
    for l in lines:
        if not l:
            continue
        low = l.lower()
        if low.startswith("user-agent:"):
            val = l.split(":", 1)[1].strip()
            if cur is None or cur["rules"]:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
            cur["agents"].append(val.lower())
        elif low.startswith("allow:") or low.startswith("disallow:"):
            if cur is None:
                cur = {"agents": ["*"], "rules": []}
                groups.append(cur)
            path = l.split(":", 1)[1].strip()
            if path:
                cur["rules"].append((low.startswith("allow"), path))
    # 选匹配组：精确 UA 优先，其次 *
    ua_l = ua.lower()
    chosen = [g for g in groups if any(a == ua_l for a in g["agents"])]
    if not chosen:
        chosen = [g for g in groups if "*" in g["agents"]]
    rules = [r for g in chosen for r in g["rules"]]
    return rules


def path_allowed(rules, path):
    """最长匹配优先（同长度 allow 优先）。"""
    best = (0, True)  # len, allow
    for allow, p in rules:
        if p == "/":
            m = True
        elif p.endswith("*"):
            m = path.startswith(p[:-1])
        else:
            m = path.startswith(p)
        if not m:
            continue
        ln = len(p)
        if ln > best[0] or (ln == best[0] and allow):
            best = (ln, allow)
    return best[1]


def latest_audits():
    """只取"全量审计"（inspected>=300）的最新两份，避免部分执行文件污染对比。"""
    fs = []
    for p in glob.glob(os.path.join(WS, "08-execution/tech/index-coverage-full-*.json")):
        try:
            import json as _json
            d = _json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        if int(d.get("inspected") or 0) >= 300:
            fs.append(p)
    fs.sort(key=os.path.getmtime)
    return fs[-2:] if len(fs) >= 2 else fs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    alerts, lines = [], []
    lines.append(f"# GSC 官方提醒自检 · {dt.date.today().isoformat()}")

    # 1) sitemap 状态
    sms = sitemaps()
    now = dt.datetime.now(dt.timezone.utc)
    for s in sms:
        lines.append(f"- Sitemap {s['path']}：errors={s['errors']} warnings={s['warnings']} lastDownloaded={s['lastDownloaded']}")
        if s["errors"] or s["warnings"]:
            alerts.append(f"sitemap 有错误/警告：{s['path']} errors={s['errors']} warnings={s['warnings']}")
        if s["lastDownloaded"]:
            try:
                t = dt.datetime.fromisoformat(s["lastDownloaded"].replace("Z", "+00:00"))
                if (now - t).days > 3:
                    alerts.append(f"sitemap {int((now - t).days)} 天未被 Google 下载：{s['path']}")
            except Exception:
                pass
    if not sms:
        alerts.append("sitemaps API 没返回任何 sitemap（可能未提交/无权限）")

    # 2) robots vs sitemap
    robots = fetch(f"{BASE}/robots.txt")
    rules = parse_robots(robots, "Googlebot")
    sm = fetch(f"{BASE}/sitemap.xml")
    urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", sm)
    blocked = []
    for u in urls:
        p = urllib.parse.urlparse(u).path or "/"
        if not path_allowed(rules, p):
            blocked.append(u)
    lines.append(f"- robots 对 Googlebot 规则数={len(rules)}；sitemap URL={len(urls)}；**被 robots 挡住={len(blocked)}**")
    for b in blocked[:20]:
        lines.append(f"  - 🚫 {b}")
    if blocked:
        alerts.append(f"{len(blocked)} 个 sitemap URL 被 robots.txt 挡住（GSC「Blocked by robots.txt」的直接来源）")

    # 3) 收录变化
    audits = latest_audits()
    if len(audits) >= 2:
        prev, cur = audits
        cp, cc = json.load(open(prev, encoding="utf-8")), json.load(open(cur, encoding="utf-8"))
        def pct(d):
            vd = d.get("verdict_dist") or {}
            s = d.get("summary") or {}
            pass_n = vd.get("PASS") or (s.get("by_verdict") or {}).get("PASS") or 0
            inspected = d.get("inspected") or 0
            return round(100.0 * pass_n / inspected, 1) if inspected else 0.0
        pp, pc = pct(cp), pct(cc)
        lines.append(f"- 最近两次审计收录率：{os.path.basename(prev)} {pp}% → {os.path.basename(cur)} {pc}%")
        if pc - pp <= -2:
            alerts.append(f"收录率下跌 {pp}% → {pc}%（{os.path.basename(cur)}）")
        rb = 0
        for r in cc.get("rows") or []:
            if "robots" in str(r.get("coverage", "")).lower():
                rb += 1
        if rb:
            alerts.append(f"最新审计有 {rb} 行 coverage 含 robots 字样")
    else:
        lines.append("- 审计文件不足两次，跳过收录对比")

    lines.append("")
    if alerts:
        lines.append("## 告警")
        lines += [f"- ⚠️ {x}" for x in alerts]
    else:
        lines.append("## 告警\n- 无（sitemap 无错误、robots 未挡 sitemap、收录无明显下跌）")
    out_dir = os.path.join(WS, "08-execution/gsc")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"gsc-alerts-{dt.date.today().isoformat()}.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    summary = ("GSC 提醒：无告警（sitemap 无错误 / robots 未挡 sitemap / 收录稳定）" if not alerts
               else "GSC 提醒：" + "；".join(alerts))
    print(summary)
    if not a.quiet:
        print("→", out)
        for l in lines:
            if l.startswith("-") or l.startswith("##"):
                pass
    return 1 if alerts else 0


if __name__ == "__main__":
    raise SystemExit(main())
