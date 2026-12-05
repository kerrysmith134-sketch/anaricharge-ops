> ⚠️ **2026-12-05 补充**：发现「内链权重」是与本假设并列的强混淆（三个被引页入链都在全站前 11%）。
> **v4（`preregistration-geo-inbound-links.md`，只加内链、不改内容）是主实验**，本 v3 为次。
> 本实验建页时也会给 ≥10 条内链，但仍是「新内容 + 内链」双变量，故降为次。

# 预注册：GEO「窄页」实验（v3，2026-12-05；执行不早于 2026-12-13）

> 取代 v2（`preregistration-geo-answer-shape.md`，把 hub 改答案型）——v2 假设被同日数据推翻。

## 依据（2026-12-05 的 8 周协议第 8 次采样）
| 事实 | 值 |
|---|---|
| 被引查询 | 3 条（120kW 成本 ×2、变压器升级、并网成本）|
| 被引页面 | 全是**窄页**：`/cost/120-kw-...`、`/blog/transformer-upgrade-...`、`/blog/ev-charging-grid-connection-cost` |
| hub `/cost/` | **未被引**（尽管 10,776 字、2 张表）|
| 数字密度 | 被引 120kW 页 `$` 数 = 4，与未被告被引的 hub 相同 → **密度解释不了** |

→ 假设：**一个页只回答一个具体查询，才可能被 AI 当作该查询的答案来源。**

## 第一项干预：补 50 kW 成本页（`/cost/50-kw-dc-fast-charging-station`）
理由（本地数据）：
- `cost/` 下已有 **12 个功率段**（20/30/40/60/90/120/160/180/200/240/360/480），**唯独缺 50 kW**
- GSC 查询维度（仅覆盖约 30% 曝光）里已有 **6 条 50kw 变体**：`50kw dc charger price`、`50kw charging cost`、
  `50 kw dc charger price`、`50kw dc fast charger cost`、`50kw dc fast charger price`、`50kw ev charger price`
- 现有 `/blog/50kw-dc-charger-installation-cost` 是**长文博客**（50 个价格点），不是"该查询的专属答案页"

## 干预内容（单页，复制被引页结构）
1. **H1 = 查询原句**：`What does a 50 kW DC fast charging station cost?`（对齐被引 120kW 页的 H1 形态）
2. 结构复制 `/cost/120-kw-dc-fast-charging-station`：分项成本表（设备/土建/并网/调试）+ 功率段对照 + FAQ schema
3. 数字**全部取自 `ops/fact-library.json` 或站内已核页面**，不新增未核数字
4. **内链 ≥10 条**（控制混淆）：从 `/cost/` hub、`/blog/50kw-...`、`/blog/dc-fast-charger-maintenance-cost`、`/blog/transformer-upgrade-ev-charging`、`/blog/ev-charging-grid-connection-cost`、`/products/pales`、`/depot/` hub、`/markets/` 相关国别页等各加 1 条。
   **为什么 ≥10**：被引的 120kW 页入链 23，而其它窄页只有 5–13——入链是「窄匹配」之外的强混淆项。只有把入链拉到中上水平，才能检验窄匹配本身。
5. **不动** `/blog/50kw-...`（保留长文，避免自我蚕食；锚文本区分“成本表” vs “安装成本指南”）

## 测量（主 + 副）
| 层 | 指标 | 工具 | 时点 |
|---|---|---|---|
| 主 | **Perplexity 层被引**：跑 6 条 50kw 查询，看新页是否进入来源 | `geo_ai_layer.py --ids`（按需，非 8 周协议）| 建页后 +14 / +28 天 |
| 副 | GSC 该页展示/点击 | `gsc_pull.py` | 建后 28 天 |

## 判据
- **PASS**：28 天内 ≥1 条 50kw 查询把新页列入来源
- **部分**：进了来源但 GSC 零展示（说明只对 AI 有效）
- **FAIL**：0 条被引 且 GSC 零展示 → 窄页假设不成立，回到"外链/域权重"假设
- **不做**：不因 FAIL 而再建 5 个窄页（止损优先）

## 边界
- n=1 页、6 条查询、**单引擎**（Perplexity；web_search 层此前 0/4）
- 新页与既有 `/blog/50kw-...` 存在**蚕食风险**（同主题两页），需 28 天后看两页展示是否互相挤压
- 50 kW 在非洲/中东是主流商用功率段 → 这条实验同时有商业价值

## 前置条件
1. 冻结结束（2026-12-12 之后），且 **不早于 12-13 队列执行完成**
2. 不与第一批 11 页冲突（本页为新建，不在队列）
3. 发布走 `publish.sh` + 同轮部署 + 线上 200 核对

## 止损
建页 ≤3 小时；28 天 0 被引 → 不再扩建窄页，转外链假设。
