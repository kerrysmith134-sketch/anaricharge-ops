#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ingest.py — 权威来源抓取（月度循环第一步）

## 设计原则
- **只抓 A/B 级来源**（C 级只用于发现线索，不抓正文）
- 原始内容按 **内容哈希去重**，同一篇文章永不重复入库
- 每篇存元数据：URL / 发布方 / 抓取时间 / 内容哈希 / 字数 —— 没有元数据的材料不允许进入蒸馏
- 抓取失败如实记录（HTTP 码/超时），不伪造内容

## 用法
  python3 scripts/knowledge/ingest.py --domain seo_geo --limit 3
  python3 scripts/knowledge/ingest.py --all --limit 2
  python3 scripts/knowledge/ingest.py --list          # 只看会抓什么
产物：knowledge/raw/<YYYY-MM-DD>/<slug>.md + ingest-<date>.json
"""
import argparse, hashlib, json, os, re, subprocess, sys, datetime as dt

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
SRC = os.path.join(KB, "sources.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def load_sources():
    return json.load(open(SRC, encoding="utf-8"))


def slug(url):
    s = re.sub(r"https?://", "", url)
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s[:80]


def fetch(url, timeout=30):
    """用 curl 抓正文；**同时取 HTTP 状态码**（curl -w）。

    2026-12-01 修：原先把 curl 的退出码(0=ok)当成 HTTP 状态，导致 0 被判成失败、0 篇入库。
    """
    try:
        r = subprocess.run(["curl", "-sL", "-m", str(timeout), "-A", UA,
                            "-H", "Accept-Language: en-US,en;q=0.9",
                            "-w", "\n__HTTP__%{http_code}", url],
                           capture_output=True, text=True, timeout=timeout + 10)
        out = r.stdout or ""
        if "__HTTP__" in out:
            body, _, code = out.rpartition("__HTTP__")
            try:
                code = int(code.strip())
            except ValueError:
                code = 0
        else:
            body, code = out, 0
        return code, body
    except Exception as e:
        return 599, f"<fetch-error {e}>"


def to_text(html):
    t = re.sub(r"<script[\s\S]*?</script>", " ", html or "")
    t = re.sub(r"<style[\s\S]*?</style>", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"&nbsp;?", " ", t)
    return " ".join(t.split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--limit", type=int, default=2, help="每个来源最多抓几篇（当前抓首页/索引页）")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    src = load_sources()
    domains = src["domains"]
    targets = []
    for dname, dv in domains.items():
        if not (a.all or a.domain is None or a.domain == dname):
            continue
        for tier in ("A", "B"):
            for s in dv.get(tier, []):
                targets.append({"domain": dname, "tier": tier, "name": s["name"], "url": s["url"]})
    for p in src.get("papers", []):
        if a.all or a.domain in (None, "papers"):
            targets.append({"domain": "papers", "tier": "A", "name": p["name"], "url": p["url"]})

    if a.list:
        for t in targets:
            print(f"  [{t['tier']}] {t['domain']:<18} {t['name'][:44]:46s} {t['url'][:60]}")
        print(f"  合计 {len(targets)} 个来源")
        return 0

    today = dt.date.today().isoformat()
    outdir = os.path.join(KB, "raw", today)
    os.makedirs(outdir, exist_ok=True)
    seen = set()
    # 已有内容哈希（跨日期去重）
    for root, _, files in os.walk(os.path.join(KB, "raw")):
        for f in files:
            if f.endswith(".json") and f.startswith("ingest-"):
                try:
                    for rec in json.load(open(os.path.join(root, f), encoding="utf-8")):
                        # 只有真正入库成功的才算「已见过」，否则失败记录会把重试判成 dup
                        if rec.get("status") == "ok" and not rec.get("dup"):
                            seen.add(rec.get("content_hash"))
                except Exception:
                    pass

    records = []
    for t in targets:
        code, body = fetch(t["url"])
        text = to_text(body)
        h = hashlib.sha256(text.encode()).hexdigest()[:16]
        rec = {"domain": t["domain"], "tier": t["tier"], "name": t["name"], "url": t["url"],
               "http": code, "chars": len(text), "content_hash": h,
               "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "status": "ok" if code == 200 and len(text) > 500 else "failed",
               "dup": h in seen}
        if rec["status"] == "ok" and not rec["dup"]:
            p = os.path.join(outdir, slug(t["url"]) + ".md")
            open(p, "w", encoding="utf-8").write(
                f"# {t['name']}\n\n- url: {t['url']}\n- domain: {t['domain']}\n- tier: {t['tier']}\n"
                f"- fetched_at: {rec['fetched_at']}\n- chars: {rec['chars']}\n- content_hash: {h}\n\n"
                f"---\n\n{text[:120000]}\n")
            rec["path"] = p.replace(WS + "/", "")
            seen.add(h)
        records.append(rec)
        print(f"  {rec['status']:<7} {code}  {rec['chars']:>7} 字  {t['domain']:<18} {t['name'][:40]}"
              + ("  (dup)" if rec["dup"] else ""))

    meta = os.path.join(outdir, f"ingest-{today}.json")
    json.dump(records, open(meta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ok = sum(1 for r in records if r["status"] == "ok" and not r["dup"])
    dup = sum(1 for r in records if r["dup"])
    bad = sum(1 for r in records if r["status"] != "ok")
    print(f"\n  ✅ 新入库 {ok} 篇 · 重复跳过 {dup} · 抓取失败 {bad} · 清单 {meta.replace(WS+'/','')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
