#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""freeze_check.py — 冻结期守卫（2026-11-30 起）

## 背景
`ops/FREEZE.json` 记录了 14 天冻结（11-30 ~ 12-13）：只用修复类改动，
不做 title 批量改写、不新增内容页、不合并迁移、不动首页。
原因：11-29 诊断显示单周 336 页改动、168 个 title 重写 → 趋势无法归因。

## 它做什么（只读，不阻断发布，只报警）
- 读 `ops/FREEZE.json`，判断当前是否在冻结期
- 统计冻结期内**内容级**改动：改动页数、title 改动数、首页改动数
- 越线时 exit 2 并打印逐条越线项，供发布前自检 / 排期档汇报

用法：
  python3 scripts/tools/freeze_check.py           # 人类可读
  python3 scripts/tools/freeze_check.py --json    # 机器可读
退出码：0 = 未冻结或冻结期内未越线 / 2 = 越线
"""
import datetime as dt, json, os, re, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site")
FREEZE = os.path.join(WS, "ops/FREEZE.json")
LIMITS = {"content_pages": 5, "title": 0, "home": 0}   # 冻结期只允许修复：≤5 页、title 0 改、首页 0 改


def sh(args):
    try:
        return subprocess.run(args, cwd=SITE, capture_output=True, text=True, timeout=180).stdout.strip()
    except Exception:
        return ""


def norm(rev, f):
    c = sh(["git", "show", f"{rev}:{f}"])
    if not c:
        return (None, None)
    t = re.search(r"<title>(.*?)</title>", c, re.S)
    m = re.search(r"<main[\s\S]*?</main>", c, re.I)
    body = m.group(0) if m else c
    body = re.sub(r"<script[\s\S]*?</script>", " ", body)
    body = re.sub(r"<[^>]+>", " ", body)
    return (t.group(1).strip() if t else "", " ".join(body.split()))


def main():
    as_json = "--json" in sys.argv
    try:
        fz = json.load(open(FREEZE, encoding="utf-8"))
    except Exception:
        print("未找到 ops/FREEZE.json → 视为未冻结")
        return 0
    today = dt.date.today().isoformat()
    if not fz.get("active") or not (fz["start"] <= today <= fz["end"]):
        msg = f"冻结未生效（{fz.get('start')}~{fz.get('end')}，今天 {today}）"
        print(msg if not as_json else json.dumps({"active": False, "msg": msg}, ensure_ascii=False))
        return 0

    # 优先用冻结生效时的基线提交（避免把生效前当天的改动算进预算）
    if fz.get("baseline_commit"):
        base = sh(["git", "rev-parse", fz["baseline_commit"]]) or sh(["git", "rev-list", "-1", f"--before={fz['start']} 00:00", "HEAD"])
    else:
        base = sh(["git", "rev-list", "-1", f"--before={fz['start']} 00:00", "HEAD"])
    cur = sh(["git", "rev-parse", "HEAD"])
    files = [f for f in sh(["git", "diff", "--name-only", base, cur]).split("\n")
             if f.startswith("site/") and f.endswith(".html")] if base else []
    cp = tc = mc = home = 0
    for f in files:
        ot, ob = norm(base, f)
        nt, nb = norm(cur, f)
        if ot is None or nt is None:
            continue
        ch = False
        if ot != nt:
            tc += 1; ch = True
        if ob != nb:
            mc += 1; ch = True
        if ch:
            cp += 1
        if f == "site/index.html" and ch:
            home += 1
    # 冻结期禁止新增内容页：用 diff 状态 A（新增）判定
    added = [l.split("\t")[-1] for l in sh(["git", "diff", "--name-status", "--diff-filter=A", base, cur]).split("\n")
             if "\tsite/" in "\t" + l and l.strip().endswith(".html")]
    new_pages = len([f for f in added if f.startswith("site/") and f.endswith(".html")])
    over = []
    if new_pages > 0:
        over.append(f"新增内容页 {new_pages} 个（冻结期禁止，见 ops/CHANGE-CONTROL.md）")
    if cp > LIMITS["content_pages"]:
        over.append(f"内容改动 {cp} 页 > 冻结上限 {LIMITS['content_pages']}")
    if tc > LIMITS["title"]:
        over.append(f"title 改动 {tc} > 冻结上限 {LIMITS['title']}")
    if home > LIMITS["home"]:
        over.append(f"首页改动 {home} > 冻结上限 {LIMITS['home']}")
    rec = {"active": True, "start": fz["start"], "end": fz["end"], "today": today,
           "base": (base or "")[:8], "content_pages": cp, "title_changes": tc,
           "main_changes": mc, "home_changes": home, "new_pages": new_pages, "limits": LIMITS, "over": over}
    if as_json:
        print(json.dumps(rec, ensure_ascii=False, indent=1))
    else:
        print(f"🧊 冻结期 {fz['start']} ~ {fz['end']}（今天 {today}，base {rec['base']}）")
        print(f"   内容改动 {cp} 页 · title {tc} · 正文 {mc} · 首页 {home} · 新增页 {new_pages}"
              f"（上限：{LIMITS['content_pages']} 页 / title {LIMITS['title']} / 首页 {LIMITS['home']}）")
        for o in over:
            print(f"   ⚠️ {o}")
        if not over:
            print("   ✅ 在冻结预算内")
    return 2 if over else 0


if __name__ == "__main__":
    sys.exit(main())
