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
HEADER = "## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）"


def resolve(name):
    """团队库优先；团队库没有才落遗留库"""
    if os.path.isdir(os.path.join(WS, TEAM, name)):
        return TEAM, "team"
    if os.path.isdir(os.path.join(WS, LEGACY, name)):
        return LEGACY, "legacy"
    return None, None


def main():
    dry = "--dry" in sys.argv
    cards = json.load(open(os.path.join(KB, "cards/2026-12.json"), encoding="utf-8"))["cards"]
    by_skill = {}
    for c in cards:
        tg = c["skill_target"] if isinstance(c["skill_target"], list) else [c["skill_target"]]
        for s in tg:
            root, rn = resolve(s)
            if not root:
                continue
            by_skill.setdefault((rn, s), []).append(c)

    applied, changed = {}, 0
    for (rn, name), cs in sorted(by_skill.items()):
        root = TEAM if rn == "team" else LEGACY
        p = os.path.join(WS, root, name, "SKILL.md")
        if not os.path.exists(p):
            continue
        t = io.open(p, encoding="utf-8").read()
        # 去掉旧索引段（含方法论索引之前的部分），保留方法论索引
        idx = t.find("## 2026-12 知识更新")
        head = t[:idx] if idx >= 0 else t
        tail = ""
        if idx >= 0:
            # 保留索引段之后的正文（曾在 2026-12-02 因忽略这段而丢过内容）
            rest = t[idx:]
            m_next = re.search(r"^## (?!2026-12 知识更新)", rest[4:], re.M)
            if m_next:
                tail = "\n\n" + rest[4 + m_next.start():].strip()
            m_method = re.search(r"(## 方法论索引[\s\S]*)$", rest)
        else:
            m_method = re.search(r"(## 方法论索引[\s\S]*)$", t)
            if m_method:
                head, tail = t[:m_method.start()], "\n\n" + m_method.group(1).strip()
        body = head.rstrip() + tail
        # 索引只保留前 3 条动作，其余仅列 id —— 技能是操作指令，不该被知识淹没
        keep_n = min(3, len(cs))
        lines = [HEADER, ""]
        for c in cs[:keep_n]:
            act = re.sub(r"\s+", " ", str(c.get("action", ""))).strip()[:100]
            lines.append(f"- **{c['id']}**：{act}")
        rest = cs[keep_n:]
        if rest:
            lines.append("- 其余：" + " / ".join(f"**{c['id']}**" for c in rest))
        new = body + "\n\n" + "\n".join(lines) + "\n"
        if m_method:
            new += "\n" + m_method.group(1).strip() + "\n"
        if new != t:
            changed += 1
            if not dry:
                io.open(p, "w", encoding="utf-8").write(new)
        applied[f"{rn}/{name}"] = sorted(c["id"] for c in cs)

    if dry:
        print(f"  [dry] 将重建 {len(by_skill)} 个技能的知识索引")
        return 0
    json.dump(applied, open(os.path.join(KB, "applied.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ✅ 重建 {len(by_skill)} 个技能索引（实际改动 {changed} 个）")
    print(f"  ✅ applied.json：{len(applied)} 键 / {sum(len(v) for v in applied.values())} 卡绑定")
    return 0


if __name__ == "__main__":
    sys.exit(main())
