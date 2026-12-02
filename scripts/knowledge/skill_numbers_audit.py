#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skill_numbers_audit.py — 技能正文里的数字有没有「来源/性质」说明

## 为什么
知识卡有 source_quality，但**技能正文里的数字没有登记**。
2026-12-03 扫了 16 个技能，发现 cro-inquiry 的漏斗通过率区间（8–15% 等）
没有来源、也不标「经验参考」——读者会当达标线用。

## 检查
- 扫 SKILL.md 正文（排除代码块与知识索引段）里的百分比/倍数/量级数字
- 若该行不含「实测/来源/参考/经验/无外部/以…为准/预估」等限定词 → 报「无限定词」
- 信息性：退出码 0（用于周检提示，不阻塞）

用法：python3 scripts/knowledge/skill_numbers_audit.py [--strict]
"""
import glob, io, re, sys

WS = "/Users/kerrychu/anari-charge-website"
# 2026-12-03 收紧：只查「百分比 / 倍数 / 量级数字」，不查 "max 6 words" 这类格式约束
NUM = re.compile(r"(\d+(?:\.\d+)?\s*%|\d+\s*倍|\d{2,}\s*(?:万|千|k|K))")
QUALIFIER = ("实测", "来源", "参考", "经验", "无外部", "以…为准", "以 ", "预估", "约",
             "样本", "门槛", "阈值", "目标", "计算", "推算", "口径")


def main():
    strict = "--strict" in sys.argv
    flagged = []
    total = 0
    for p in sorted(glob.glob(f"{WS}/.agents/**/SKILL.md", recursive=True)):
        t = io.open(p, encoding="utf-8").read()
        if "2026-12 知识更新" not in t:
            continue          # 只看我们自己的技能
        m = re.search(r"## 2026-12 知识更新", t)
        body = t[:m.start()]
        body = re.sub(r"```[\s\S]*?```", " ", body)
        name = p.replace(f"{WS}/.agents/skills/", "").replace("/SKILL.md", "")
        for line in body.splitlines():
            if not NUM.search(line):
                continue
            total += 1
            if not any(q in line for q in QUALIFIER):
                flagged.append((name, re.sub(r"\s+", " ", line.strip())[:110]))
    print(f"  扫描我们自己的技能：含数字的行 {total} 行")
    print("  ⚠️ 这是**粗筛**：多数命中是表格/格式约束/外部技能模板，需人工判断；"
          "不要用它当质量结论")
    if flagged:
        print(f"  ⚠️ {len(flagged)} 行数字**没有任何来源/性质限定**：")
        for n, l in flagged[:10]:
            print(f"   {n:<22} {l}")
    else:
        print("  ✅ 所有含数字的行都带来源/性质限定")
    return 1 if (strict and flagged) else 0


if __name__ == "__main__":
    sys.exit(main())
