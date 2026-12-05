# GEO 归因：被引的是「窄页」，不是「大 hub 页」（2026-12-05）

## 被引的 3 条查询 → 2 个页面
| 查询 | 被引页面 |
|---|---|
| how much does a 120 kW DC fast charging station cost | `/cost/120-kw-dc-fast-charging-station` |
| modular DC charger upgrade 120 kW to 480 kW | `/cost/120-kw-dc-fast-charging-station` |
| EV charging installation cost transformer upgrade | `/blog/transformer-upgrade-ev-charging`、`/blog/ev-charging-grid-connection-cost` |

## 页面结构对比（实测）
| 页面 | 是否被引 | 字数 | `$` 数 | kW 数 | 表格 | 问句 H1 |
|---|---|---|---|---|---|---|
| `/cost/120-kw-dc-fast-charging-station` | ✅ ×2 | 6,266 | 4 | 44 | 1 | **是**（What does a 120 kW … cost?）|
| `/blog/transformer-upgrade-ev-charging` | ✅ | 25,681 | 32 | 23 | — | 否 |
| `/blog/ev-charging-grid-connection-cost` | ✅ | 13,999 | 32 | 9 | — | 否 |
| `/cost/`（hub）| ❌ | 10,776 | 4 | 81 | 2 | 否 |

## 结论：**决定被引的不是长度、不是数字密度，是「查询—页面」的窄匹配**
- 被引页各自**恰好就是那条查询的对象**：120 kW 站（功率精确）、变压器升级、并网成本
- hub 页 `/cost/` 覆盖 20–1200 kW 全部功率段 → 对任何**具体**查询都"不够专"
- 数字密度解释不了：被引的 120kW 页 `$` 数（4）与未被引的 hub（4）相同

## 这意味着什么（策略修正）
| 之前（12-05 上午）| 现在 |
|---|---|
| 认为被引靠「长 + 数字多 + 表格」| 被引靠**一个页只回答一个具体问题** |
| 计划把 `/cost/` hub 改成答案型 | hub 改造成本高、且与"窄匹配"相悖 |
| — | **应新增窄页**（每个功率段/每个成本项一页），而非重写 hub |

## 可执行动作
1. **优先建窄页**（对齐决策 #15「参数型页面立项」）：按功率段（60/120/240/360/480 kW）与成本项（变压器/土建/许可/并网）各一页
2. 窄页 H1 直接写成**该查询的问句**（120kW 页的 H1 就是范例）
3. **不重写** `/cost/` hub（它在第一批观察窗内，且改造收益低于新增窄页）
4. 复测：下一轮 Perplexity 采样（8 周协议已结束，改为按需复测）看新增窄页是否被引

## 边界
- n=3 条被引查询、2 个页面；**单引擎**（Perplexity 层；web_search 层同日 0/4）
- "窄匹配"是**最简解释**，未能排除「这几页恰好被外链/抓取更好」等混淆因素
- 被引 ≠ 点击：GSC 上这些页的点击未验证（Perplexity 引用不带可归因点击）
