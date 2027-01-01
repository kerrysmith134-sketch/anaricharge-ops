#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cards.py — 原理卡校验/合并（月度循环第二步）

规则（写死，不放宽）：
1. 必填字段齐全，缺一作废
2. **必须有 falsifier**（写不出=没读懂）
3. **source.url 必须是 http(s) 且 publisher 非空**；tier 只能是 A/B
4. 同 id 重复 → 报冲突，不自动覆盖（需要人工裁决哪条更新）
5. skill_target 必须是 02-skills 下真实存在的目录

用法：
  python3 scripts/knowledge/cards.py validate knowledge/cards/2026-12.json
  python3 scripts/knowledge/cards.py merge <new.json>          # 合并进当月卡库（冲突即停）
"""
import json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
SKILL_ROOTS = [os.path.join(WS, ".agents/skills"), os.path.join(WS, "02-skills")]
DOMAINS = {"site_building","seo_geo","online_marketing","keyword_strategy","ads","link_building","social"}


def validate_card(c, existing_skills):
    # 容错：skill_target 允许写成单个字符串
    if isinstance(c.get("skill_target"), str):
        c["skill_target"] = [c["skill_target"]]
    errs = []
    for k in ("id","domain","claim","conditions","falsifier","action","skill_target","risk","added_at","source"):
        if k not in c or (isinstance(c[k], str) and not c[k].strip()):
            errs.append(f"缺 {k}")
    if c.get("domain") not in DOMAINS:
        errs.append(f"domain 非法: {c.get('domain')}")
    if not re.match(r"^[a-z0-9_]+$", str(c.get("id",""))):
        errs.append("id 必须是 snake_case")
    src = c.get("source") or {}
    if not str(src.get("url","")).startswith("http"):
        errs.append("source.url 非 http(s)")
    if not str(src.get("publisher","")).strip():
        errs.append("source.publisher 为空")
    if src.get("tier") not in ("A","B"):
        errs.append("source.tier 必须是 A/B")
    if src.get("role") not in ("core_frame","tactical_supplement","own_data"):
        errs.append("source.role 必须是 core_frame/tactical_supplement/own_data（见 knowledge/methods/_LAYERS.md）")
    if len(str(c.get("falsifier",""))) < 10:
        errs.append("falsifier 太短（写不出反例 = 没读懂）")
    for t in c.get("skill_target") or []:
        if not any(os.path.isdir(os.path.join(r, t)) for r in SKILL_ROOTS):
            errs.append(f"skill_target 不存在: .agents/skills/{t} 或 02-skills/{t}")
    return errs


def check_layers(cards):
    """分层规则（knowledge/methods/_LAYERS.md）：每个域必须同时有 core_frame 与战术/自有数据补充。"""
    from collections import defaultdict
    g = defaultdict(lambda: {"core_frame": 0, "tactical_supplement": 0, "own_data": 0})
    for c in cards:
        r = (c.get("source") or {}).get("role")
        if r in g[c.get("domain", "")]:
            g[c["domain"]][r] += 1
    bad = []
    for dom in DOMAINS:
        v = g.get(dom)
        if not v:
            continue           # 该域本轮没卡，不算违规
        if v["core_frame"] < 1:
            bad.append(f"{dom}: 缺 core_frame（书的核心框架）")
        if v["tactical_supplement"] + v["own_data"] < 1:
            bad.append(f"{dom}: 缺 tactical_supplement/own_data（具体操作或自有数据）")
    return bad


def main():
    if len(sys.argv) < 3:
        print(__doc__); return 2
    cmd, path = sys.argv[1], sys.argv[2]
    cards = json.load(open(path, encoding="utf-8"))
    if isinstance(cards, dict):
        cards = cards.get("cards", [])
    existing_skills = {}
    bad, ids = [], {}
    for c in cards:
        e = validate_card(c, existing_skills)
        if e:
            bad.append((c.get("id","?"), e))
        if c.get("id") in ids:
            bad.append((c.get("id"), ["同文件内 id 重复"]))
        ids[c.get("id")] = 1
    if cmd == "validate":
        layer_bad = []
        if "--layers" in sys.argv or os.environ.get("CARDS_ENFORCE_LAYERS") == "1":
            layer_cards = list(cards)
            # 单文件校验保持原语义（缺 core_frame 必须失败，自检有反例）。
            # 月度增量文件本身不含历史 core_frame → cycle.py 用 --merged-layers
            # 按「全部月份合并后的库」判分层。
            if "--merged-layers" in sys.argv or os.environ.get("CARDS_LAYERS_MERGED") == "1":
                cur = os.path.abspath(path)
                cdir = os.path.join(WS, "knowledge/cards")
                if os.path.isdir(cdir):
                    for fn in sorted(os.listdir(cdir)):
                        if not fn.endswith(".json"):
                            continue
                        fp = os.path.join(cdir, fn)
                        if os.path.abspath(fp) == cur:
                            continue
                        try:
                            layer_cards.extend(json.load(open(fp, encoding="utf-8")).get("cards", []))
                        except Exception:
                            pass
            layer_bad = check_layers(layer_cards)
        print(f"  卡片 {len(cards)} 张 · 有问题 {len(bad)} 张")
        if layer_bad:
            print("  ❌ 分层规则不满足：")
            for b in layer_bad:
                print(f"     {b}")
            bad = bad + [("layers", layer_bad)]
        for i, e in bad[:12]:
            print(f"   ❌ {i}: {'; '.join(e)}")
        return 1 if bad else 0
    if cmd == "merge":
        lib = os.path.join(WS, "knowledge/cards/2026-12.json")
        old = json.load(open(lib, encoding="utf-8")) if os.path.exists(lib) else {"cards": []}
        have = {c["id"] for c in old["cards"]}
        conflict = [i for i in ids if i in have]
        if bad or conflict:
            print(f"  ❌ 拒绝合并：校验失败 {len(bad)} · id 冲突 {conflict}")
            return 1
        old["cards"].extend(cards)
        old["updated_at"] = __import__("datetime").date.today().isoformat()
        json.dump(old, open(lib, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"  ✅ 合并 {len(cards)} 张，库内共 {len(old['cards'])} 张 → knowledge/cards/2026-12.json")
        return 0
    print("未知命令"); return 2


if __name__ == "__main__":
    sys.exit(main())
