# 专业能力学习与团队进化机制 · 交付证据（2026-12-15）

> Goal: ①七大领域权威知识 → skill 卡片；②可复跑月度摄取→蒸馏→提案→验证→迭代闭环；
> ③真实数据验证 skill 升级对 KPI（自然搜索点击/询盘/SAQO）的影响并持续迭代。

## ① 知识资产（已有）

| 项 | 数量 | 证据 |
|---|---:|---|
| 原理卡（含 claim/conditions/falsifier/source/action/metric/skill_target）| **131** | `knowledge/cards/2026-12.json`（validate：0 问题） |
| 七域覆盖 | 7/7 | seo_geo 48 · online_marketing 29 · site_building 13 · link_building 12 · ads 10 · social 10 · keyword_strategy 9 |
| 书 | **55**（core 19 / extended 17 / skip 14）| `knowledge/books.json` |
| 来源注册表 | 114 条（A 36 / B 54 / C 20）| `knowledge/sources_110.json` |
| 已落 skill | **21 skill / 218 条卡绑定** | `knowledge/applied.json`（.agents/skills 优先） |

## ② 可复跑闭环（全部脚本 + 排期）

```
摄取 (ingest.py / weekly_ingest.py)
  → 原理卡 (cards.py validate + rebuild_sections.py)
  → skill 提案 (propose.py → knowledge/proposals/<date>/)
  → 应用 (propose.py --apply；只追加)
  → 基线 (baseline.py → knowledge/baselines/<date>.json)
  → 验证 (verify.py；到期 12-28；--current-window 不重叠 / --confounds / 重叠守卫)
  → 归因 (attribution_ledger.py + experiments/registry.json)
  → 采用度 (skill_adoption.py → knowledge/skill-adoption.json)
  → 回滚 (verify.py --rollback → knowledge/reports/rollback-plan.md)
```
- **月度排期**：知识循环（每月 1 日 10:00 北京，滚动一域做透）
- **12-28 21:00 一次性验证排期**：`schedule-26543053`（不重叠窗口 + confounds + adoption）
- **月度清单**：`monthly_due.py` 已显示「采用度 / skill 升级验证到期」
- **台账**：`knowledge/LEDGER.jsonl` 16 轮 + interim 记录；`attribution_ledger.py check` ✅ 4 条一致
- 规则：AGENTS.md **R19**（产物写 `cards:`，run_log `--cards`）
- 检索：`card_search.py`（按关键词找卡）

## ③ 真实数据验证

- 基线 `knowledge/baselines/2026-12-01.json`：GSC 28d 62 点击 / 8,795 展示 / 0.70% / 20.2 位 · 询盘 2 · SAQO 0
- **12-15 期中**：79 点击（+27.4%）/ 12,539 展示 / 0.63% / 22.15 位 · 询盘 2 · SAQO 1（$80k）
  → 数字过线但**窗口重叠 14 天 + 同期 core/spam/noindex/cohort 混淆 → `INCONCLUSIVE_OVERLAP`**，不判 PASS
- 实验登记：`skill-upgrade-2026-12-01`（running，judge_on 12-28）
- 采用度：**2/131 卡被引（1.5%）** → 12-28 PASS 不可归因；FAIL 需区分「质量差」vs「没人用」
- 正式判定：**12-28 21:00**（排期已建）

## 未完成 / 边界（诚实）

- 12-28 的最终 PASS/FAIL 与是否回滚：**待定**（排期已建，结果未出）
- 采用度 1.5% 低：`card_search.py` + `run_log --cards` + R19 是缓解措施；尚未看到 adoption 上升
- 「持续迭代」= 月度循环 + 12-28 验证档按排期会继续；机制不依赖本会话
