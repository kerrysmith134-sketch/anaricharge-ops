#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gsc_coverage_audit.py — 全站收录覆盖审计（GSC URL Inspection API，只读）

为什么需要：`requestIndexing` 只能解决"Google 知道但不收"，前提是先知道**哪些页 Google 根本不认识**。
2026-11-26 那份 `index-coverage-full-20261126.json` 就是这么来的；它一过期（多条已收录），
按它打请求就是浪费配额。本脚本用官方 API 一次性重算，输出与 `build_site_dashboard.py` 兼容的 JSON。

凭证：只读引用 `~/Documents/kimi/workspace/.secrets/gsc-oauth.json`（refresh_token 换 access_token，
内存态，不回写、不打印）。

用法：
  python3 scripts/tools/gsc_coverage_audit.py                 # 全量（sitemap 所有 URL）
  python3 scripts/tools/gsc_coverage_audit.py --limit 50      # 只查前 50 条
  python3 scripts/tools/gsc_coverage_audit.py --urls a b c    # 指定 URL
输出：
  08-execution/tech/index-coverage-full-<YYYYMMDD>.json
退出码：0 有结果 / 2 凭证或网络失败
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import sys
import urllib.request

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SECRETS = "/Users/kerrychu/Documents/kimi/workspace/.secrets/gsc-oauth.json"
SITE = "sc-domain:anaricharge.com"
API = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
OUT_DIR = os.path.join(WS, "08-execution", "tech")


def access_token():
    d = json.load(open(SECRETS, encoding="utf-8"))
    body = json.dumps({
        "client_id": d["client_id"], "client_secret": d["client_secret"],
        "refresh_token": d["refresh_token"], "grant_type": "refresh_token",
    }).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["access_token"]


def inspect(url, at, retries=3):
    body = json.dumps({"inspectionUrl": url, "siteUrl": SITE, "languageCode": "en-US"}).encode()
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(API, data=body, headers={
                "Authorization": "Bearer " + at, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
            res = (d.get("inspectionResult") or {}).get("indexStatusResult") or {}
            return {
                "url": url,
                "verdict": res.get("verdict"),
                "coverage": res.get("coverageState"),
                "robots": res.get("robotsTxtState"),
                "indexingState": res.get("indexingState"),
                "lastCrawl": res.get("lastCrawlTime"),
                "googleCanonical": res.get("googleCanonical"),
                "userCanonical": res.get("userCanonical"),
            }
        except urllib.error.HTTPError as e:
            last = "HTTP %s" % e.code
            if e.code in (429, 500, 503):
                import time
                time.sleep(1.5 * (i + 1))
                continue
            break
        except Exception as e:  # noqa: BLE001
            last = "%s: %s" % (type(e).__name__, str(e)[:120])
    return {"url": url, "error": last}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--urls", nargs="*", default=None)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    today = datetime.date.today().isoformat()
    out = a.out or os.path.join(OUT_DIR, "index-coverage-full-%s.json" % today.replace("-", ""))

    if a.urls:
        urls = a.urls
    else:
        sm = os.path.join(WS, "06-site", "anari-new-site", "site", "sitemap.xml")
        import re
        xml = open(sm, encoding="utf-8").read()
        urls = [m.strip() for m in re.findall(r"<loc>([^<]+)</loc>", xml)]
    if a.limit:
        urls = urls[: a.limit]

    try:
        at = access_token()
    except Exception as e:  # noqa: BLE001
        print("❌ 取不到 access_token：%s" % str(e)[:160])
        return 2

    results, errors = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(lambda u: inspect(u, at), urls):
            (errors if r.get("error") else results).append(r)

    # 与 build_site_dashboard.py 兼容的字段
    from collections import Counter
    state = Counter((r.get("coverage") or "unknown") for r in results)
    verdict = Counter((r.get("verdict") or "unknown") for r in results)
    unknown = [r["url"] for r in results
               if (r.get("coverage") or "").lower().startswith("url is unknown")]
    excluded = [r["url"] for r in results
                if (r.get("verdict") or "").upper() == "NEUTRAL"
                or "excluded" in (r.get("coverage") or "").lower()
                or "noindex" in (r.get("coverage") or "").lower()]

    doc = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "site": SITE,
        "sitemap_urls": len(urls),
        "inspected": len(results),
        "scope": "full",
        "summary": {"by_coverage": dict(state), "by_verdict": dict(verdict),
                    "unknown_to_google": len(unknown), "excluded": len(excluded)},
        "unknown": unknown,
        "excluded": excluded,
        "errors": errors,
        "results": results,
    }
    json.dump(doc, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("审计 %d 条（成功 %d / 失败 %d）→ %s" % (len(urls), len(results), len(errors), out))
    for k, v in state.most_common():
        print("  %-45s %d" % (k, v))
    if unknown:
        print("⚠️ unknown to Google：%d 条" % len(unknown))
    return 0


if __name__ == "__main__":
    sys.exit(main())
