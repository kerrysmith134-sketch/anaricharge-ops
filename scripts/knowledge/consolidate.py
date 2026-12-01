#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""consolidate.py — 把卡片接线收敛到团队库（去双写）

## 问题
同一能力在 .agents/skills（团队在用）与 02-skills（遗留）都有目录时，
早期应用把卡片写进了两边 → 同一个知识点存在两份，未来改一处另一处会漂移。

## 策略（knowledge/skill-map.json 定映射）
- 有团队对应目录 → 卡只留在团队库，删掉遗留库里的同卡小节
- 团队库没有对应目录（如 seo-geo / keywords）→ 保留遗留库作为唯一落点，不迁移

用法：
  python3 scripts/knowledge/consolidate.py --dry
  python3 scripts/knowledge/consolidate.py
"""
import io, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
TEAM, LEGACY = ".agents/skills", "02-skills"


def card_ids(path):
    if not os.path.exists(path):
        return []
    tt = open(path, encoding="utf-8").read()
    i = tt.find("## 2026-12 知识更新")
    if i < 0:
        return []
    sec = tt[i:]
    ids = re.findall(r"^### ([a-z0-9_]+)", sec, re.M)
    ids += re.findall(r"\*\*([a-z0-9_]+)\*\*", sec)   # 兼容紧凑索引（含同行多 id）
    return ids

def strip_cards(path, drop):
    t = io.open(path, encoding="utf-8").read()
    i = t.find("## 2026-12 知识更新")
    if i < 0:
        return 0
    head, sec = t[:i], t[i:]
    blocks = re.split(r"(?=^### )", sec, flags=re.M)
    keep, n = [], 0
    for b in blocks:
        m = re.match(r"### ([a-z0-9_]+)", b.strip())
        if m and m.group(1) in drop:
            n += 1
            continue
        keep.append(b)
    io.open(path, "w", encoding="utf-8").write(head + "".join(keep))
    return n


def main():
    dry = "--dry" in sys.argv
    m = json.load(open(os.path.join(KB, "skill-map.json"), encoding="utf-8"))
    applied_p = os.path.join(KB, "applied.json")
    applied = json.load(open(applied_p, encoding="utf-8"))
    moved = []
    for legacy_name, team_name in m["legacy_to_team"].items():
        lp = os.path.join(WS, LEGACY, legacy_name, "SKILL.md")
        tp = os.path.join(WS, TEAM, team_name, "SKILL.md")
        if not os.path.exists(lp) or not os.path.exists(tp):
            continue
        l_ids, t_ids = set(card_ids(lp)), set(card_ids(tp))
        only_legacy = l_ids - t_ids
        if not only_legacy:
            drop = l_ids & t_ids
            if drop:
                if dry:
                    print(f"  [dry] {legacy_name}: 删除重复卡 {sorted(drop)}（团队库已有）")
                else:
                    n = strip_cards(lp, drop)
                    print(f"  ✅ {legacy_name}: 删除重复卡 {n} 张（团队库已有）")
                    moved.append((legacy_name, sorted(drop)))
            continue
        # 遗留库独有的卡 → 追加到团队库，再从遗留库删除
        print(f"  · {legacy_name}: 有 {len(only_legacy)} 张团队库没有的卡，需迁移 {sorted(only_legacy)}")
        if not dry:
            t = io.open(tp, encoding="utf-8").read()
            sec_t = io.open(lp, encoding="utf-8").read()
            for cid in only_legacy:
                mt = re.search(rf"(### {cid} ·.*?)(?=^### |\Z)", sec_t, re.S | re.M)
                if mt:
                    if "## 2026-12 知识更新" not in t:
                        t += "\n\n## 2026-12 知识更新（由 knowledge/propose.py 提案）\n"
                    t += "\n" + mt.group(1).rstrip() + "\n"
            io.open(tp, "w", encoding="utf-8").write(t)
            strip_cards(lp, only_legacy)
            moved.append((legacy_name, sorted(only_legacy)))
            print(f"  ✅ {legacy_name} → {team_name}: 迁移 {len(only_legacy)} 张")

    # 重建 applied.json（以文件实际内容为准，双键）
    applied.clear()
    for root, rn in ((TEAM, "team"), (LEGACY, "legacy")):
        for name in sorted(os.listdir(os.path.join(WS, root))):
            ids = card_ids(os.path.join(WS, root, name, "SKILL.md"))
            if ids:
                applied[f"{rn}/{name}"] = sorted(set(ids))
    json.dump(applied, open(applied_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n  ✅ applied.json 重建：{len(applied)} 个技能键 / {sum(len(v) for v in applied.values())} 卡绑定")
    return 0


if __name__ == "__main__":
    sys.exit(main())
