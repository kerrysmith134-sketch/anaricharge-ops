#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""internal_link_audit.py — 站内链接图审计（P3 内链轮的可复跑工具）

## 为什么
之前每轮内链审计的爬虫都写在 /tmp 里、轮次结束即丢，下周重新写一遍。
2026-12-16 起固化到运营仓 `scripts/tools/`，每周直接跑。

## 输出（--json-out 落盘，默认不写）
- 孤儿页 / 仅 1 个来源 / 不可达 / 深度 >3
- 断链（逐条核实是否非 HTML 资产）
- 入链（全部来源数 + 正文区来源数，按 header/main/footer/nav 分区）
- 锚文本分布（每个目标的锚文本 → 次数；全站锚文本频次）
- 2026-12 三项检查：假链接（非 <a href>）、通用锚文本、内链 nofollow
- 深度 BFS（从 `/` 出发）

## 用法
  python3 scripts/tools/internal_link_audit.py                 # 摘要
  python3 scripts/tools/internal_link_audit.py --top 20        # 多打印几条
  python3 scripts/tools/internal_link_audit.py --json-out /tmp/ilg.json
"""
import argparse, collections, json, os, re, sys
from urllib.parse import urlsplit

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_SITE = os.path.join(WS, "06-site", "anari-new-site", "site")

A_RE = re.compile(r'<a\b([^>]*)>([\s\S]*?)</a>', re.I)
HREF = re.compile(r'href\s*=\s*"([^"]*)"', re.I)
HREF2 = re.compile(r"href\s*=\s*'([^']*)'", re.I)
REL = re.compile(r'rel\s*=\s*"([^"]*)"', re.I)
NAV = re.compile(r'<nav\b[^>]*>[\s\S]*?</nav>', re.I)
TAG = re.compile(r'<[^>]+>')
H1 = re.compile(r'<h1\b', re.I)
ROB = re.compile(r'<meta\s+name="robots"[^>]*content="([^"]*)"', re.I)
FAKE = re.compile(r'<(button|span|div|li)\b[^>]*(data-href|data-url|onclick\s*=\s*"[^"]*(location|window\.open))', re.I)
GENERIC = {"click here", "here", "read more", "learn more", "more", "see more", "details", "this page", "click",
           "了解更多", "点这里", "阅读更多", "详情", "ver más", "leer más", "подробнее"}


def walk(site):
    out = []
    for d, _x, fs in os.walk(site):
        for f in fs:
            if f.endswith(".html"):
                out.append(os.path.join(d, f))
    return sorted(out)


def rel_of(p, site):
    return "/" + os.path.relpath(p, site).replace(os.sep, "/")


def url_of(r):
    if r == "/index.html":
        return "/"
    if r.endswith("/index.html"):
        return r[:-len("index.html")]
    return r[:-len(".html")] if r.endswith(".html") else r


def resolve(h, base):
    h = h.strip()
    if not h or h.startswith(("mailto:", "tel:", "javascript:", "data:", "#")):
        return None
    sp = urlsplit(h)
    if sp.scheme in ("http", "https"):
        if sp.netloc.lower() not in ("www.anaricharge.com", "anaricharge.com"):
            return None
        path = sp.path or "/"
    elif sp.scheme:
        return None
    else:
        path = sp.path
        if not path:
            return None
        if not path.startswith("/"):
            bd = base if base.endswith("/") else base.rsplit("/", 1)[0] + "/"
            path = os.path.normpath(bd + path)
        path = "/" + path.lstrip("/")
    while "//" in path:
        path = path.replace("//", "/")
    return path or "/"


def region(html, s, e):
    ms, me = html.find("<main"), html.find("</main>")
    if ms == -1:
        ms = 10 ** 9
    if me == -1:
        me = 10 ** 9
    if e <= ms:
        return "template"
    if s >= me:
        return "footer"
    for m in NAV.finditer(html):
        if m.start() <= s < m.end():
            return "nav"
    return "body"


def audit(site):
    files = walk(site)
    pages = {url_of(rel_of(p, site)): p for p in files}
    sf = {rel_of(p, site) for p in files}
    edges, broken, assets, fake, generic, nf = [], [], [], [], [], []
    meta = {}
    for u, p in pages.items():
        html = open(p, encoding="utf-8", errors="replace").read()
        rb = ROB.search(html)
        meta[u] = {"noindex": bool(rb and "noindex" in rb.group(1).lower()), "h1": len(H1.findall(html))}
        for m in FAKE.finditer(html):
            head = html[m.start():html.find(">", m.start())]
            if "href" in head:
                continue
            fake.append({"src": u, "tag": m.group(1).lower()})
        for m in A_RE.finditer(html):
            at = m.group(1)
            hm = HREF.search(at) or HREF2.search(at)
            if not hm:
                continue
            t = resolve(hm.group(1), u)
            if t is None:
                continue
            rg = region(html, m.start(), m.end())
            cand = None
            if t == "/":
                cand = "/index.html"
            elif t in pages:
                cand = rel_of(pages[t], site)
            else:
                for c in (t + ".html", t.rstrip("/") + "/index.html"):
                    if c in sf:
                        cand = c
                        break
                if cand is None and os.path.isfile(os.path.join(site, t.lstrip("/"))):
                    assets.append({"src": u, "href": hm.group(1)})
                    continue
            if cand is None:
                broken.append({"src": u, "href": hm.group(1), "region": rg})
                continue
            a = re.sub(r"\s+", " ", TAG.sub(" ", m.group(2))).strip()[:120]
            edges.append({"src": u, "dst": url_of(cand), "region": rg, "anchor": a})
            rl = REL.search(at)
            if rl and re.search(r"nofollow|sponsored", rl.group(1), re.I):
                nf.append({"src": u, "dst": url_of(cand)})
            if rg == "body" and a.lower() in GENERIC:
                generic.append({"src": u, "dst": url_of(cand), "anchor": a})

    inbound = collections.defaultdict(set)
    body_in = collections.Counter()
    ba = collections.defaultdict(collections.Counter)
    for e in edges:
        inbound[e["dst"]].add(e["src"])
        if e["region"] == "body":
            body_in[e["dst"]] += 1
            ba[e["dst"]][e["anchor"]] += 1

    adj = collections.defaultdict(set)
    for e in edges:
        adj[e["src"]].add(e["dst"])
    dep = {"/": 0}
    q = collections.deque(["/"])
    while q:
        x = q.popleft()
        for v in adj[x]:
            if v not in dep:
                dep[v] = dep[x] + 1
                q.append(v)

    sm_path = os.path.join(site, "sitemap.xml")
    sm = set()
    if os.path.exists(sm_path):
        for x in re.findall(r"<loc>([^<]+)</loc>", open(sm_path, encoding="utf-8", errors="replace").read()):
            u = urlsplit(x).path or "/"
            sm.add(u.rstrip("/") if u != "/" else "/")

    return {
        "site": site, "pages": len(pages), "edges": len(edges), "sitemap": len(sm),
        "regions": {r: sum(1 for e in edges if e["region"] == r) for r in ("template", "nav", "body", "footer")},
        "orphans": [{"url": u, "noindex": meta[u]["noindex"], "in_sitemap": u in sm} for u in sorted(pages) if not inbound.get(u)],
        "one_inbound": [{"url": u, "noindex": meta[u]["noindex"], "in_sitemap": u in sm, "from": sorted(inbound[u])}
                        for u in sorted(pages) if len(inbound.get(u, ())) == 1],
        "unreachable": sorted([u for u in pages if u not in dep]),
        "depth_gt3": [{"url": u, "depth": dep[u]} for u in pages if dep.get(u, 0) > 3],
        "depth_dist": dict(collections.Counter(dep.get(u, -1) for u in pages)),
        "broken": broken, "assets": assets, "fake": fake, "generic": generic, "nofollow_internal": nf,
        "inbound": {u: {"sources": len(inbound[u]), "body": body_in[u]} for u in pages},
        "body_anchor_by_target": {t: dict(c) for t, c in ba.items()},
        "anchors_all": dict(collections.Counter(e["anchor"] for e in edges)),
        "meta": meta, "edges_out": edges,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=DEFAULT_SITE)
    ap.add_argument("--json-out")
    ap.add_argument("--top", type=int, default=10)
    a = ap.parse_args()
    r = audit(a.site)
    if a.json_out:
        json.dump(r, open(a.json_out, "w"), ensure_ascii=False, indent=1)
        print(f"json → {a.json_out}")
    print(f"pages {r['pages']} | edges {r['edges']} | sitemap {r['sitemap']} | {r['regions']}")
    print(f"orphans {len(r['orphans'])} | one-inbound {len(r['one_inbound'])} | depth>3 {len(r['depth_gt3'])} | unreachable {len(r['unreachable'])}")
    print(f"broken {len(r['broken'])} | assets {len(r['assets'])} | fake {len(r['fake'])} | generic {len(r['generic'])} | nofollow {len(r['nofollow_internal'])}")
    print("depth:", dict(sorted(r["depth_dist"].items(), key=lambda x: str(x[0]))))
    for o in r["orphans"][:a.top]:
        print(f"  ORPHAN {o['url']:<44} noindex={o['noindex']} sitemap={o['in_sitemap']}")
    for o in r["one_inbound"][:a.top]:
        print(f"  1-IN   {o['url']:<44} noindex={o['noindex']} sitemap={o['in_sitemap']}")
    hot = sorted(((t, a_, n) for t, c in r["body_anchor_by_target"].items() for a_, n in c.items() if n >= 3),
                 key=lambda x: -x[2])[:a.top]
    if hot:
        print("body anchor >=3 (top):")
        for t, a_, n in hot:
            print(f"  {n:3d}x {a_[:50]!r} -> {t}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
