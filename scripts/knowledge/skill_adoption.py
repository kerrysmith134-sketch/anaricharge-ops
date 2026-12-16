#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skill_adoption.py — 学习机制「采用度」读数（skill 升级有没有被真的用上）

为什么：12-15 的 execution_audit 显示 12-01 之后**只有 2 个产物引用过卡片 id**。
「升级了 21 个 skill / 218 条卡」不等于「这些知识被用上了」。本脚本读采用度，
输出到 knowledge/skill-adoption.json。

口径（与 execution_audit 一致，排除机制自身产物）：
  EXCLUDE = 08-execution/knowledge/ · knowledge/reports/ · knowledge/proposals/
  · 产物（08-execution/**/*.md|json）里出现 card id 的文件数 / 卡片数
  · 产物里出现 knowledge/methods/*.md 的文件数
  · 产物里出现已升级 skill 名的文件数（提示词汇，噪声大，仅参考）

用法: python3 scripts/knowledge/skill_adoption.py [--since YYYY-MM-DD] [--write]
"""
import json, os, sys, datetime as dt, re

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KB = os.path.join(WS, "knowledge")
EXCLUDE = ("08-execution/knowledge/", "knowledge/reports/", "knowledge/proposals/")


def declared_skill_names(record):
    """Read explicit declarations; accept skills_loaded only for legacy JSONL rows."""
    raw = record.get("skills_declared")
    if raw is None:
        raw = record.get("skills_loaded") or []
    if not isinstance(raw, list):
        raise ValueError("run-log skill declaration must be a list")
    if any(not isinstance(name, str) for name in raw):
        raise ValueError("run-log skill declarations must contain strings")
    return {name.strip() for name in raw if name.strip()}


def main():
    write = "--write" in sys.argv
    since = "2026-12-01"
    for i, a in enumerate(sys.argv):
        if a == "--since" and i + 1 < len(sys.argv):
            since = sys.argv[i + 1]

    cards = json.load(open(os.path.join(KB, "cards/2026-12.json"), encoding="utf-8")).get("cards") or []
    card_ids = {c["id"] for c in cards}
    applied = json.load(open(os.path.join(KB, "applied.json"), encoding="utf-8"))
    skills = sorted({k.split("/", 1)[1] for k in applied})
    methods = [os.path.relpath(p, WS) for p in __import__("glob").glob(os.path.join(KB, "methods/*.md"))
               if not p.endswith("_LAYERS.md")]

    files, card_hits, method_hits, skill_hits = [], set(), set(), set()
    for root, _, fs in os.walk(os.path.join(WS, "08-execution")):
        for f in fs:
            if not f.endswith((".md", ".json")):
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, WS)
            if any(rel.startswith(x) for x in EXCLUDE):
                continue
            try:
                st = os.stat(p)
                if dt.date.fromtimestamp(st.st_mtime).isoformat() < since:
                    continue
                t = open(p, encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            ids = {c for c in card_ids if c in t}
            ms = {m for m in methods if m in t}
            sk = {s for s in skills if s in t}
            if ids or ms or sk:
                files.append(rel)
            card_hits |= ids
            method_hits |= ms
            skill_hits |= sk

    rl_cards, rl_skills, rl_methods, rl_files_present = set(), set(), set(), set()
    runlog_runs = 0
    runlog_runs_with_skills = 0
    try:
        for line in open(os.path.join(WS, "08-execution/run-log.jsonl"), encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            if str(r.get("at", ""))[:10] >= since:
                runlog_runs += 1
                rl_cards |= set(r.get("cards_cited") or [])
                declared = declared_skill_names(r)
                rl_skills |= declared
                rl_methods |= set(r.get("methods_used") or [])
                rl_files_present |= set(r.get("skill_files_present") or [])
                if declared:
                    runlog_runs_with_skills += 1
    except Exception:
        pass

    out = {
        "as_of": dt.date.today().isoformat(), "since": since,
        "runlog_runs": runlog_runs,
        "runlog_runs_with_skills": runlog_runs_with_skills,
        "runlog_skill_evidence_level": "declared_not_runtime_load_proof",
        "runlog_skills_declared": len(rl_skills), "runlog_skill_names": sorted(rl_skills),
        "runlog_skill_files_present": len(rl_files_present),
        "runlog_skill_file_names": sorted(rl_files_present),
        "runlog_methods_used": len(rl_methods), "runlog_method_names": sorted(rl_methods),
        "runlog_cards_cited": len(rl_cards), "runlog_card_ids": sorted(rl_cards),
        "cards_total": len(cards), "skills_total": len(skills),
        "files_citing": len(files),
        "cards_cited": len(card_hits), "methods_cited": len(method_hits),
        "skills_mentioned": len(skill_hits),
        "adoption_pct_cards": round(len(card_hits) / max(1, len(cards)) * 100, 1),
        "cards_cited_ids": sorted(card_hits),
        "files_sample": files[:20],
    }
    if write:
        json.dump(out, open(os.path.join(KB, "skill-adoption.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    print("  skill 采用度 (since %s)" % since)
    print("   产物文本代理：卡片 %d/%d (%.1f%%) · 文件 %d · 方法 %d · 技能名 %d/%d" % (
        out["cards_cited"], out["cards_total"], out["adoption_pct_cards"], out["files_citing"],
        out["methods_cited"], out["skills_mentioned"], out["skills_total"]))
    print("   Run-log 结构化记录：运行 %d · 声明加载技能的运行 %d · 技能 %d · 文件存在 %d · 方法 %d · 卡片 %d" % (
        out["runlog_runs"], out["runlog_runs_with_skills"], out["runlog_skills_declared"],
        out["runlog_skill_files_present"], out["runlog_methods_used"], out["runlog_cards_cited"]))
    for f in files[:10]:
        print("     ", f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
