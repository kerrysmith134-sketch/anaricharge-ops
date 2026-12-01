#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""weekly_distill.py — 每周「inbox → 候选卡」轻量蒸馏（不替代月度深读）

## 分层原则（见 knowledge/methods/_LAYERS.md）
- 书本 = L1 核心框架，只在月度循环处理
- 博客/论文/官方 = L2 操作补充 → **本脚本负责把 L2 候选捞出来**
- 自有数据 = L3，由 baseline.py 负责

## 它做什么
1. 读本周 `knowledge/inbox/<YYYY-Www>.json`
2. 按「我们当前的问题」打分（问题词表来自 ops/current-problems.json）
3. 输出 `knowledge/inbox/<week>-candidates.md`：每条含标题/来源/链接/**为什么相关**/**要补哪张卡的哪个字段**
4. 打印需要人工（agent）深读的 top N —— 深读后写卡，不自动生成卡

用法：
  python3 scripts/knowledge/weekly_distill.py
  python3 scripts/knowledge/weekly_distill.py --top 6
"""
import argparse, datetime as dt, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
PROB = os.path.join(WS, "ops/current-problems.json")


def week_id(d=None):
    d = d or dt.date.today()
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


DEFAULT_PROBLEMS = {
 "problems": [
  {"id":"p1","name":"提交失败率高于成功率","keywords":["form abandonment","checkout","conversion rate","submit failure","friction","form field"],
   "target_skill":"cro-inquiry"},
  {"id":"p2","name":"AI 引用只有 1 次","keywords":["AI Overview","GEO","generative engine","citation","LLM","AI search"],
   "target_skill":"geo-ai-visibility"},
  {"id":"p3","name":"位次从 17 恶化到 23","keywords":["ranking","core update","algorithm","E-E-A-T","quality","decay"],
   "target_skill":"seo-geo"},
  {"id":"p4","name":"引用域只有 4 个","keywords":["link building","backlink","digital PR","authority"],
   "target_skill":"internal-linking"},
  {"id":"p5","name":"渠道铺太散","keywords":["channel","distribution","focus","strategy"],
   "target_skill":"marketing-measurement"},
 ]
}


def load_problems():
    if os.path.exists(PROB):
        try:
            return json.load(open(PROB, encoding="utf-8"))
        except Exception:
            pass
    json.dump(DEFAULT_PROBLEMS, open(PROB, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return DEFAULT_PROBLEMS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=8)
    a = ap.parse_args()
    wid = week_id()
    inbox = os.path.join(KB, "inbox", f"{wid}.json")
    if not os.path.exists(inbox):
        print(f"  {wid} inbox 为空，先跑 weekly_ingest.py"); return 1
    data = json.load(open(inbox, encoding="utf-8"))
    probs = load_problems()["problems"]

    scored = []
    for it in data["items"]:
        blob = (it["title"] + " " + it.get("summary", "")).lower()
        hits = []
        for p in probs:
            # 短语匹配 + 词边界，避免 "submit" 命中 "Submit your proposals"
            if any(re.search(r"\b" + re.escape(k.lower()) + r"\b", blob) for k in p["keywords"]):
                hits.append(p)
        if hits:
            scored.append({"item": it, "problems": hits, "score": len(hits) + (1 if it.get("tier") == "A" else 0)})
    scored.sort(key=lambda x: -x["score"])
    top = scored[: a.top]

    lines = [f"# 本周 L2 候选（{wid}）", "",
             f"- inbox 共 {data['count']} 条，命中当前问题 {len(scored)} 条，取前 {len(top)} 条待深读",
             "- 分层：书=L1（月度处理）· 本表=L2 操作补充 · 自有数据=L3", "",
             "| # | 来源 | 标题 | 命中问题 | 要补什么 |", "|---|---|---|---|---|"]
    for i, s in enumerate(top, 1):
        it = s["item"]
        pnames = "、".join(p["name"] for p in s["problems"])
        skills = "、".join(sorted({p["target_skill"] for p in s["problems"]}))
        lines.append(f"| {i} | {it['source'][:22]} | [{it['title'][:64]}]({it['url']}) | {pnames} | `{skills}` 的 L2 补充 |")
    lines += ["", "## 深读后要产出什么（每篇最多 1 张卡）",
              "- claim：一句话可验证主张（要有数字或明确条件）",
              "- falsifier：什么情况下不成立",
              "- action：对 ANARI 的具体动作（可验收）",
              "- source.role = `tactical_supplement`，tier 按来源（官方 A / 成熟实践 B）",
              "- 若该条只是重复已知结论 → 不写卡，在 LEDGER 注明「无新增」即可"]
    out = os.path.join(KB, "inbox", f"{wid}-candidates.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[:14]))
    print(f"\n  ✅ 候选清单 {os.path.relpath(out, WS)}（{len(top)} 条待深读）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
