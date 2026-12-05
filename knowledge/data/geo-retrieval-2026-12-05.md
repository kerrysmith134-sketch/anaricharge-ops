# 检索存在性检查（2026-12-05，GEO 前置指标）

## 这是什么 / 不是什么
- **是**：用搜索工具批量检索 20 条 GEO 查询，看 `anaricharge.com` / `anariev.com` 是否出现在**返回的来源列表**里
- **不是**：AI 引用（Perplexity/Google AIO 的回答级引用）。两者相关但不等价：
  在被检索到的来源里才可能被 AI 引用；没进来源列表，几乎不可能被引用

**记法**：只记「本批来源里有没有我们的域名」，不做逐条归因（工具返回是合并的）。

## 第 1 批（cost + grid，10 条查询）
查询：120kW 站成本 / DC 每 kW 价格 / 商业场地成本 / 60kW 价格 / 变压器升级成本 /
无电网升级装桩 / 高温降额 / 沙漠 45°C / 受限容量方案 / 储能削峰

| 项 | 结果 |
|---|---|
| 我们的域名出现在来源里？| **否** |
| 来源里的主要域名（前 8）| pilotenergystorage.com · patsnap.com · aswanenergy.com · chargerigs.com · l-charge.net · cn-newcom.com · ieee.org · sciencedirect.com |
| 观察 | 同为中国厂商的内容站（aswanenergy / cn-newcom）**出现了**，我们没出现 |

## 第 2 批（cost + grid 混合，10 条）—— 与第 1 批有重叠
| 项 | 结果 |
|---|---|
| 我们的域名出现在来源里？| **否** |
| 新增域名 | allafrica.com · accio.com · elintacharge.com · beamforall.com · ieeexplore |

## 初步结论（方向性，不是判定）
1. 在成本/并网这两簇查询上，**我们的页面没有进入检索来源**——这与 GSC 上「位次 19–28」一致
2. **同为中国出口商的 aswanenergy.com 出现了** → 说明这类中文厂商站能被检索到，**不是"外国站垄断"**
3. 这条前置指标可以在 12-08 采样前重复跑：**检索存在性为 0 时，AI 引用不可能 >0**

## 边界
- 工具返回合并了多条查询，无法逐条归因
- 单次检索 ≠ 多引擎共识
- 不记入 `geo-citations-ai-history.jsonl`（那是 AI 引用台账，口径不同）

## 第 3 批（50kW 专属查询，3 条）
查询：`50kw dc charger price` / `50 kW DC fast charger installation cost` / `how much does a 50kw dc fast charger cost installed`

| 项 | 结果 |
|---|---|
| 我们的域名出现在来源里？| **否** |
| 来源主要域名 | accio.com · pilotenergystorage.com · alibaba.com · gohoslf.com · **made-in-china.com** · springer.com · chargerigs.com · monta.com |
| 关键观察 | **这 3 条查询正好命中我们 `/blog/50kw-dc-charger-installation-cost`（已答案型：50 个价格点）** —— 它**依然未被检索** |

## 对假设的修正（重要）
第 3 批是**判别性证据**：
- 该页已经具备「答案型」特征（问题相关标题、11.8k 字、50 个价格点）
- **却仍然没有进入检索来源** → **「形态」不足以解释检索缺失**
- 更强的候选解释：**域权重/外链/站点整体可信度**，或平台型域名（alibaba / made-in-china）天然占位

**因此：把「改形态」当作 GEO 的主要手段，可能投入产出很低。**
