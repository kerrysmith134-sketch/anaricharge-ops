# GEO 8 周采样协议（2026-12-02 起）

## 为什么需要一份写死的协议
查历史发现：7 次采样挤在 13 天里（含同一天两次），之后断 5 天。
**间隔不均 → 中位数没有统计意义，也分不清"引用没变化"和"我们没采到"。**

## 协议
| 项 | 值 |
|---|---|
| 引擎 | Perplexity（单一引擎，不同引擎不可混算） |
| 查询集 | `08-execution/geo/query-set.json` 的 9 条（不得中途更换） |
| 节奏 | **每 7 天 1 次**，共 **8 次（8 周）** |
| 允许窗口 | 距上次 ≥**6.5 天**即可采（卡在整 168 小时会永远采不到） |
| 每次记录 | 每查询 cited/mentioned + 被引来源域名（`per_query` 字段） |

## 表达优化纪律（一次只上一种）
GEO 改动必须**单变量**：一轮只改一类表达（例如只加数值表，或只改 H2 为问句），改完观察 ≥2 周。
理由：同批上多种改动 → 无法归因，等于又制造一次"11 月批量改标题"的教训。
记录方式：每次改动写进 `08-execution/geo/<日期>-change.md`，含改了什么、基线被引次数、观察窗口。

## 判定（8 次采样后，二值不看比例）
| 结果 | 结论写法 |
|---|---|
| **≥2 次被引** | "开始被引" → 转入归因：哪类查询/页面被引、来源是谁 |
| 0–1 次 | "8 周内未观测到稳定被引（n=8，不足以否定）" |
| **禁止** | "GEO 无效"/"AI 不引用我们"/"某查询从不被引" |

理由：有效样本量 = **采样次数（8）**，不是 查询数×次数（72）。
见卡 `correlated_observations_inflate_n`（Hanley & Lippman-Hand 1983）。

## 谁在跑
- 档位 #29（GEO / AI 可见度）本应负责，但它的提示词**没有点名 `geo-ai-visibility` 技能**（见 `2026-12-skill-loading-gap.md`）
- 在排期未改之前：**知识循环的 goal 轮次在到期时补采**（用下面的检查器判断）
- 排期改动需用户批准，不在本协议范围

## 检查器
```bash
python3 scripts/knowledge/geo_cadence.py          # 该不该采
python3 scripts/knowledge/geo_cadence.py --json
```
当前状态（2026-12-02 实跑）：
```
已采样 7/8 次 · 剩余 1 次
上次 2026-12-02T04:07:30（0.3 天前）· 门槛 6.5 天
累计被引 1 次（有效样本 = 7，不是 63）
⏳ 还不该采，最早 2026-12-08 16:07
```

## 采样命令

**第 8 次（已于 2026-12-05 完成，14 条、被引 3，含 per_query）**（2026-12-02 加的硬要求）：
```bash
python3 scripts/metrics/geo_ai_layer.py --per-cluster 1 --save-answers
python3 scripts/metrics/flywheel.py snapshot
python3 scripts/knowledge/geo_ledger_check.py     # 必须 ✅（缺 per_query 会报）
```
理由：7 次历史采样里只有 1 次有 per_query —— 其余只能算"次数"（7），
算不出"查询级命中率"（63）。第 8 次若再缺，8 周协议就只剩"7 次里被引 1 次"这一句话。
```bash
python3 scripts/metrics/geo_ai_layer.py --per-cluster 1
python3 scripts/metrics/flywheel.py snapshot       # 写历史（含 per_query）
```

## 边界
- 只测 Perplexity；ChatGPT/Gemini/AI Overviews 未纳入（缺稳定脚本）
- 11-26 那次被引无细节（历史只存计数），仍计入 1 但无法归因
- 8 次采样只能给方向，**不能给趋势线**

## 2026-12-03 就绪检查（12-08 前）
`perplexity.ai/search?q=` 直达 URL 已取不到回答正文（只渲染侧栏）→ **第 8 次采样有失败风险**。
处理顺序写在 `reports/2026-12-03-geo-sampler-readiness.md`：
标准命令 → 手动输入路径 → 如实记录失败（不写空记录、不造 per_query）。

## 人工采样路径（12-08，脚本失效时的正式备用）
1. 打开 `knowledge/data/geo-answers-2026-12-08.md`（**20 条查询**：cost/grid/market/product 各 5 条 + 记录表）
2. 在自己的 Chrome 里逐条跑 Perplexity，填 `cited_our / mentioned_our / top_domains`
3. 入库：
```bash
python3 scripts/knowledge/geo_manual_ingest.py --dry   # 先看会写入什么
python3 scripts/knowledge/geo_manual_ingest.py         # 真写入（含 per_query）
python3 scripts/knowledge/geo_ledger_check.py          # 必须 ✅
```
**规则**：空行=没跑，不入库；填了几条算几条（<5 条标 `partial`）。

## 前置指标：检索存在性（2026-12-05 加）
正式采样前先跑一次**检索存在性**：用搜索工具批量跑 10 条查询，看返回来源里有没有我们的域名。
- **检索存在性 = 0 时，AI 引用不可能 > 0**（前置条件，不是替代指标）
- 只记「本批有没有」，不做逐条归因
- 记录在 `knowledge/data/geo-retrieval-<日期>.md`，**不进 AI 引用台账**（口径不同）

2026-12-05 实测（cost/grid 两批 13 条）：**我们未出现在来源里**；
同为中国出口商的 aswanenergy.com 出现 → 说明不是"外国站垄断"。

## 排期档与门槛的冲突（2026-12-05 发现）
GEO 排期档为周二/周四 14:00 北京。若某次距上次采样 <6.5 天，**该档会被 `geo_ai_layer.py` 的节奏守卫拒绝**。
做法：**让它拒绝**，用下一个档位（周四）采样；**不要 `--force`、不要调低门槛**——那是拿协议迁就日历。
12-08 即属此例（周二档 6.16 天 → 实际采样落在 12-10 周四，8.16 天）。
