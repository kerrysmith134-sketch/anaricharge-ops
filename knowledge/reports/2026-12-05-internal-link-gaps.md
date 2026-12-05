# 内链缺口与建议来源（2026-12-05，解冻后执行用）

> 为什么做这个：12-05 结论「标题优化见底」→ 位次 11–30 的页只能靠内链推。
> 站内原来没有「每页入链数」产物（`audit-inbound-links.js` 只到页面族级）。

## 方法
1. 扫 `site/**/*.html` 全部 `<a href>` → 统计每个站内路径的入链页数
2. 与最新 GSC（28 天）join：**位次 11–30 且展示 ≥20** 的页 = 优先目标
3. 目标按「入链少 × 展示多」排序
4. 每个目标给 3 个建议来源：**全站展示 ≥100 或有点击**、当前未链到目标、同族优先

## 结果（前 12）
  扫描 337 页 · 站内目标 702 个
  GSC：gsc-20261205.json · 窗口 2026-11-05~2026-12-02
  位次 11–30 且展示 ≥20 的页：36 个（按入链少→多排序）

  入链   4 · 展示   45 · pos  13.7 · /markets/turkey
        ← 建议从 /markets/indonesia（同族）
        ← 建议从 /markets/sri-lanka（同族）
        ← 建议从 /markets/mexico（同族）
  入链   4 · 展示   30 · pos  11.4 · /markets/azerbaijan
        ← 建议从 /markets/indonesia（同族）
        ← 建议从 /markets/sri-lanka（同族）
        ← 建议从 /markets/mexico（同族）
  入链   4 · 展示   29 · pos  11.2 · /markets/sri-lanka
        ← 建议从 /markets/indonesia（同族）
        ← 建议从 /markets/mexico（同族）
        ← 建议从 /markets/brazil（同族）
  入链   4 · 展示   28 · pos  11.1 · /markets/vietnam
        ← 建议从 /markets/indonesia（同族）
        ← 建议从 /markets/sri-lanka（同族）
        ← 建议从 /markets/mexico（同族）
  入链   4 · 展示   23 · pos  14.1 · /regulations/uae
        ← 建议从 /regulations/eu-afir（同族）
        ← 建议从 /regulations/uzbekistan（同族）
        ← 建议从 /regulations/czechia（同族）
  入链   6 · 展示  284 · pos  11.3 · /blog/how-to-start-a-mobile-ev-charging-business
        ← 建议从 /blog/ev-charging-franchise-kenya（同族）
        ← 建议从 /blog/ev-charging-station-maintenance（同族）
        ← 建议从 /blog/dc-fast-charger-maintenance-cost（同族）
  入链   6 · 展示   41 · pos  11.8 · /markets/pakistan
        ← 建议从 /markets/indonesia（同族）
        ← 建议从 /markets/sri-lanka（同族）
        ← 建议从 /markets/mexico（同族）
  入链   6 · 展示   38 · pos  12.0 · /blog/ev-charging-revenue-models
        ← 建议从 /blog/how-to-start-a-mobile-ev-charging-business（同族）
        ← 建议从 /blog/ev-charging-franchise-kenya（同族）
        ← 建议从 /blog/ev-charging-station-maintenance（同族）
  入链   6 · 展示   24 · pos  19.7 · /markets/finland
        ← 建议从 /markets/indonesia（同族）
        ← 建议从 /markets/sri-lanka（同族）
        ← 建议从 /markets/mexico（同族）
  入链   6 · 展示   21 · pos  13.4 · /markets/oman
        ← 建议从 /markets/indonesia（同族）
        ← 建议从 /markets/sri-lanka（同族）
        ← 建议从 /markets/mexico（同族）
  入链   6 · 展示   20 · pos  19.2 · /blog/ev-charging-dealership
        ← 建议从 /blog/how-to-start-a-mobile-ev-charging-business（同族）
        ← 建议从 /blog/ev-charging-franchise-kenya（同族）
        ← 建议从 /blog/ev-charging-station-maintenance（同族）
  入链   7 · 展示   45 · pos  25.8 · /blog/how-to-start-an-ev-charging-station-business-2
        ← 建议从 /blog/how-to-start-a-mobile-ev-charging-business（同族）
        ← 建议从 /blog/ev-charging-franchise-kenya（同族）
        ← 建议从 /blog/ev-charging-station-maintenance（同族）

  说明：『建议来源』只是候选（展示高 + 未链接到目标 + 同族优先），锚文本仍需人工写；内链改动属站点内容，需解冻后走 publish 流程。


## 执行说明（解冻后）
- 内链改动属站点内容 → 需走 `publish.sh` 四道门禁 + 部署
- **12-13~12-26 期间不要动第一批 11 页**（观察窗）
- 锚文本要具体（含目标词），不要统一「了解更多」
- 本轮**不改站**，只出清单
