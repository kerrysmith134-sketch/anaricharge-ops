#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hreflang-audit.py — 全站 hreflang 一致性审计（2026-11-26）

为什么需要：2026-11-25 的 `7e57db4` 给**全站每一页**加了 hreflang 组（robots meta + alternate），
但当时没人逐页验过。hreflang 的经典错误是"单边声明"（A 指向 B，B 不指回 A）——
Google 会直接忽略整组，比不加还差。肉眼抽查 4 页发现不了这种错。

检查项（对每个 HTML 页）：
  1. 组内每个 href 必须指向**本仓库存在的页面**（否则是死 hreflang）
  2. 页面的 own URL 必须在自己的 hreflang 组里（`self-referencing` 是硬要求）
  3. 互指：组里每个目标页必须声明**同一组**（lang+href 完全一致，顺序无关）
  4. 必须有 x-default，且它指向组内成员
  5. 语言前缀自洽：`/ru/` 页必须有一个 `hreflang="ru"` 指向自己；`/es/` 同理
  6. 404 / apps/ / google*.html 排除

用法：
  python3 scripts/tools/hreflang-audit.py [--site <dir>] [--limit 20] [--json out.json]
退出码：0 无问题 / 1 有问题
"""
import argparse
import glob
import html
import json
import os
import re
import sys

HOST = "https://www.anaricharge.com"
DEFAULT_SITE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "06-site", "anari-new-site", "site")


def url_to_rel(url):
    """https://www.anaricharge.com/a/b/ -> a/b/index.html ; /a/b -> a/b.html"""
    if not url.startswith(HOST):
        return None
    p = url[len(HOST):].split("#")[0].split("?")[0]
    if not p.startswith("/"):
        return None
    p = p.lstrip("/")
    if p == "" or p.endswith("/"):
        return (p + "index.html") if p == "" or True else p
    if not re.search(r"\.[a-z0-9]+$", p, re.I):
        return p + ".html"
    return p


def page_url_for(rel):
    """rel (site-relative) -> 站点对外 URL（与 hreflang 里写的一致：无 .html、目录带尾斜杠）"""
    if rel.endswith("/index.html"):
        return HOST + "/" + rel[: -len("index.html")]
    if rel == "index.html":
        return HOST + "/"
    if rel.endswith(".html"):
        return HOST + "/" + rel[: -len(".html")]
    return HOST + "/" + rel


def parse_page(path):
    raw = open(path, encoding="utf-8", errors="ignore").read()
    alts = [(html.unescape(m.group(1)), html.unescape(m.group(2)))
            for m in re.finditer(r'<link\b[^>]*hreflang="([^"]+)"[^>]*href="([^"]+)"', raw, re.I)]
    alts += [(html.unescape(m.group(2)), html.unescape(m.group(1)))
             for m in re.finditer(r'<link\b[^>]*href="([^"]+)"[^>]*hreflang="([^"]+)"', raw, re.I)]
    # 去重（两种属性顺序可能都匹配到同一行）
    seen, uniq = set(), []
    for lang, href in alts:
        key = (lang.lower(), href)
        if key not in seen:
            seen.add(key)
            uniq.append((lang.lower(), href))
    return uniq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=DEFAULT_SITE)
    ap.add_argument("--limit", type=int, default=20, help="每类问题最多打印几条")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    site = os.path.abspath(a.site)
    if not os.path.isdir(site):
        print("❌ 站点目录不存在:", site)
        return 2

    noindex = []
    files = []
    for p in glob.glob(os.path.join(site, "**", "*.html"), recursive=True):
        if "/apps/" in p.replace(os.sep, "/") or os.path.basename(p) == "404.html":
            continue
        if os.path.basename(p).startswith("google"):
            continue
        head = open(p, encoding="utf-8", errors="ignore").read(4000)
        # noindex 页（如 /lp/ 投放页）不需要 hreflang，Google 也不看
        if re.search(r'<meta\s+name="robots"[^>]*noindex', head, re.I):
            noindex.append(os.path.relpath(p, site).replace(os.sep, "/"))
            continue
        files.append(p)
    rels = sorted(os.path.relpath(p, site).replace(os.sep, "/") for p in files)
    groups = {}
    for rel in rels:
        groups[rel] = parse_page(os.path.join(site, rel))

    problems = {"no_hreflang": [], "dead_target": [], "no_self": [], "asymmetric": [],
                "no_xdefault": [], "lang_prefix": []}
    checked = 0
    for rel in rels:
        alts = groups[rel]
        if not alts:
            problems["no_hreflang"].append(rel)
            continue
        checked += 1
        own = page_url_for(rel)
        hrefs = {h for _, h in alts}
        # 1) 死目标
        for lang, href in alts:
            target = url_to_rel(href)
            if target is None or not os.path.exists(os.path.join(site, target)):
                problems["dead_target"].append(f"{rel} [{lang}] -> {href}")
        # 2) self-referencing
        if own not in hrefs:
            problems["no_self"].append(f"{rel}（own={own}）")
        # 3) 互指
        want = {(l, h) for l, h in alts}
        for lang, href in alts:
            target = url_to_rel(href)
            if not target or target not in groups or target == rel:
                continue
            if {(l, h) for l, h in groups[target]} != want:
                problems["asymmetric"].append(f"{rel} <-> {target}")
        # 4) x-default
        xdef = [h for l, h in alts if l == "x-default"]
        if not xdef:
            problems["no_xdefault"].append(rel)
        elif not all(h in hrefs for h in xdef):
            problems["no_xdefault"].append(f"{rel}（x-default 不在组内）")
        # 5) 语言前缀自洽
        prefix = rel.split("/")[0] if rel.split("/")[0] in ("ru", "es") and "/" in rel else "en"
        if prefix in ("ru", "es") and not any(l == prefix and h == own for l, h in alts):
            problems["lang_prefix"].append(f"{rel}（缺 hreflang={prefix} 自指）")

    total_bad = sum(len(v) for k, v in problems.items() if k != "no_hreflang") + len(problems["no_hreflang"])
    print(f"审计 {len(rels)} 页（另有 {len(noindex)} 个 noindex 页跳过）："
          f"有 hreflang 组 {checked} / 无组 {len(problems['no_hreflang'])}")
    labels = {
        "no_hreflang": "完全没有 hreflang 组",
        "dead_target": "死目标（指向不存在的页）",
        "no_self": "缺 self-referencing",
        "asymmetric": "互指不一致（A 指向 B，B 组不同）",
        "no_xdefault": "缺 x-default / x-default 不在组内",
        "lang_prefix": "语言前缀不自洽（/ru/ 或 /es/ 页未自指）",
    }
    for key, label in labels.items():
        items = problems[key]
        if not items:
            continue
        print(f"\n❌ {label}：{len(items)}")
        for it in items[: a.limit]:
            print("   -", it)
        if len(items) > a.limit:
            print(f"   …还有 {len(items) - a.limit} 条")
    if a.json:
        json.dump({"checked": checked, "total_pages": len(rels), "problems": problems},
                  open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n" + ("✅ hreflang 全部一致" if total_bad == 0 else f"❌ 共 {total_bad} 处问题"))
    return 0 if total_bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
