# 零点击的第一大原因不是标题，是 SERP 形态（2026-12-04）

## 证据：位次 1.5–4.8 却零点击的查询
从 28 天 GSC 查询维度里筛「展示 ≥30 · 位次 ≤5 · 点击 0」：

| 展示 | 位次 | 查询 |
|---|---|---|
| 198 | 3.3 | `anariev.com` |
| 114 | **1.8** | `who pays for transformer upgrades required for a new dev...` |
| 90 | **1.6** | `anariev.com alternatives` |
| 46 | 4.6 | `anari ev charging` |
| 34 | 4.3 | `anari charger` |
| 32 | **1.5** | `how to manage ev charging service contracts?` |
| 30 | 4.8 | `anari energy` |

合计 **544 展示（5.4%）**。

## 关键推论
**位次 1.5–1.8、零点击——标题/描述再改也解释不了这个现象。**
最可能的两个原因：
1. **AI Overview / 富结果直接给答案**（`who pays for transformer...`、`how to manage ev charging service contracts?` 这类问句尤其典型）
2. **品牌导航查询**：用户看到品牌名，直接去官网/App，不点搜索结果（`anariev.com`、`anari ev charging`）

## 这修正了我上一轮的判断
上一轮我写「前三页 946 展示零点击 ⇒ 标题与意图不匹配」。
**现在看：至少其中一部分是高排名但被 SERP 特性吸走点击**，改 title 不会有效果。

正确做法是**分开处理**：
| 类型 | 例 | 该做什么 |
|---|---|---|
| AI 概览吸走 | `who pays for transformer...`（pos 1.8）| **GEO**：确保被 AI 正确引用（我们已经拆了 cited/mentioned 两个指标）|
| 品牌导航 | `anariev.com`（pos 3.3）、`anari ev charging` | 什么都不用做；品牌词 CTR 无意义 |
| 真·标题问题 | 位次 9–13、展示高、点击 0、**且查询是长尾意图词** | 才改 title（第一批 11 页正在测）|

## 对第一批实验的影响（重要）
第一批 11 页的判据是 **点击 ≥6**。
若某些页的曝光主要来自 AI 概览型查询，**点击天花板被外部限制**——
这不是补丁失败，是 ③ 里“外部因素”的实证。

**建议保留此记录**：12-28 若 FAIL，先查该页的查询类型，不要直接判“公式无效”。

## 方法边界（必须说）
- 我们**无法直接确认**某条查询是否出现 AI Overview（GSC 不提供该字段）
- 上面的判断是「位次 ≤5 + 零点击」的推断，不是直接观测
- 查询维度本身被匿名化（可见查询只覆盖约 30% 展示：3,876 / 10,076）
