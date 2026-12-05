#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""internal_link_preview.py — 内链实验：为每条编辑找「可插入位置」并出预览（不改站）

## 为什么
v4 实验要对 20 个页面各加 1 条指向 `/cost/30-kw` 的内链。如果临场找位置，
容易插到不合适的地方（列表里、表格里、导航里），或破坏 HTML。

本脚本只做**建议**：对每个源页找出第一个「含 cost/price/kW 的正文段落」，
给出该段落的原文（≤200 字）与建议锚文本，写成 markdown 预览。
**不写任何站点文件**（站点也仍在冻结期）。

用法：python3 scripts/knowledge/internal_link_preview.py
"""
import html, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site/site")
PLAN = os.path.join(WS, "knowledge/experiments/internal-links-edits.json")
OUT = os.path.join(WS, "knowledge/experiments/internal-links-preview.md")


def page_path(url):
    p = url.strip("/")
    p = os.path.join(SITE, p)
    return p + ".html"


NAV = ("Turnkey Solutions", "Skip to content", "Related reading", "On this page",
       "Frequently asked", "Cookie", "Subscribe")


def find_para(t):
    """找正文段落：跳过导航/页脚样板，优先含 cost|price + kW 的段落。"""
    best, best_score = None, -1
    for m in re.finditer(r"<p[^>]*>(.*?)</p>", t, re.S):
        txt = html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))
        txt = " ".join(txt.split())
        if len(txt) < 100 or any(n in txt for n in NAV):
            continue
        score = 0
        if re.search(r"(?i)\bcost|price\b", txt):
            score += 3
        if re.search(r"\d+\s?kW", txt):
            score += 2
        if re.search(r"[$€£]\s?\d", txt):
            score += 2
        if score > best_score:
            best, best_score = txt, score
    return best[:220] if best else None


def main():
    plan = json.load(open(PLAN, encoding="utf-8"))
    lines = ["# 内链实验编辑预览（不改站，仅供执行时参考）\n",
             f"目标页：`{plan['intervention_page']}` · 计划加链 {len(plan['edits'])} 条 · "
             f"入链 {plan['target_inbound_before']} → ≥{plan['target_inbound_after']}\n",
             "| # | 源页 | 建议锚文本 | 可插入段落（前 160 字） |",
             "|---|---|---|---|"]
    miss = 0
    for i, e in enumerate(plan["edits"], 1):
        p = page_path(e["page"])
        if not os.path.exists(p):
            lines.append(f"| {i} | `{e['page']}` | {e['anchor']} | **文件不存在** |")
            miss += 1
            continue
        t = open(p, encoding="utf-8").read()
        if plan["intervention_page"] in t:
            lines.append(f"| {i} | `{e['page']}` | {e['anchor']} | （已含目标链接，跳过）|")
            continue
        para = find_para(t) or "（未找到合适段落 → 需人工定位置）"
        lines.append(f"| {i} | `{e['page']}` | {e['anchor']} | {para[:160].replace('|', '/')} |")
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"  已写 {OUT}")
    print(f"  条目 {len(plan['edits'])} · 缺文件 {miss} · 已有链接的会自动跳过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
