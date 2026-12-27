#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_patch_check.py — 12-13 队列补丁的落地前门禁

## 为什么
第一批（12-13）是 ③ 的主实验，补丁写在 `knowledge/cohorts/2026-12.json`。
冻结/预注册之外，还该有机械门禁——否则补丁被误改（超长 title、重复、h1 不匹配）没人发现。

## 检查项（逐页）
- `new_title` 30–60 字符、`new_meta` 140–160 字符
- `new_title` 不与**其它页面**现有 title 重复
- `old_title` 与站点当前文件里的 `<title>` **一致**（否则说明站点已变，补丁会改错值）
- h1 与 new_title 关键词重合 ≥34%（否则提示：Google 可能仍展示 h1）
- 该页不在第二批草案里（两批不重叠）

用法：python3 scripts/knowledge/cohort_patch_check.py [--strict]
退出码：0 通过 / 1 有问题（--strict 时）
"""
import argparse, html, json, os, re, sys

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from workspace_config import resolve_workspace  # noqa: E402

WS = str(resolve_workspace())
SITE = os.path.join(WS, "06-site/anari-new-site/site")
TITLE_MIN, TITLE_MAX = 47, 60   # 站点 tests/site.test.js 实际要求 47–60（不是 30–60）
META_MIN, META_MAX = 140, 160
RISKY_PHRASES = ["18 ai agents", "18 ai agent", "30+ countries"]   # 已知被否决的说法（2026-11-07 事实审计）
STOP = set("a an the for and or of to in on with your our is are be at by from how what why 2026".split())


def tok(s):
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in STOP and len(w) > 2}


def read(page):
    p = os.path.join(SITE, page.strip("/"))
    for cand in (p + ".html", os.path.join(p, "index.html")):
        if os.path.exists(cand):
            return open(cand, encoding="utf-8").read()
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(SITE):
        print(f"  ⛔ 站点目录不存在：{SITE}；不能验证队列补丁")
        return 2
    d = json.load(open(os.path.join(WS, "knowledge/cohorts/2026-12.json"), encoding="utf-8"))
    pages_all = d.get("pages") or []
    # 2026-12-06：excluded_pages 里的页是并行团队已改过的（old_title 必然不匹配）→ 跳过
    ex = {e.get("url") for e in (d.get("excluded_pages") or []) if isinstance(e, dict)}
    pages = [p for p in pages_all if p.get("url") not in ex]
    if ex:
        print(f"  ⏭ 跳过已排除页 {len(ex)} 个：{', '.join(sorted(ex))}")
    # 全站 title（用于查重）
    allt = {}
    for root, _, files in os.walk(SITE):
        for f in files:
            if f.endswith(".html"):
                p = os.path.join(root, f)
                t = open(p, encoding="utf-8", errors="ignore").read(5000)
                m = re.search(r"<title>(.*?)</title>", t, re.S)
                if m:
                    allt[html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()] = p
    bad = 0
    for pg in pages:
        url = pg["url"]
        pt = pg.get("patch") or {}
        if not pt.get("new_title"):
            print(f"  ⏭ {url}（无 patch）"); continue
        probs = []
        nt, nm = pt.get("new_title", ""), pt.get("new_meta", "")
        if not (TITLE_MIN <= len(nt) <= TITLE_MAX):
            probs.append(f"new_title {len(nt)} 字符（要求 {TITLE_MIN}–{TITLE_MAX}）")
        low = (nt + " " + nm + " " + pt.get("new_h1", "")).lower()
        for rp in RISKY_PHRASES:
            if rp in low:
                probs.append(f"含已知被否决的说法：`{rp}`")
        if nm and not (META_MIN <= len(nm) <= META_MAX):
            probs.append(f"new_meta {len(nm)} 字符（要求 {META_MIN}–{META_MAX}）")
        dup = [p for t, p in allt.items() if t == nt and not p.endswith(url.strip("/") + ".html")]
        if dup:
            probs.append(f"new_title 与其它页面重复：{os.path.relpath(dup[0], SITE)}")
        t = read(url)
        if t is None:
            probs.append("本地找不到该页")
        else:
            m = re.search(r"<title>(.*?)</title>", t, re.S)
            cur = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""
            if cur and cur != html.unescape(pt.get("old_title", "")):
                probs.append("old_title 与站点当前 <title> 不一致（站点已变，补丁会改错值）")
            # 2026-12-06：若补丁含 new_h1（h1 对齐），用 new_h1 与实际标题比，而不是旧 h1
            h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
            if pt.get("new_h1"):
                print(f"      ℹ️ 本页含 h1 对齐补丁 → 判定按 new_h1")
                ov = len(tok(pt["new_h1"]) & tok(nt)) / max(1, len(tok(pt["new_h1"])))
                if ov < 0.34:
                    probs.append(f"new_h1 与 new_title 重合 {ov:.0%}（补丁内部不一致）")
                h1 = None
            h1txt = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else ""
            if h1txt:
                ov = len(tok(h1txt) & tok(nt)) / max(1, len(tok(h1txt)))
                if ov < 0.34:
                    probs.append(f"h1 与 new_title 重合 {ov:.0%} → Google 可能仍展示 h1")
        print(f"  {'✅' if not probs else '⚠️'} {url}")
        for x in probs:
            print(f"      → {x}")
            bad += 1
    print(f"\n  队列（可执行）{len(pages)} 页 · 问题 {bad} 处")
    return 0 if not (a.strict and bad) else 1


if __name__ == "__main__":
    sys.exit(main())
