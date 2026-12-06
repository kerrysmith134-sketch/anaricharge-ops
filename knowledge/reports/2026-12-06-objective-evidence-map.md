# 目标证据地图（2026-12-06 21:5x）

> 逐条对照目标三部分，给出**可复跑的验证命令**与**当前证据**。用于任何人独立复核。

## ① 沉淀七大领域权威知识为可执行 skill 卡片
| 断言 | 验证命令 | 证据 |
|---|---|---|
| 七大领域都有卡 | `python3 scripts/knowledge/cards.py validate knowledge/cards/2026-12.json --layers` | 131 卡 · 7/7 域（seo_geo 48 · online_marketing 29 · site_building 13 · link_building 12 · ads 10 · social 10 · keyword_strategy 9）|
| 卡片有来源分级 | 同上 | A 51 · B 80 · C 0 |
| 每卡可证伪 | 同上（无 falsifier 直接拒） | 131/131 有 falsifier |
| 卡片进了技能 | `python3 scripts/knowledge/snapshot_skills.py --check` + applied.json 全量比对 | 218 条绑定 · 未渲染 0 |
| 书本/论文来源 | `grep -o '《[^》]*》' knowledge/cards/2026-12.json` | Chen & Koudas（论文）· McCarron《CITED》· Coombe《3 Months to No.1》等 |

## ② 可复跑的月度「摄取→蒸馏→提案→应用→验证」闭环
| 环节 | 命令 | 证据 |
|---|---|---|
| 摄取 | `cycle.py --month <YYYY-MM> --domains <域>` | 16 次循环台账 `knowledge/LEDGER.jsonl` |
| 蒸馏/卡校验 | `cards.py validate` | 131 卡 0 问题 |
| 提案/应用 | `propose.py --month … [--apply]` | applied.json 21 键 / 218 绑定 |
| 验证 | `cycle.py --verify` | 待验证 **3** 次（已剔除 13 次零应用循环）· 到期 12-28 |
| 定期体检 | `bash scripts/knowledge/weekly_checks.sh` | **40 项**（含网络版本）全绿 |
| 防退化 | 7 套反例自测 | 判定链 6/6 · 守卫 4/4 · 询盘两态 2/2 · 草案 4/4 · 批2逻辑 4/4 … |

## ③ 用真实数据验证升级带来 KPI 改善
| 实验 | 状态 | 判定工具 | 判定日 |
|---|---|---|---|
| 12-13 标题+摘要（11 页，含 5 页 h1）| **ready**（彩排：apply 11/11 · build ✅ · validate 420 页 0 error · tests 35/35）| `verdict_report.py` + `cohort_verdict.py` | **12-28** |
| 12-14 CTR 修复（6 页）| **planned**（6 页草案过门禁、无查重、h1/og 对齐）| `batch2_report.py` | **12-29** |
| 30 kW 内链 | **blocked**（补丁 `apply --check` 通过）| `experiment_stats.py` + 复采 | 解冻后 +14 天 |
| GEO 引用率地图 | running | `geo_citation_rates.py` | — |

**KPI 真值（当前）**：询盘 2 · SAQO 1（$80,000）· GSC 28d 70 点击 / 10,547 展示 / CTR 0.66%
**归因台账**：3 条 pending（12-28/29 判定后更新；不更新周检会报红）

## 结论（截至今日）
- ① **完成**（可复跑验证）
- ② **完成**（可复跑验证；2027-01-01 下一次自动运行）
- ③ **未完成且不可提前完成**：两个实验的窗口在 12-13~12-27，判定日 12-28/29。**这是时间约束，不是能力/资源阻塞**

## 复核方式（任何人 5 分钟可做）
```bash
bash scripts/knowledge/weekly_checks.sh          # 40 项
python3 scripts/knowledge/objective_status.py    # 三部分现状
python3 scripts/knowledge/experiments_registry.py --due
python3 scripts/knowledge/attribution_ledger.py list
```
