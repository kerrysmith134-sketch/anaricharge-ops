#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audit.py — 知识库一致性审计（每轮收尾必跑）

检查六件事，任何一项红都不算完成：
 1. 卡片字段完整 + 分层规则（复用 cards.py）
 2. 每个域都有 core_frame 与战术/自有数据
 3. 每份方法论都有 L1/L2/L3 三段（_LAYERS.md 硬规则）
 4. 每个 skill_target 都真实存在（.agents/skills 或 02-skills）
 5. applied.json 与实际 SKILL.md 内容一致（防台账漂移）
 6. 书本状态与 claims 文件一致（防"标了已提炼但没文件"）

用法：python3 scripts/knowledge/audit.py
退出码：0 全绿 / 1 有问题
"""
import glob, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
ROOTS = [(".agents/skills", "team"), ("02-skills", "legacy")]
DOMAINS = ["site_building","seo_geo","online_marketing","keyword_strategy","ads","link_building","social"]
KNOW_RE = re.compile(r"^## (\d{4}-\d{2}) 知识更新.*$", re.M)


def knowledge_sections(tt):
    """返回 [(month, section_text)]；每段到下一个二级标题或文末。"""
    out = []
    for m in KNOW_RE.finditer(tt):
        nxt = re.search(r"^## ", tt[m.end():], re.M)
        end = m.end() + (nxt.start() if nxt else len(tt) - m.end())
        out.append((m.group(1), tt[m.start():end]))
    return out


def card_ids(path):
    if not os.path.exists(path):
        return []
    tt = open(path, encoding="utf-8").read()
    ids = []
    for _month, sec in knowledge_sections(tt):
        ids += re.findall(r"^### ([a-z0-9_]+)", sec, re.M)
        ids += re.findall(r"\*\*([a-z0-9_]+)\*\*", sec)   # 兼容紧凑索引（含同行多 id）
    return ids

def load(p):
    return json.load(open(p, encoding="utf-8"))


def skill_exists(name):
    return any(os.path.isdir(os.path.join(WS, r, name)) for r, _ in ROOTS)


def main():
    issues = []
    cards = []
    cdir = os.path.join(KB, "cards")
    for fn in sorted(os.listdir(cdir)):
        if fn.endswith(".json") and re.match(r"^\d{4}-\d{2}$", fn[:-5]):
            cards.extend(load(os.path.join(cdir, fn))["cards"])

    # 1) 字段与分层（复用 cards.py 的校验）
    sys.path.insert(0, os.path.join(WS, "scripts/knowledge"))
    try:
        from cards import validate_card, check_layers
        for c in cards:
            e = validate_card(dict(c), {})
            if e:
                issues.append(f"卡片 {c['id']} 校验失败: {e[:2]}")
        for b in check_layers(cards):
            issues.append(f"分层: {b}")
    except Exception as e:
        issues.append(f"cards.py 校验不可用: {e}")

    # 2) 域覆盖
    from collections import Counter, defaultdict
    roles = defaultdict(lambda: {"core_frame": 0, "tactical_supplement": 0, "own_data": 0})
    for c in cards:
        roles[c["domain"]][c["source"]["role"]] += 1
    for d in DOMAINS:
        v = roles.get(d)
        if not v:
            issues.append(f"域 {d} 无卡片")
        elif v["core_frame"] < 1:
            issues.append(f"域 {d} 缺 core_frame")

    # 3) 方法论 L1/L2/L3
    for p in glob.glob(os.path.join(KB, "methods/*.md")):
        if os.path.basename(p).startswith("_"):
            continue
        t = open(p, encoding="utf-8").read()
        for tag in ("L1", "L2", "L3"):
            if tag not in t:
                issues.append(f"方法论 {os.path.basename(p)} 缺 {tag} 层")

    # 4) skill_target 存在
    for c in cards:
        tg = c["skill_target"] if isinstance(c["skill_target"], list) else [c["skill_target"]]
        for s in tg:
            if not skill_exists(s):
                issues.append(f"卡片 {c['id']} 的 skill 不存在: {s}")

    # 5) applied.json vs 实际文件
    applied = load(os.path.join(KB, "applied.json"))
    actual = {}
    for root, rn in ROOTS:
        for name in sorted(os.listdir(os.path.join(WS, root))):
            p = os.path.join(WS, root, name, "SKILL.md")
            if not os.path.exists(p):
                continue
            t = open(p, encoding="utf-8").read()
            if not KNOW_RE.search(t):
                continue
            ids = card_ids(p)
            if ids:
                actual[f"{rn}/{name}"] = sorted(set(ids))
    for k in set(applied) | set(actual):
        if sorted(set(applied.get(k, []))) != actual.get(k, []):
            issues.append(f"台账漂移: {k} 台账 {len(applied.get(k, []))} 条 / 文件 {len(actual.get(k, []))} 条")

    # 5b) 双写检测：同名技能在团队库与遗留库都写了同一张卡
    for name in set(os.listdir(os.path.join(WS, TEAM := ".agents/skills"))) & set(os.listdir(os.path.join(WS, "02-skills"))):
        a = card_ids(os.path.join(WS, ".agents/skills", name, "SKILL.md"))
        b = card_ids(os.path.join(WS, "02-skills", name, "SKILL.md"))
        dup = set(a) & set(b)
        if dup:
            issues.append(f"双写: {name} 同一张卡出现在两个库 → {sorted(dup)}")

    # 5c) 知识段占比：超过 40% 说明技能被知识淹没（应只放索引）
    for root, rn in ROOTS:
        base = os.path.join(WS, root)
        if not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            sp = os.path.join(base, name, "SKILL.md")
            if not os.path.exists(sp):
                continue
            tt = open(sp, encoding="utf-8").read()
            _m = KNOW_RE.search(tt)
            if not _m:
                continue
            j = _m.start()
            ratio = len(tt[j:].encode()) / max(len(tt.encode()), 1)
            # 卡片多的技能（≥10 张）索引本身需要更多空间，阈值放宽到 45%（见 knowledge/INDEX.md）
            n_ids = len(card_ids(sp))
            limit = 0.45 if n_ids >= 10 else 0.40
            if ratio > limit:
                issues.append(f"知识段占比过高: {rn}/{name} = {ratio*100:.0f}%（应 ≤{limit*100:.0f}%，卡片 {n_ids} 张）")

    # 5d) 知识必须落在运行时加载的团队库（02-skills 运行时不会加载）
    legacy_kb = []
    base = os.path.join(WS, "02-skills")
    if os.path.isdir(base):
        for name in os.listdir(base):
            sp = os.path.join(base, name, "SKILL.md")
            if not os.path.exists(sp):
                continue
            tt = open(sp, encoding="utf-8").read()
            if KNOW_RE.search(tt):
                legacy_kb.append(name)
    if legacy_kb:
        issues.append(f"知识写在运行时加载不到的技能里（02-skills）: {legacy_kb}")

    # 5e) 技能内不得有重复知识段 / 残留旧卡片块（2026-12-02 曾累积出 10 个方法论段）
    for name in os.listdir(os.path.join(WS, ".agents/skills")):
        sp = os.path.join(WS, ".agents/skills", name, "SKILL.md")
        if not os.path.exists(sp):
            continue
        tt = open(sp, encoding="utf-8").read()
        _mh = re.findall(r"^## (\d{4}-\d{2}) 知识更新", tt, re.M)
        _dups = sorted({m for m in _mh if _mh.count(m) > 1})
        if _dups:
            issues.append(f"重复知识段: {name} ({','.join(_dups)})")
        if tt.count("## 方法论索引") > 1:
            issues.append(f"重复方法论段: {name}")
        if "- **主张**：" in tt:
            issues.append(f"残留旧卡片块: {name}")

    # 6) 书本状态 vs claims 文件
    books = load(os.path.join(KB, "books.json"))["books"]
    for b in books:
        if b.get("status") == "public_summary" and not os.path.exists(os.path.join(WS, b.get("claims_file") or "")):
            issues.append(f"书本 {b['id']} 标已提炼但 claims 文件缺失")

    # 7) 验证逾期告警（不是失败，但必须喊出来）
    try:
        import datetime as _dt
        led = [json.loads(l) for l in open(os.path.join(KB, "LEDGER.jsonl"), encoding="utf-8") if l.strip()]
        last = led[-1] if led else {}
        if last.get("verification") == "pending":
            bdate = last.get("date") or ""
            due = (_dt.date.fromisoformat(bdate) + _dt.timedelta(days=14)) if bdate else None
            if due and _dt.date.today() >= due:
                print(f"  ⚠️ 验证已逾期（基线 {bdate}，应于 {due} 判定）→ 立即跑 verify.py")
                print("     python3 scripts/knowledge/verify.py --baseline knowledge/baselines/"
                      f"{bdate}.json")
    except Exception:
        pass

    print(f"  卡片 {len(cards)} · 技能 {len(applied)} · 方法论 {len(glob.glob(os.path.join(KB,'methods/*.md')))-1} 份")
    if issues:
        print(f"  ❌ 发现 {len(issues)} 个问题：")
        for i in issues[:15]:
            print(f"     - {i}")
        return 1
    print("  ✅ 六项审计全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
