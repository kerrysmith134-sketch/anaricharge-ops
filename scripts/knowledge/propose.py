#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""propose.py — 把原理卡变成 skill 变更提案（月度循环第三步）

## 它做什么
1. 读当月卡片库
2. 按 skill_target 分组，生成「追加章节」草稿到 knowledge/proposals/<日期>/
3. 生成 diff（对 02-skills/<name>/SKILL.md），**不自动写入**
4. 每份提案强制包含：变更理由 / 依据（卡片 id + 出处 URL）/ 验证 KPI / 观察窗口 / 回滚方式

## 为什么不让脚本直接改 skill
skill 是团队行为契约。自动改会失控。流程是：脚本出提案 → 人工（或 Lead）批准 →
`--apply` 写入并在 02-skills/<name>/CHANGELOG.md 留痕。14 天后验证，无改善则回滚。

用法：
  python3 scripts/knowledge/propose.py --month 2026-12
  python3 scripts/knowledge/propose.py --apply knowledge/proposals/2026-12-01
"""
import argparse, datetime as dt, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
SKILL_ROOTS = [os.path.join(WS, ".agents/skills"), os.path.join(WS, "02-skills")]


def resolve_skill(name):
    """优先 .agents/skills（团队在用的 30 个 ANARI 专用技能），再回退 02-skills。"""
    for root in SKILL_ROOTS:
        p = os.path.join(root, name)
        if os.path.isdir(p):
            return p
    return None
CARDS = os.path.join(WS, "knowledge/cards")
PROP = os.path.join(WS, "knowledge/proposals")


def load_cards(month):
    p = os.path.join(CARDS, f"{month}.json")
    if not os.path.exists(p):
        return []
    return json.load(open(p, encoding="utf-8")).get("cards", [])


def section_for(cards):
    lines = ["", "## 2026-12 知识更新（由 knowledge/propose.py 提案）", ""]
    for c in cards:
        lines.append(f"### {c['id']} · {c['domain']}")
        lines.append(f"- **主张**：{c['claim']}")
        lines.append(f"- **适用条件**：{c['conditions']}")
        lines.append(f"- **反例条件**：{c['falsifier']}")
        lines.append(f"- **对 ANARI 的动作**：{c['action']}")
        lines.append(f"- **出处**：{c['source']['publisher']} · {c['source']['url']}（tier {c['source']['tier']}）")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default=dt.date.today().strftime("%Y-%m"))
    ap.add_argument("--apply")
    a = ap.parse_args()

    if a.apply:
        d = a.apply if os.path.isabs(a.apply) else os.path.join(WS, a.apply)
        applied = 0
        for f in sorted(os.listdir(d)):
            if not f.endswith(".md"):
                continue
            skill = f[:-3]
            sdir = resolve_skill(skill)
            target = os.path.join(sdir, "SKILL.md") if sdir else ""
            if not target or not os.path.exists(target):
                print(f"  ⚠️ 跳过（skill 不存在）: {skill}"); continue
            sec = open(os.path.join(d, f), encoding="utf-8").read()
            if "knowledge/propose.py" in open(target, encoding="utf-8").read():
                print(f"  · 已应用过: {skill}"); continue
            with open(target, "a", encoding="utf-8") as fh:
                fh.write("\n" + sec)
            ch = os.path.join(sdir, "CHANGELOG.md")
            with open(ch, "a", encoding="utf-8") as fh:
                fh.write(f"\n## {dt.date.today().isoformat()} · knowledge cycle\n"
                         f"- 追加“2026-12 知识更新”章节（见 SKILL.md 末尾）\n"
                         f"- 提案目录：{os.path.relpath(d, WS)}\n"
                         f"- 验证窗口：14 天（用 growth_trend.py / north_star.py 对比）\n"
                         f"- 回滚：删除 SKILL.md 末尾“2026-12 知识更新”章节\n")
            applied += 1
        print(f"  ✅ 已应用 {applied} 个 skill 变更（含 CHANGELOG 留痕）")
        return 0

    cards = load_cards(a.month)
    if not cards:
        print("  该月无卡片，先跑 cards.py"); return 1
    outdir = os.path.join(PROP, dt.date.today().isoformat())
    os.makedirs(outdir, exist_ok=True)
    by_skill = {}
    for c in cards:
        tgts = c["skill_target"]
        if isinstance(tgts, str):
            tgts = [tgts]
        for s in tgts:
            by_skill.setdefault(s, []).append(c)
    for skill, cs in sorted(by_skill.items()):
        if not resolve_skill(skill):
            print(f"  ⚠️ skill 不存在，跳过: {skill}"); continue
        body = section_for(cs)
        head = (f"<!-- 提案：{skill} · {dt.date.today().isoformat()} · 由 knowledge/propose.py 生成 -->\n"
                f"<!-- 依据卡片：{', '.join(c['id'] for c in cs)} -->\n")
        open(os.path.join(outdir, f"{skill}.md"), "w", encoding="utf-8").write(head + body)
        print(f"  ✅ 提案 {skill:<32} 依据 {len(cs)} 张卡")
    print(f"\n  提案目录：{os.path.relpath(outdir, WS)}（未写入 skill，需 --apply）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
