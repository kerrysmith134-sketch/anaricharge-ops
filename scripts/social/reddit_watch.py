#!/usr/bin/env python3
"""reddit_watch.py — 每天一次性拉出「值得回的 Reddit 帖」候选，去掉已回过的。

为什么要有它：我们找 Reddit 帖一直是每天现场换关键词搜（12-04 那天搜了 4 次才命中一条）。
Rankhog（2026-11-22 Product Hunt）卖的就是这一步：盯关键词 + 盯 subreddit，把「买家在问」的帖子
实时捞出来。我们不需要它的自动发帖，只需要它这张候选表。

用法：
  python3 scripts/social/reddit_watch.py                       # 默认关键词与 sub
  python3 scripts/social/reddit_watch.py --queries "depot,transformer" --subs evcharging
  python3 scripts/social/reddit_watch.py --limit 20

输出：
  - 终端表格（按评论数降序，标注「已回过」）
  - 快照追加到 08-execution/social/metrics/reddit-candidates.jsonl

边界：只读搜索页，不登录、不发帖；候选表由人（或本档）决定回哪条。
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
LEDGER = os.path.join(OUT_DIR, "reddit-candidates.jsonl")
REDDIT_LOG = os.path.join(WS, "08-execution", "community", "reddit-log.jsonl")

DEFAULT_QUERIES = [
    "depot charging", "fleet charging power", "charger reliability",
    "uptime charger", "transformer upgrade", "site power capacity",
]
DEFAULT_SUBS = ["evcharging", "electricvehicles"]


def answered_threads():
    """我们已评论过的帖子（reddit-log 里的 thread_url 归一化）。"""
    out = set()
    if os.path.exists(REDDIT_LOG):
        for line in open(REDDIT_LOG, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            u = (r.get("thread_url") or "").rstrip("/")
            m = re.search(r"/comments/([a-z0-9]+)", u)
            if m:
                out.add(m.group(1))
    return out


def search(wb, sub, query):
    url = ("https://www.reddit.com/r/%s/search/?q=%s&restrict_sr=1&sort=new&t=year"
           % (sub, query.replace(" ", "%20")))
    try:
        for attempt in range(2):
            wb.nav(url, new_tab=True, group_title="ANARI-接管")
            # 等到标题里出现关键词，否则会读到上一页/整版 feed（2026-12-06 实测）
            for _ in range(14):
                time.sleep(1)
                title = ""
                try:
                    title = (wb.eval("return document.title;") or "")
                except Exception:  # noqa: BLE001
                    pass
                if query.split()[0].lower() in title.lower():
                    break
            if query.split()[0].lower() in (title or "").lower():
                break
        time.sleep(2)
        raw = wb.eval("""
         const seen=new Set(); const out=[];
         document.querySelectorAll('a[href*="/comments/"]').forEach(a=>{
           const h=a.getAttribute('href')||''; const t=(a.innerText||'').trim();
           if(t.length<15 || seen.has(h)) return;
           seen.add(h);
           const card=a.closest('shreddit-post, article, li, [data-testid="post-container"]') || a.parentElement;
           const ctx=(card?(card.innerText||'').slice(0,220).replace(/\\n/g,' | '):'');
           out.push([h,t.slice(0,140),ctx]);
         });
         return JSON.stringify(out.slice(0,12));
        """)
        return json.loads(raw or "[]")
    except Exception as e:  # noqa: BLE001
        print("  ! %s/%s 失败：%s" % (sub, query, str(e)[:60]))
        return []


def comments_of(ctx):
    m = re.search(r"(\d[\d,]*)\s*(?:条评论|comments?)", ctx or "")
    return int(m.group(1).replace(",", "")) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", default=",".join(DEFAULT_QUERIES))
    ap.add_argument("--subs", default=",".join(DEFAULT_SUBS))
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    queries = [q.strip() for q in a.queries.split(",") if q.strip()]
    subs = [s.strip().lstrip("r/") for s in a.subs.split(",") if s.strip()]
    done = answered_threads()

    wb = WB(session=os.environ.get("RD_SESSION", "p6rd"), timeout=120)
    seen, rows = set(), []
    for sub in subs:
        for q in queries:
            for href, title, ctx in search(wb, sub, q):
                m = re.search(r"/r/([^/]+)/comments/([a-z0-9]+)", href)
                if not m:
                    continue
                sid = m.group(2)
                if sid in seen:
                    continue
                seen.add(sid)
                rows.append({
                    "sub": m.group(1), "id": sid, "title": title,
                    "url": "https://www.reddit.com/r/%s/comments/%s/" % (m.group(1), sid),
                    "comments": comments_of(ctx), "query": q,
                    "answered": sid in done,
                })

    rows.sort(key=lambda r: (-(r["comments"] or 0), r["answered"]))
    rows = rows[: a.limit]

    os.makedirs(OUT_DIR, exist_ok=True)
    snap = {"date": str(dt.date.today()), "queries": queries, "subs": subs, "rows": rows}
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(snap, ensure_ascii=False) + "\n")

    if a.json:
        print(json.dumps(snap, ensure_ascii=False, indent=1))
        return 0

    print("候选 %d 条（关键词 %d × sub %d）→ %s" % (len(rows), len(queries), len(subs), LEDGER))
    for r in rows:
        flag = "已回过" if r["answered"] else "   "
        print("%s %-18s %5s 评论  %s" % (flag, "r/" + r["sub"], r["comments"] or "-", r["title"][:78]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
