#!/usr/bin/env python3
"""post_metrics.py — 把 LinkedIn 公司页的「每帖表现」抓成本地台账。

为什么要它：我们的分发流程是「今天有新页 → 写三条 → 发」，选的是**最新**内容，
不是**表现最好**的角度。Depost AI（2026-11-27 Product Hunt）的核心差异就在这里：
它从历史帖子的表现出发给建议，并注明参考了哪几篇。我们缺的是这张表。

数据源：公司页管理后台 → Analytics → Updates 表格（每帖一行：Impressions / Views /
Clicks / CTR / Reactions / Comments / Reposts / Engagement rate）。

用法：
  python3 scripts/social/post_metrics.py            # 抓一次，追加到台账并打印 Top 5
  python3 scripts/social/post_metrics.py --show     # 只读台账，打印最近一次快照的 Top 5

台账：08-execution/social/metrics/post-metrics.jsonl（每行一次快照：date + rows）
"""
import argparse
import json
import os
import re
import sys
import time
import datetime as dt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "browser"))
from wb import WB  # noqa: E402

WS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT_DIR = os.path.join(WS, "08-execution", "social", "metrics")
LEDGER = os.path.join(OUT_DIR, "post-metrics.jsonl")
URL = "https://www.linkedin.com/showcase/80197505/admin/analytics/updates/"
SESSION = os.environ.get("LI_SESSION", "p6li")


def num(s):
    s = (s or "").strip().replace(",", "")
    if s in ("", "-", "—"):
        return None
    try:
        return int(s)
    except ValueError:
        try:
            return float(s.rstrip("%"))
        except ValueError:
            return None


def scrape():
    wb = WB(session=SESSION, timeout=180)
    wb.nav(URL, new_tab=True, group_title="ANARI-接管")
    time.sleep(9)
    raw = wb.eval("""
     const t=document.querySelector('table');
     if(!t) return JSON.stringify({err:'no table'});
     const rows=[...t.querySelectorAll('tr')].map(tr=>
       [...tr.querySelectorAll('th,td')].map(c=>(c.innerText||'').trim().replace(/\\n/g,' ')));
     return JSON.stringify({rows});
    """)
    data = json.loads(raw or "{}")
    rows = data.get("rows") or []
    if not rows:
        return [], "no rows"
    header = rows[0]
    idx = {name: i for i, name in enumerate(header)}
    out = []
    for r in rows[1:]:
        if len(r) < 5:
            continue
        cell = r[idx.get("Post title", 0)]
        # 标题单元格末尾带 "Posted by ... <date>"；正文只留前 160 字，日期单独抽出来
        m = re.search(r"Posted by\s+(.*)$", cell)
        posted = parse_date(m.group(1)) if m else None
        title = re.split(r"\s+Posted by\s+", cell)[0].strip()
        out.append({
            "title": title[:160],
            "posted": posted,
            "impressions": num(r[idx.get("Impressions", 3)]),
            "views": num(r[idx.get("Views", 4)]),
            "clicks": num(r[idx.get("Clicks", 5)]),
            "ctr": num(r[idx.get("CTR", 6)]),
            "reactions": num(r[idx.get("Reactions", 7)]),
            "comments": num(r[idx.get("Comments", 8)]),
            "reposts": num(r[idx.get("Reposts", 9)]),
        })
    return out, "ok"


def parse_date(s):
    """从 "Kerry Chu, Dec 9, 2026" / "2026-12-09" / "12/09/2026" 里抽日期；抽不到返回 None。"""
    s = s or ""
    for pat, fmt in (
        (r"(\d{4})-(\d{2})-(\d{2})", "%Y-%m-%d"),
        (r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4})", "%b %d %Y"),
        (r"(\d{1,2})/(\d{1,2})/(\d{4})", "%m/%d/%Y"),
        (r"(\d{1,2}) (\w{3}) (\d{4})", "%d %b %Y"),
    ):
        m = re.search(pat, s)
        if m:
            try:
                return dt.datetime.strptime(m.group(0).replace(",", ""), fmt).date().isoformat()
            except ValueError:
                continue
    return None


def age_days(posted, snap_date):
    if not posted:
        return None
    return (dt.date.fromisoformat(snap_date) - dt.date.fromisoformat(posted)).days


def cohorts(rows, snap_date):
    """按「发布后几天」分桶，给每桶的曝光中位数。

    为什么要它：Analytics 只给最近 10 帖，新帖一进来老帖就滚出，混在一起取中位会把
    "样本换了一批更年轻的帖子" 误读成 "内容变差了"（2026-12-13 实测中位从 220 掉到 135）。
    """
    buckets = {"0-7d": [], "8-14d": [], "15-30d": [], "30d+": [], "unknown": []}
    for r in rows:
        if r.get("impressions") is None:
            continue
        a = age_days(r.get("posted"), snap_date)
        if a is None:
            buckets["unknown"].append(r["impressions"])
        elif a <= 7:
            buckets["0-7d"].append(r["impressions"])
        elif a <= 14:
            buckets["8-14d"].append(r["impressions"])
        elif a <= 30:
            buckets["15-30d"].append(r["impressions"])
        else:
            buckets["30d+"].append(r["impressions"])
    def med(xs):
        xs = sorted(xs)
        if not xs:
            return None
        n = len(xs)
        return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
    return {k: {"n": len(v), "median": med(v)} for k, v in buckets.items() if v}



def parse_ax_table(text):
    """从 Edge 的 accessibility tree 文本里读 Analytics 表（--edge-ax 模式）。

    为什么不走 WebBridge：LinkedIn 的正式登录态在 Edge（WebBridge 的会话 12-14 起已失效）。
    AX 表结构：AXRow / AXCell / AXStaticText(= \"…\" selection=…)。
    日期在标题单元格里，格式 MM/DD/YYYY（如 12/15/2026）。
    """
    lines = text.splitlines()
    try:
        start = next(i for i, ln in enumerate(lines) if "AXTable" in ln)
    except StopIteration:
        return []
    rows, cur, cell = [], None, None
    for ln in lines[start:]:
        if "AXRow" in ln:
            cur, cell = [], None
            rows.append(cur)
            continue
        if cur is None:
            continue
        if "AXCell" in ln:
            cell = []
            cur.append(cell)
            continue
        if cell is None:
            continue
        m = re.search(r'\s=\s"(.*)"\sselection=', ln)
        if m and "AXStaticText" in ln:
            cell.append(m.group(1))
        elif "AXLink" in ln and not cell:
            m2 = re.search(r'AXLink[^"]*"([^"]*)"', ln)
            if m2:
                cell.append(m2.group(1))
    if not rows:
        return []
    header = [(" ".join(c)).strip() for c in rows[0]]
    def col(name, default):
        for i, h in enumerate(header):
            if h.lower() == name.lower():
                return i
        return default
    i_title = col("Post title", 0)
    idx = {"impressions": col("Impressions", 3), "views": col("Views", 4),
           "clicks": col("Clicks", 5), "ctr": col("CTR", 6),
           "reactions": col("Reactions", 7), "comments": col("Comments", 8),
           "reposts": col("Reposts", 9)}
    out = []
    for r in rows[1:]:
        if len(r) < 4:
            continue
        tc = r[i_title]
        title = max(tc, key=len) if tc else ""
        posted = None
        for t in tc:
            if re.search(r"\d{1,2}/\d{1,2}/\d{4}", t):
                posted = parse_date(t)
                break
        row = {"title": title[:160], "posted": posted}
        for k, i in idx.items():
            cell = r[i] if i < len(r) else []
            row[k] = num(cell[0]) if cell else None
        out.append(row)
    return out


def store(rows):
    os.makedirs(OUT_DIR, exist_ok=True)
    snap = {"date": str(dt.date.today()), "source": URL, "rows": rows}
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(snap, ensure_ascii=False) + "\n")
    return snap


def top(rows, n=5):
    ranked = sorted([r for r in rows if r.get("impressions") is not None],
                    key=lambda r: r["impressions"], reverse=True)
    return ranked[:n]


def show(rows, n=5):
    print("%-78s %8s %7s %7s %7s" % ("post (head)", "impr", "view", "click", "react"))
    for r in top(rows, n):
        print("%-78s %8s %7s %7s %7s" % (
            r["title"][:76].replace("\n", " "),
            r.get("impressions"), r.get("views"), r.get("clicks"), r.get("reactions")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--cohorts", action="store_true", help="按发布天数分桶看曝光中位数")
    ap.add_argument("--edge-ax", metavar="FILE",
                    help="从 Edge AX 树文本读 Analytics 表（- 读 stdin）并写入台账")
    a = ap.parse_args()

    if a.show:
        if not os.path.exists(LEDGER):
            print("台账不存在，先抓一次"); return 2
        last = None
        for line in open(LEDGER, encoding="utf-8"):
            if line.strip():
                last = json.loads(line)
        if not last:
            print("台账为空"); return 2
        print("最近一次快照：%s（%d 帖）" % (last["date"], len(last["rows"])))
        show(last["rows"])
        return 0

    if a.cohorts:
        if not os.path.exists(LEDGER):
            print("台账不存在，先抓一次"); return 2
        last = None
        for line in open(LEDGER, encoding="utf-8"):
            if line.strip():
                last = json.loads(line)
        if not last:
            print("台账为空"); return 2
        print("快照 %s" % last["date"])
        for k, v in cohorts(last["rows"], last["date"]).items():
            print("  %-8s n=%-3d median impressions=%s" % (k, v["n"], v["median"]))
        return 0

    if a.edge_ax:
        text = sys.stdin.read() if a.edge_ax == "-" else open(a.edge_ax, encoding="utf-8").read()
        rows = parse_ax_table(text)
        if not rows:
            print("AX 表解析失败：没找到 AXTable/AXRow（粘贴的是不是 Analytics 页面？）"); return 3
        snap = {"date": str(dt.date.today()), "source": "edge-ax", "rows": rows}
        os.makedirs(OUT_DIR, exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(snap, ensure_ascii=False) + "\n")
        missing = sum(1 for r in rows if not r.get("posted"))
        print("已写入 %s（%s，%d 帖；posted 缺失 %d）" % (LEDGER, snap["date"], len(rows), missing))
        show(rows)
        return 0

    rows, why = scrape()
    if not rows:
        print("抓取失败：%s" % why); return 3
    snap = store(rows)
    print("已写入 %s（%s，%d 帖）" % (LEDGER, snap["date"], len(rows)))
    show(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
