#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""distill_queue.py — 已摄取但尚未蒸馏成卡片的来源（② 的缺口清单）

## 为什么
月度循环的「摄取」是自动的（`ingest.py` 抓网页存 `knowledge/raw/<date>/*.md`），
但「蒸馏成卡片」是人工的。若不把缺口列出来，闭环看起来是通的，实际中间一步没人做。

## 判定
- 遍历 `knowledge/raw/*/*.md`（排除 ingest-*.json 与 _index）
- 文件名形如 `host-path.md`；把它与所有卡片的 `source.url` 做规范化比对
  （去掉协议/www/尾斜杠、把 `/` 换成 `-`），命中即视为「已蒸馏」
- 未命中的列入队列

用法：python3 scripts/knowledge/distill_queue.py [--json]
退出码：0（信息性）
"""
import argparse, glob, io, json, os, re, sys
from collections import Counter

WS = "/Users/kerrychu/anari-charge-website"


def norm_url(u):
    u = re.sub(r"^https?://", "", str(u or "")).replace("www.", "")
    u = u.rstrip("/")
    return re.sub(r"[^a-zA-Z0-9]+", "-", u).strip("-").lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cards = json.load(open(os.path.join(WS, "knowledge/cards/2026-12.json"), encoding="utf-8"))["cards"]
    card_urls = {norm_url(c["source"]["url"]) for c in cards}
    rows = []
    for p in sorted(glob.glob(os.path.join(WS, "knowledge/raw/*/*.md"))):
        base = os.path.basename(p)[:-3]
        key = norm_url(base)
        distilled = any(key and (key in cu or cu in key) for cu in card_urls)
        # 2026-12-03：判断这条来源是不是「索引/导航页」——那种蒸不出卡，不该算作欠债
        try:
            body = io.open(p, encoding="utf-8").read()
        except Exception:
            body = ""
        prose = " ".join(body.split())
        nav_hits = sum(prose.count(k) for k in ("Skip to main content", "Documentation", "Blog",
                                                "Guides", "Resources", "Pricing", "Sign in", "Menu"))
        # 更严：真正能蒸的页面要有「成段的论证句」——含 100 字以上的长句
        long_sents = len([s for s in re.split(r"(?<=[.!?])\\s+", prose) if len(s) >= 100])
        # nav_hits 在长文里也会命中（页面含导航区）→ 只在正文短时才用它
        index_suspect = len(prose) < 6000 or long_sents < 5 or (nav_hits >= 10 and len(prose) < 15000)
        rows.append({"file": os.path.relpath(p, WS), "date": os.path.basename(os.path.dirname(p)),
                     "key": key, "distilled": distilled, "index_suspect": index_suspect,
                     "chars": len(prose)})
    real_pending = [r for r in rows if not r["distilled"] and not r["index_suspect"]]
    idx_skipped = [r for r in rows if not r["distilled"] and r["index_suspect"]]
    pending = real_pending
    if a.json:
        print(json.dumps({"total": len(rows), "pending": pending}, ensure_ascii=False, indent=1))
        return 0
    print(f"  已摄取 {len(rows)} 个来源 md · 已蒸馏 {len(rows)-len(real_pending)-len(idx_skipped)} · "
          f"**可蒸馏待办 {len(real_pending)}** · 索引页跳过 {len(idx_skipped)}")
    by_date = Counter(r["date"] for r in pending)
    if by_date:
        print("   待蒸馏按日期：" + " · ".join(f"{k} {v}" for k, v in sorted(by_date.items())))
    for r in pending[:10]:
        print(f"   · {r['file'].replace('knowledge/raw/','')}")
    if len(pending) > 10:
        print(f"   …另有 {len(pending)-10} 个")
    print("  说明：蒸馏是人工步骤（提炼 claim → 建卡）；本清单只为让它可见，不自动造卡。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
