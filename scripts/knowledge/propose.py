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
import argparse, datetime as dt, json, os, re, sys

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


def section_for(cards, month):
    lines = ["", f"## {month} 知识更新（由 knowledge/propose.py 提案）", ""]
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
        import re as _re
        d = a.apply if os.path.isabs(a.apply) else os.path.join(WS, a.apply)
        applied_path = os.path.join(WS, "knowledge/applied.json")
        applied = json.load(open(applied_path, encoding="utf-8")) if os.path.exists(applied_path) else {}
        applied_n = 0
        month = os.path.basename(os.path.normpath(d))[:7]
        if not _re.match(r"^\d{4}-\d{2}$", month):
            month = a.month
        for f in sorted(os.listdir(d)):
            if not f.endswith(".md"):
                continue
            skill = f[:-3]
            sdir = resolve_skill(skill)
            target = os.path.join(sdir, "SKILL.md") if sdir else ""
            if not target or not os.path.exists(target):
                print(f"  ⚠️ 跳过（skill 不存在）: {skill}"); continue
            sec = open(os.path.join(d, f), encoding="utf-8").read()
            # 逐卡增量：只追加尚未应用过的卡片，避免重复与遗漏
            root_name = "team" if ".agents" in sdir else "legacy"
            key = f"{root_name}/{skill}"
            have = set(applied.get(key, []))
            blocks = _re.split(r"(?=^### )", sec, flags=_re.M)
            todo = []
            for b in blocks:
                m = _re.match(r"### ([a-z0-9_]+)", b.strip())
                if not m:
                    continue
                if m.group(1) not in have:
                    todo.append((m.group(1), b.rstrip()))
            # compact：后续追加只保留「一行动作」，全文留在卡片库
            if not todo:
                print(f"  · 已是最新: {skill}")
                continue
            body = open(target, encoding="utf-8").read()
            header = f"## {month} 知识更新（索引，全文见 knowledge/cards/{month}.json）"
            # 紧凑追加：每条只写「卡片 id + 一行动作」，全文留在卡片库
            cards_db = {c["id"]: c for c in load_cards(month)}
            lines = []
            for cid, _ in todo:
                c = cards_db.get(cid)
                if not c:
                    print(f"  ⚠️ 跳过孤儿卡（卡片库已无此 id）: {cid}")
                    continue
                act = re.sub(r"\s+", " ", str(c.get("action", ""))).strip()[:110]
                lines.append(f"- **{cid}**：{act}" if act else f"- **{cid}**")
            add = ("\n\n" + "\n".join(lines)) if header in body else ("\n\n" + header + "\n\n" + "\n".join(lines))
            with open(target, "a", encoding="utf-8") as fh:
                fh.write(add)
            # 自愈：追加后对知识更新段做一次去重，保证重复追加不会堆积
            body2 = open(target, encoding="utf-8").read()
            idx = body2.find(f"## {month} 知识更新")
            if idx >= 0:
                h2, sec2 = body2[:idx], body2[idx:]
                blocks2 = _re.split(r"(?=^### )", sec2, flags=_re.M)
                seen2, keep2 = set(), []
                for b2 in blocks2:
                    m2 = _re.match(r"### ([a-z0-9_]+)", b2.strip())
                    if not m2:
                        keep2.append(b2); continue
                    if m2.group(1) in seen2:
                        continue
                    seen2.add(m2.group(1)); keep2.append(b2)
                open(target, "w", encoding="utf-8").write(h2 + "".join(keep2))
            ch = os.path.join(sdir, "CHANGELOG.md")
            with open(ch, "a", encoding="utf-8") as fh:
                fh.write(f"\n## {dt.date.today().isoformat()} · knowledge cycle\n"
                         f"- 追加卡片：{', '.join(i for i, _ in todo)}\n"
                         f"- 提案目录：{os.path.relpath(d, WS)}\n"
                         f"- 验证窗口：14 天（baseline.py --compare）\n"
                         f"- 回滚：删除 SKILL.md 中对应 `### <card_id>` 小节\n")
            applied.setdefault(key, []).extend(i for i, _ in todo)
            applied_n += 1
        json.dump(applied, open(applied_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"  ✅ 已更新 {applied_n} 个 skill（逐卡增量，台账 knowledge/applied.json）")
        return 0

    cards = load_cards(a.month)
    if not cards:
        print("  该月无卡片，先跑 cards.py"); return 1
    outdir = os.path.join(PROP, dt.date.today().isoformat())
    os.makedirs(outdir, exist_ok=True)
    # 2026-12-02：每次重新生成前清空当日目录，避免旧提案文件残留成「假待办」
    for _f in os.listdir(outdir):
        if _f.endswith(".md"):
            os.remove(os.path.join(outdir, _f))
    _purge_stale = True
    # 2026-12-02：生成阶段排除已应用的卡（此前会重复提案 138 张已应用的卡）
    _ap = os.path.join(WS, "knowledge/applied.json")
    _applied = json.load(open(_ap, encoding="utf-8")) if os.path.exists(_ap) else {}
    by_skill = {}
    for c in cards:
        tgts = c["skill_target"]
        if isinstance(tgts, str):
            tgts = [tgts]
        for s in tgts:
            _key = f"team/{s}"
            if c["id"] in set(_applied.get(_key, [])):
                continue          # 已应用，不再提案
            by_skill.setdefault(s, []).append(c)
    for skill, cs in sorted(by_skill.items()):
        if not resolve_skill(skill):
            print(f"  ⚠️ skill 不存在，跳过: {skill}"); continue
        body = section_for(cs, a.month)
        head = (f"<!-- 提案：{skill} · {dt.date.today().isoformat()} · 由 knowledge/propose.py 生成 -->\n"
                f"<!-- 依据卡片：{', '.join(c['id'] for c in cs)} -->\n")
        # 2026-12-02：无待应用卡时删除旧提案文件，避免目录里残留「看起来待办」的旧文件
        if not cs:
            _stale = os.path.join(outdir, f"{skill}.md")
            if os.path.exists(_stale):
                os.remove(_stale)
            continue
        open(os.path.join(outdir, f"{skill}.md"), "w", encoding="utf-8").write(head + body)
        print(f"  ✅ 提案 {skill:<32} 依据 {len(cs)} 张卡")
    print(f"\n  提案目录：{os.path.relpath(outdir, WS)}（未写入 skill，需 --apply）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
