#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""content_gate.py — 页面/文章发布前门禁（CLI 版，与插件工具 anari_content_gate 同规则）。

为什么单独一个 CLI：排期档位（E1 内容验收、内容主编）在无界面会话里跑，
插件工具不一定在工具表里；门禁必须在**任何**会话里都能执行，所以规则落成脚本。

检查项：
  1. 事实口径（R1/R2）：国家数必须等于 ops/claims-registry.json 登记值；禁下架产品；禁点名竞品
  2. 页面契约：title 30–60、meta 140–160、单 h1、dateModified 存在
  3. 文章：只查口径（不查页面契约）

用法：
  python3 scripts/site/content_gate.py <file...>        # 逐个检查
  python3 scripts/site/content_gate.py --changed        # 检查今天 git 变更的页面
退出码：0 全部通过 / 1 有阻断项
"""
import argparse
import html
import json
import os
import re
import subprocess
import sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPO = os.path.join(WS, "06-site", "anari-new-site")
CLAIMS = os.path.join(WS, "ops", "claims-registry.json")
RIVALS = ["ABB", "Alpitronic", "Kempower", "Tesla", "EVBox", "Delta", "Star Charge", "Tritium", "BTC Power"]


def load_registry():
    try:
        return json.load(open(CLAIMS, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"claims": []}


def check_text(text, registry):
    out = []
    approved = 22
    for c in registry.get("claims") or []:
        if c.get("id") == "C-Countries" and c.get("status") == "approved":
            approved = int(c.get("value"))
    for m in re.finditer(r"\d{2,3}\s*\+?\s*(?:countries|国)", text, re.I):
        n = int(re.sub(r"\D+$", "", m.group(0)))
        if n != approved:
            out.append(("R1", '%s → 登记口径是 %d 国（C-Countries）' % (m.group(0).strip(), approved)))
    prohibited = ["Gaia", "Vesta", "Sena"]
    for p in prohibited:
        if re.search(r"\b%s\b" % p, text):
            out.append(("product", "%s → 2026-11-08 起已下架，不得出现" % p))
    named = [r for r in RIVALS if re.search(r"\b%s\b" % r, text)]
    if named:
        out.append(("R2", "%s → 不得点名竞品" % ", ".join(named)))
    return out


# 块级元素边界（2026-11-24 E1 修复）：以前直接剥标签，表格单元格 / 段落会拼成一句话，
# 于是「Customers | 100+ | Countries served | 22」被读成「100+ Countries」→ 假 R1 违规。
BLOCK_TAGS = ("p|div|li|td|th|tr|table|thead|tbody|ul|ol|dl|dt|dd|h[1-6]|section|article|"
              "header|footer|nav|main|aside|br|figcaption|blockquote|form|label|option")


def visible_text(raw):
    """去掉 script/style/标签后的可见文本；块级边界留一个「 . 」当句读，实体解码。"""
    v = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", raw, flags=re.I)
    v = re.sub(r"</?(?:%s)\b[^>]*>" % BLOCK_TAGS, " . ", v, flags=re.I)
    v = re.sub(r"<[^>]+>", " ", v)
    return html.unescape(v)


def check_file(path, registry):
    raw = open(path, encoding="utf-8").read()
    is_html = path.endswith(".html")
    visible = visible_text(raw) if is_html else raw
    problems = check_text(visible, registry)
    stats = {"kind": "html" if is_html else "markdown", "words": len(visible.split())}
    # 404 页与 /apps/ 计算器 SPA 不参与页面契约（ci-static-checks.py 同样排除这两个）：
    # 它们不是可索引页（apps 带 noindex），没有 dateModified、也不保证单 h1。
    # 2026-11-30：apps 页首次进入 --changed 时被误报成阻断，补上排除。
    _norm = path.replace(os.sep, "/")
    _contract_skip = os.path.basename(path) == "404.html" or "/apps/" in _norm
    if is_html and not _contract_skip:
        # 长度按**渲染后**的文本算（实体解码 + 折叠空白）。以前按原始 HTML 算，
        # 「&amp;」被当成 5 个字符 → 24 个线上页被误判 title/meta 越界（2026-11-24 E1 修复）。
        t = html.unescape((re.search(r"<title>([\s\S]*?)</title>", raw, re.I) or [None, ""])[1]).strip()
        d = html.unescape((re.search(r'<meta\s+name="description"\s+content="([^"]*)"', raw, re.I) or [None, ""])[1]).strip()
        t, d = re.sub(r"\s+", " ", t), re.sub(r"\s+", " ", d)
        stats["title_chars"], stats["meta_chars"] = len(t), len(d)
        if t and not (30 <= len(t) <= 60):
            problems.append(("title", "长度 %d，契约要求 30–60" % len(t)))
        if d and not (140 <= len(d) <= 160):
            problems.append(("meta", "长度 %d，契约要求 140–160" % len(d)))
        if len(re.findall(r"<h1[\s>]", raw, re.I)) != 1:
            problems.append(("h1", "h1 数量不是 1"))
        if "dateModified" not in raw:
            problems.append(("dateModified", "缺 dateModified 声明（validate.js 第 7 条会拦）"))
    return stats, problems


def changed_files():
    try:
        r = subprocess.run(["git", "-C", REPO, "diff", "--name-only", "HEAD~1", "HEAD"],
                           capture_output=True, text=True, timeout=30)
        files = [l.strip() for l in r.stdout.splitlines() if l.strip().endswith(".html")]
    except Exception:  # noqa: BLE001
        files = []
    return [os.path.join(REPO, f) for f in files if os.path.exists(os.path.join(REPO, f))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--changed", action="store_true", help="只查最近一次提交里改动的 html")
    a = ap.parse_args()
    files = changed_files() if a.changed else a.files
    if not files:
        print("没有要检查的文件")
        return 0
    reg = load_registry()
    bad = 0
    for f in files:
        rel = os.path.relpath(f, WS)
        if not os.path.exists(f):
            print("⚠️  不存在:", rel)
            continue
        stats, problems = check_file(f, reg)
        if problems:
            bad += 1
            print("⛔ %s (%s, %d 词)" % (rel, stats["kind"], stats["words"]))
            for rule, why in problems:
                print("     [%s] %s" % (rule, why))
        else:
            print("✅ %s (%s, %d 词)" % (rel, stats["kind"], stats["words"]))
    print("\n结果：%d 个文件，%d 个阻断" % (len(files), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
