#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_live_check.py — 队列页面「线上标题」核对

## 为什么（执行链完整性）
12-13 改的是 title。如果某页实际没部署成功（或缓存未刷新），
12-28 的判定会把它算成「没变化」→ 误判补丁无效。
`deploy-sync-check` 只看站点整体指纹，不看**每个页面的标题**。

## 用法
  python3 scripts/knowledge/cohort_live_check.py            # 核对 14 页
  python3 scripts/knowledge/cohort_live_check.py --expect new   # 期望已是新标题（执行后）
  python3 scripts/knowledge/cohort_live_check.py --expect old   # 期望仍是旧标题（执行前）

退出码：0 = 全部符合期望 / 1 = 有不符合
"""
import argparse, json, re, subprocess, sys, time

WS = "/Users/kerrychu/anari-charge-website"
COHORT = WS + "/knowledge/cohorts/2026-12.json"
BASE = "https://www.anaricharge.com"


def live_html(path, attempts=3):
    url = BASE + ("" if path == "/" else path)
    for attempt in range(attempts):
        r = subprocess.run(["curl", "-s", "-m", "25", "-L", url], capture_output=True, text=True)
        if (r.stdout or "").strip():
            return r.stdout
        time.sleep(2)
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--expect", choices=["old", "new"], default="new")
    a = ap.parse_args()
    c = json.load(open(COHORT, encoding="utf-8"))
    # 2026-12-04：排除页不计入线上标题核对（它们已被第三方改过）
    pages = [p for p in c["pages"] if p.get("patch") and not p.get("excluded")]
    ok, bad, missing = 0, [], []
    for p in pages:
        html = live_html(p["url"])
        if not html:
            missing.append(p["url"]); continue
        m = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
        title = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
        # 2026-12-13 修：队列 JSON 字段已改名为 new_title/old_title；旧代码读 patch["title"] 恒为空 →
        # --expect new 恒报「都不匹配」（假失败，会挡住执行后的验收）。
        _pt = p["patch"]
        old = (_pt.get("old_title") or _pt.get("title") or "").strip()
        new = (_pt.get("new_title") or _pt.get("title") or "").strip()
        want, other = (old, new) if a.expect == "old" else (new, old)
        # 比较时容忍实体/大小写差异
        def norm(s):
            return re.sub(r"\s+", " ", (s or "")).replace("&amp;", "&").strip().lower()
        if want and norm(want) in norm(title):
            ok += 1
        elif other and norm(other) in norm(title):
            bad.append((p["url"], "仍是另一版", title[:60]))
        else:
            bad.append((p["url"], "都不匹配", title[:60]))
    print(f"  核对 {len(pages)} 页 · 期望={a.expect} · 符合 {ok}")
    if missing:
        print(f"  ⚠️ 抓取失败 {len(missing)}：{missing[:3]}")
    if bad:
        print(f"  ❌ 不符合 {len(bad)}：")
        for u, why, t in bad[:14]:
            print(f"   {u:<46} {why} · {t}")
        return 1
    print("  ✅ 全部符合期望")
    return 0


if __name__ == "__main__":
    sys.exit(main())
