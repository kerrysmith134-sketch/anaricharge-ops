#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conflict_scan.py — 扫描技能里是否还在教「已被推翻的做法」

## 为什么
知识库最危险的失败模式不是"没学到"，而是"学新了但技能里还留着旧指令"。
2026-12-01 我们就推翻过两条自己的结论（FAQ/schema 提引用、GEO 改写普遍有效），
如果技能正文还在教旧做法，新卡片就是废纸。

## 数据
`knowledge/invalidated.json`：已被一手证据推翻的信念 + 正则模式 + 正确做法

用法：python3 scripts/knowledge/conflict_scan.py [--strict]
退出码：0 无冲突 / 1 有冲突（--strict 时非零）
"""
import glob, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
ROOTS = [".agents/skills", "02-skills"]
# 自检/测试可用 KB_SKILLS_ROOT 指向临时目录（只扫 .agents/skills）
if os.environ.get("KB_SKILLS_ROOT"):
    _root = os.environ["KB_SKILLS_ROOT"]
    ROOTS = [os.path.join(_root, ".agents", "skills"), os.path.join(_root, "02-skills")]


def main():
    inv = json.load(open(os.path.join(KB, "invalidated.json"), encoding="utf-8"))["invalidated"]
    hits = []
    for root in ROOTS:
        base = os.path.join(WS, root)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            p = os.path.join(base, name, "SKILL.md")
            if not os.path.exists(p):
                continue
            t = open(p, encoding="utf-8").read()
            # 只跳过本机制写的「知识更新」索引段（到下一个二级标题为止），
            # 不能把索引段之后的正文也跳过 —— 那样会漏掉文件末尾的旧指令
            i = t.find("## 2026-12 知识更新")
            if i >= 0:
                m = re.search(r"^## ", t[i + 5:], re.M)
                end = (i + 5 + m.start()) if m else len(t)
                body = t[:i] + t[end:]
            else:
                body = t
            # 带更正标记的行不算冲突（否则写「见 2026-12 更正」也会被自己抓到）
            ALLOW_MARKERS = ("更正", "起改为", "不可当", "已作废", "不再成立", "错误口径")
            lines = body.split("\n")
            for iv in inv:
                for pat in iv["patterns"]:
                    for m in re.finditer(pat, body, re.I):
                        line = body[:m.start()].count("\n") + 1
                        if line - 1 < len(lines) and any(mk in lines[line - 1] for mk in ALLOW_MARKERS):
                            continue
                        hits.append((root, name, line, iv["id"], m.group(0)[:60]))
    if not hits:
        print(f"  ✅ 未发现「已推翻做法」残留（检查 {len(inv)} 条旧信念 × {len(ROOTS)} 个技能库）")
        return 0
    print(f"  ⚠️ 发现 {len(hits)} 处可能仍在教旧做法：")
    for root, name, line, iv_id, frag in hits[:20]:
        print(f"   - {root}/{name}:{line} · {iv_id} · “{frag}”")
    print("\n  处理建议：改掉该行，或在技能里补一句「2026-12 起改为 …」（不要静默保留）")
    return 1 if "--strict" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
