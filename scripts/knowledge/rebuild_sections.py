#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rebuild_sections.py — 以卡片库为准，确定性地重建技能里的知识索引

## 为什么需要
前几轮靠「读 SKILL.md 再改写」，一旦格式变化（全文块 ↔ 紧凑索引）解析就会漏 id，
导致 applied.json 与真实内容漂移（实测：104 → 82 卡绑定）。

本脚本反过来做：**以卡片库为唯一事实源**，按 skill_target 解析到 team/legacy，
然后重写每个技能的索引段。幂等、可重复、不怕格式变化。

用法：
  python3 scripts/knowledge/rebuild_sections.py --dry
  python3 scripts/knowledge/rebuild_sections.py
"""
import io, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
TEAM, LEGACY = ".agents/skills", "02-skills"
KNOW_HDR = re.compile(r"^## (\d{4}-\d{2}) 知识更新.*$", re.M)


def _strip_knowledge(t):
    """去掉所有月份的「## YYYY-MM 知识更新」段，保留其余正文（含方法论索引）。"""
    out, pos = [], 0
    while True:
        m = KNOW_HDR.search(t, pos)
        if not m:
            out.append(t[pos:])
            break
        out.append(t[pos:m.start()])
        nxt = re.search(r"^## ", t[m.end():], re.M)
        pos = m.end() + (nxt.start() if nxt else len(t) - m.end())
    return "".join(out)


def _section(month, cs):
    keep_n = min(3, len(cs))
    lines = [f"## {month} 知识更新（索引，全文见 knowledge/cards/{month}.json）", ""]
    for c in cs[:keep_n]:
        act = re.sub(r"\s+", " ", str(c.get("action", ""))).strip()[:100]
        _q = str(c.get("source_quality") or "ok")
        _tag = ""
        if not _q.startswith("ok"):
            if "page-mismatch" in _q: _tag = "〔来源与主张不符·别当证据〕"
            elif "dead" in _q: _tag = "〔链接失效〕"
            elif "blocked" in _q: _tag = "〔来源无法核对〕"
            elif _q.startswith("partial"): _tag = "〔弱支持〕"
            else: _tag = "〔书本层/聚合源·按框架用〕"
        lines.append(f"- **{c['id']}**{_tag}：{act}")
    rest = cs[keep_n:]
    if rest:
        lines.append("- 其余：" + " / ".join(f"**{c['id']}**" for c in rest))
    return "\n".join(lines)


def resolve(name):
    """团队库优先；团队库没有才落遗留库"""
    if os.path.isdir(os.path.join(WS, TEAM, name)):
        return TEAM, "team"
    if os.path.isdir(os.path.join(WS, LEGACY, name)):
        return LEGACY, "legacy"
    return None, None


def main():
    dry = "--dry" in sys.argv
    cdir = os.path.join(KB, "cards")
    months = sorted(f[:-5] for f in os.listdir(cdir)
                    if f.endswith(".json") and re.match(r"^\d{4}-\d{2}$", f[:-5]))
    by_skill = {}
    for month in months:
        cards = json.load(open(os.path.join(cdir, month + ".json"), encoding="utf-8")).get("cards", [])
        for c in cards:
            tg = c["skill_target"] if isinstance(c["skill_target"], list) else [c["skill_target"]]
            for s in tg:
                root, rn = resolve(s)
                if not root:
                    continue
                by_skill.setdefault((rn, s), {}).setdefault(month, []).append(c)

    applied, changed = {}, 0
    # 2026-12-02 加：技能段按来源可信度排序，让可验证的卡排前面。
    # 原按 JSON 顺序，press-release 前 3 条恰好都是弱来源卡（读者先看到最不可靠的）。
    def _rank(c):
        q = str(c.get("source_quality") or "ok")
        q_rank = 0 if q.startswith("ok") else (2 if ("page-mismatch" in q or "dead" in q) else 1)
        tier_rank = {"A": 0, "B": 1, "C": 2}.get(c["source"].get("tier"), 3)
        # 2026-12-03：同质量同 tier 内**新的排前面**——否则当月新学的卡永远进不了前三，
        # 读者只看到旧卡，学习闭环等于没生效。
        added = str(c.get("added_at") or "")
        return (q_rank, tier_rank, tuple(-ord(ch) for ch in added), str(c["id"]))
    for (rn, name), month_map in sorted(by_skill.items()):
        root = TEAM if rn == "team" else LEGACY
        p = os.path.join(WS, root, name, "SKILL.md")
        if not os.path.exists(p):
            continue
        t = io.open(p, encoding="utf-8").read()
        # 1) 去掉所有月份的知识段（含旧格式卡片块），得到纯净正文
        stripped = _strip_knowledge(t)
        # 2) 抽出「方法论索引」段（原样保留，固定放最后）
        m_method = re.search(r"^## 方法论索引[\s\S]*$", stripped, re.M)
        method_block = m_method.group(0).rstrip() if m_method else ""
        base = (stripped[:m_method.start()] if m_method else stripped).rstrip()
        # 3) 按月份生成各月索引段（新月份排后），再接方法论索引
        secs = [_section(month, sorted(month_map[month], key=_rank)) for month in sorted(month_map)]
        new = base + "\n\n" + "\n\n".join(secs) + "\n"
        if method_block:
            new += "\n" + method_block + "\n"
        if new != t:
            changed += 1
            if not dry:
                io.open(p, "w", encoding="utf-8").write(new)
        applied[f"{rn}/{name}"] = sorted(c["id"] for cs in month_map.values() for c in cs)

    if dry:
        print(f"  [dry] 将重建 {len(by_skill)} 个技能的知识索引")
        return 0
    json.dump(applied, open(os.path.join(KB, "applied.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ✅ 重建 {len(by_skill)} 个技能索引（实际改动 {changed} 个）")
    print(f"  ✅ applied.json：{len(applied)} 键 / {sum(len(v) for v in applied.values())} 卡绑定")
    return 0


if __name__ == "__main__":
    sys.exit(main())
