#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compact_sections.py — 把技能里的「知识全文」压成「紧凑索引」

## 问题（2026-12-01 实测）
把卡片全文（主张/条件/反例/动作/出处）追加进 SKILL.md，导致：
- `marketing-measurement` 知识段占 83%、`geo-ai-visibility` 53%
- 技能前半段的「怎么做」被 10 KB 知识稀释 → 加载技能时指令密度骤降

## 原则
- **卡片全文只存 `knowledge/cards/`**（单一事实源）
- SKILL.md 里只留：card_id + 一句动作 + 指向卡片文件
- 方法论全文同理：只留一行链接（已在做）

用法：
  python3 scripts/knowledge/compact_sections.py --dry
  python3 scripts/knowledge/compact_sections.py
"""
import io, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
ROOTS = [(".agents/skills", "team"), ("02-skills", "legacy")]
HEADER = "## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）"


def load_cards():
    return {c["id"]: c for c in json.load(open(os.path.join(KB, "cards/2026-12.json"), encoding="utf-8"))["cards"]}


def main():
    dry = "--dry" in sys.argv
    cards = load_cards()
    changed = []
    for root, rn in ROOTS:
        base = os.path.join(WS, root)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            p = os.path.join(base, name, "SKILL.md")
            if not os.path.exists(p):
                continue
            t = io.open(p, encoding="utf-8").read()
            i = t.find("## 2026-12 知识更新")
            if i < 0:
                continue
            head = t[:i].rstrip()
            sec = t[i:]
            ids = re.findall(r"^### ([a-z0-9_]+)", sec, re.M)
            if not ids:
                continue
            # 保留技能自己的「方法论索引」（若有）
            m_idx = re.search(r"(## 方法论索引[\s\S]*)$", sec)
            lines = [HEADER, ""]
            for cid in ids:
                c = cards.get(cid)
                if not c:
                    continue
                act = re.sub(r"\s+", " ", c.get("action", "")).strip()
                lines.append(f"- **{cid}**（{c['domain']} · {c['source']['role']}）：{act[:110]}")
            lines.append("")
            lines.append("> 每条卡的 claim / 反例 / 出处 / KPI 见 `knowledge/cards/2026-12.json`；"
                         "方法论见 `knowledge/methods/`。此处只放可执行动作，避免稀释技能指令。")
            new_sec = "\n".join(lines) + "\n"
            if m_idx:
                new_sec += "\n" + m_idx.group(1).strip() + "\n"
            new = head + "\n\n" + new_sec
            before, after = len(t.encode()), len(new.encode())
            changed.append((name, rn, before, after, len(ids), p, new if not dry else None))
    if dry:
        print(f"  [dry] 将压缩 {len(changed)} 个技能")
        for n, rn, b, a, k, _, _ in sorted(changed, key=lambda x: -(x[2]-x[3]))[:8]:
            print(f"   {n:<26} {b/1024:5.1f} → {a/1024:5.1f} KB（{k} 张卡，省 {(b-a)/1024:.1f} KB）")
        return 0
    for n, rn, b, a, k, p, new in changed:
        io.open(p, "w", encoding="utf-8").write(new)
    print(f"  ✅ 压缩 {len(changed)} 个技能")
    for n, rn, b, a, k, _, _ in sorted(changed, key=lambda x: -(x[2]-x[3]))[:8]:
        print(f"   {n:<26} {b/1024:5.1f} → {a/1024:5.1f} KB（{(b-a)/1024:.1f} KB 省下）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
