# 队列 11 页的查询类型预检（2026-12-04，执行前）

## 目的
在 12-13 执行前，先知道每页的曝光主要来自什么类型的查询——
这样 12-28 判定时能区分「标题没接住意图」与「点击被 AI 概览/导航查询吸走」。

## 实测（GSC page+query，2026-11-05~12-02）

| 页 | 组 | top 查询类型 | top 查询 |
|---|---|---|---|
| /blog/ev-charging-revenue-share-hotels-parking | 主判 | other/intent/intent | parking lot ev charging statio… |
| /products/ | 品牌 | brand×3 | anariev.com |
| /products/fora | 主判 | other×3 | 480/1200（型号查询）|
| /blog/ev-charging-station-feasibility-checklist | 主判 | other×2 | ev charging feasibility study |
| /cost/ | 主判 | other/intent/intent | `site: "the"`（噪音）|
| /turnkey/anari-os | 品牌 | brand×3 | anariev.com |
| /blog/buying-ev-chargers-from-china | 主判 | other/intent/other | 2025 pitfall guide for buying… |
| /tools/charger-selector | 品牌 | brand×3 | anariev.com |
| /markets/israel | 主判 | other×2 | israel ev |
| /blog/ev-charging-station-franchise | 品牌 | brand | anariev.com |
| /blog/ev-charging-carbon-credits-lcfs | 主判 | **intent**/other/other | how to monetize ev charging cr… |

## 判读
- **主判 7 页里 6 页 top 查询是长尾意图型**（`other`）→ 改 title 有效，正是实验要测的
- **1 页（carbon-credits-lcfs）top 查询是问句型** → 点击可能被 AI 概览吸走，
  12-28 若该页零点击，**不能算作标题失败**
- 品牌 4 页 top 查询全是 `anariev.com` → 印证品牌组不判定的决定
- `/cost/` 的 `site: "the"` 与 `/products/fora` 的 `480/1200` 是噪音/型号查询，不作依据

## 决定：**不再排除任何页**
虽然 carbon-credits-lcfs 的问句属性会拉低该页点击上限，但：
1. 主判已从 8 降到 7，再降 → 统计力从 55% 继续下滑
2. 该页仍可能通过标题改善点击（问句也需要好标题）
3. 判读规则已能处理（query_mix 工具 + 卡 high_position_zero_clicks_serp）

**把它写进判读备注，比再删一页更合适。**

## 12-28 用法
```bash
python3 scripts/knowledge/cohort_query_mix.py --start 2026-12-13 --end 2026-12-26
```
若整体 FAIL/INSUFFICIENT，先看该输出：问句型页零点击不算补丁失败。
