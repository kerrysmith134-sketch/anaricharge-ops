# 提案目录说明（2026-12-04 加）

## 为什么加这个说明
`2026-12-01/` 有 **31 份提案 markdown**，但当时有一批技能后来**被合并/改名**：
`ads → paid-ads-ops`、`analytics → marketing-measurement`、`seo-audit → technical-seo-audit`、
`seo-geo → geo-ai-visibility`、`keywords → search-keywords`、`core-web-vitals → web-perf`、
`content-strategy → content-brief` 等（共 14 个旧名）。

所以按"提案文件名 = 技能目录名"去核对会得到「17/31 落地」的**假警报**。

## 实测核实（2026-12-04）
- 31 份提案共涉及 **121 张卡**
- 这 121 张卡**全部**能在当前 `.agents/skills/*/SKILL.md` 里找到（缺失 0）
- 当前权威绑定关系在 `knowledge/applied.json`（21 个技能 / 165 处绑定），
  用 `scripts/knowledge/skill_binding_check.py` 双向校验

## 结论
**旧提案文件是历史产物，不必回改。** 要确认"知识是否真的进了技能"，
看 `skill_binding_check.py`（它按当前技能名 + applied.json 核），不要按提案文件名核。
`2026-12-02/` 与 `2026-12-03/` 为空是正常的：那两天 `cycle.py` 产出 0 提案（台账可查）。
