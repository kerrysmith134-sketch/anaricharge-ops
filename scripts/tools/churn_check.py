#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""churn_check.py — 变更预算闸门（2026-11-29）

## 为什么有这个
11-14~11-24 这 10 天里，站点 `blog/*.html` 被改 **962 次**、首页被改 **16 次**，
同时还有 32 页国别合并、CSS/JS 全站哈希、产品规格改写。变量太多，
**任何涨跌都无法归因** —— 这就是「趋势下滑却说不清原因」的根因。

变更预算（写死，不临时放宽）：
  - 单周被改动页面 ≤ 60 个
  - 单周页面改版次数 ≤ 150
  - 首页单周改动 ≤ 2 次
  - 同一页面 14 天内不得重复改 title/meta（避免自相抵消的实验）

用法：
  python3 scripts/tools/churn_check.py            # 本周（周一起）
  python3 scripts/tools/churn_check.py --days 7
退出码：0 在预算内 / 2 超预算（调用方可决定是否阻断）
"""
import argparse, collections, datetime as dt, json, subprocess, sys

SITE = "/Users/kerrychu/anari-charge-website/06-site/anari-new-site"
BUDGET = {"pages": 60, "edits": 150, "home": 2}


def sh(args):
    return subprocess.run(args, cwd=SITE, capture_output=True, text=True, timeout=180).stdout.strip()



def content_churn(days):
    """真正的「内容改动」：对比窗口起点与 HEAD 的 title + <main> 正文。
    为什么必须这样算：本站资源是内容哈希（/assets/*/h/），每次改一个 CSS 就会重写
    全部 300+ 页面的 <link>/<script> 行 —— 用文件触碰次数会把「哈希刷新」误算成
    「内容大改」，从而把真正的判断依据淹没（2026-11-29 实测：触碰 327 页/4917 次，
    但内容改动远小于此）。"""
    import re as _re, os as _os
    sha = sh(["git", "rev-list", "-1", f"--before={_since_iso(days)}", "HEAD"])
    if not sha:
        return {"base": None, "content_pages": 0, "title_changes": 0, "main_changes": 0}
    cur = sh(["git", "rev-parse", "HEAD"])
    files = [f for f in sh(["git", "diff", "--name-only", sha, cur]).split("\n")
             if f.startswith("site/") and f.endswith(".html")]
    def norm(rev, f):
        c = sh(["git", "show", f"{rev}:{f}"])
        if not c:
            return (None, None)
        t = _re.search(r"<title>(.*?)</title>", c, _re.S)
        m = _re.search(r"<main[\s\S]*?</main>", c, _re.I)
        main = m.group(0) if m else c
        main = _re.sub(r"<script[\s\S]*?</script>", " ", main)
        main = _re.sub(r"<[^>]+>", " ", main)
        return (t.group(1).strip() if t else "", " ".join(main.split()))
    tc = mc = cp = 0
    for f in files:
        ot, om = norm(sha, f)
        nt, nm = norm(cur, f)
        if ot is None or nt is None:
            continue
        ch = False
        if ot != nt:
            tc += 1; ch = True
        if om != nm:
            mc += 1; ch = True
        if ch:
            cp += 1
    return {"base": sha[:8], "content_pages": cp, "title_changes": tc, "main_changes": mc}


def _since_iso(days):
    return (dt.date.today() - dt.timedelta(days=days)).isoformat()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    since = (dt.date.today() - dt.timedelta(days=a.days)).isoformat()
    files = [f for f in sh(["git", "log", "--name-only", "--format=", f"--since={since} 00:00"]).split("\n")
             if f.startswith("site/") and f.endswith(".html")]
    pages = set(files)
    home = sum(1 for f in files if f == "site/index.html")
    per_page = collections.Counter(files)
    hot = per_page.most_common(5)
    over = []
    if len(pages) > BUDGET["pages"]:
        over.append(f"改动页面 {len(pages)} > {BUDGET['pages']}")
    if len(files) > BUDGET["edits"]:
        over.append(f"改版次数 {len(files)} > {BUDGET['edits']}")
    if home > BUDGET["home"]:
        over.append(f"首页改动 {home} > {BUDGET['home']}")
    # 同一页面改 ≥3 次也报
    repeat = [(f, n) for f, n in per_page.items() if n >= 3]
    if repeat:
        over.append(f"同一页面被改 ≥3 次: {len(repeat)} 个（最热 {repeat[0][0].replace('site/','')} {repeat[0][1]} 次）")
    cc = content_churn(a.days)
    # 内容改动才是判断依据；文件触碰次数只作参考
    if cc["content_pages"] > BUDGET["pages"]:
        over.append(f"内容改动页面 {cc['content_pages']} > {BUDGET['pages']}")
    if cc["title_changes"] > 20:
        over.append(f"title 改动 {cc['title_changes']} > 20（过多实验会互相抵消）")
    rec = {"since": since, "pages": len(pages), "edits": len(files), "home": home,
           "budget": BUDGET, "over": over, "hot": hot[:5], "content": cc}
    if a.json:
        print(json.dumps(rec, ensure_ascii=False, indent=1))
    else:
        print(f"变更预算（{since} 起 {a.days} 天）")
        print(f"  文件触碰（含哈希刷新）：页面 {len(pages)} · 改版 {len(files)} 次 · 首页 {home} 次")
        print(f"  内容改动（title/正文）：{cc['content_pages']} 页 · title {cc['title_changes']} · "
              f"正文 {cc['main_changes']}（预算：{BUDGET['pages']} 页 / title ≤20）")
        for o in over:
            print(f"  ⚠️ {o}")
        if not over:
            print("  ✅ 在预算内")
    return 2 if over else 0


if __name__ == "__main__":
    sys.exit(main())
