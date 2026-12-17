# Google 算法更新监测 · 2026-12（团队版）

> 用于 weekly review 的固定一节：**每次更新 48h 内回答"是否影响我们"**；不能只贴新闻。
> 数据源：Google Search Status Dashboard + Marie Haynes / SEJ 复盘 + 自己 GSC。

| 日期（PT） | 更新 | 类型 | 我们的影响（待做/已做） |
|---|---|---|---|
| 11-10 → 11-24 | **November 2026 core update**（Panda-style） | 核心 | **周展示 12-01 后掉头；12-07~13 点击 −52%**。暴露面：30 天 250 新 HTML + 145 翻译页 |
| 11-12 | Gemini 4 Hydrogen 全球 | AI 搜索 | 多段问题/query fan-out → "是什么"类被摘要截流（假说，未单独验证） |
| **12-08 → 12-09** | **December 2026 spam update**（~28h） | 垃圾 | 12-09 日点击 0-1；12-11 位次 25.8 → 12-13 **33.1** |
| **12-02 → 约 12-23** | **December 2026 core update**（Google Status Dashboard；最多约 3 周 rollout） | 核心 | 12-02 已开始；12-09～12-15 的 7d 下滑发生在 rollout 中，不可单独归因于本次更新 |
| 12-02 | Quality Rater Guidelines 更新（"Do" intent） | QRG | 只回答"是什么"的页面价值下降 → 用 Q3 2-scroll / 工具 |

## 判断（2026-12-15）
- **最可能主因**：11 月核心更新（scaled content）→ 12-8 spam 更新叠加 → 12-11 起位次崩塌
- **能证实的**：时间吻合（11-24 结束 → 12-01 展开始掉）；暴露面吻合（30 天 250 新 HTML）
- **不能说死的**：这是全局更新，不能证明"全部由它造成"；也不能证明"我们被惩罚"（core update 不是 penalty）
- **我们要做的**（已在 v8 目标里）：
  1. 冻结扩页（R16，12-15~01-05）
  2. 105 页 noindex（已上线）
  3. 12-22 看止跌 / 01-05 看恢复（周曝光 ≥3,800）
  4. 不把"改标题"当主手段（12-11 已判 close）
  5. 解冻后：先做**质量/utility 对比**（工具/实测数据/案例），不批量产"是什么"型文章

## 下次巡检（12-22）要带的数字
- weekly_series 最近 2 周（曝光/点击/CTR/位次）
- 0 展示页数（是否又长回来）
- 新增 HTML 数（应 = 0，冻结）
- `freeze_check.py` exit code

## 2026-12-16 08:35 PST 官方补发：December 2026 core update **12-02 开始，rollout 最长 3 周**
Google Search Status Dashboard（incident `AXrqxXXdtSjj3672ux7X`）在 12-16 才承认：
**"Released the December 2026 core update on December 2, 2026 … The rollout may take up to 3 weeks to complete."**
→ 预计持续到 **约 12-23**。我们 12-02 之后的下跌（含 12-09~12-15 的 7 天 −28% 曝光）发生在这次 core update 的 rollout 内。
→ **12-22 的"止跌裁决"在 rollout 中间 → 不能作为定论**。改为 12-24~12-26 观察 + 01-05 复看（周曝光 ≥3,800）。
→ 行动：rollout 结束前**不改站**（避免边治边伤 / 混淆读数）。

## 2026-12-17 根因复核（覆盖 12-15 归因）

- Google Search Status Dashboard 12-16 更新：December 2026 core update 于 12-02 开始，rollout 最长 3 周（约至 12-23）。因此 12-02～12-15 的下降窗口与 rollout 重叠；12-08～09 spam update 也是同期混杂因素。
- GSC 页面维度 7d vs 7d：12-02～08 clicks 21 / impressions 4,008 / CTR 0.52% / weighted position 21.06；12-09～15 clicks 8 / impressions 2,887 / CTR 0.28% / weighted position 26.07。该报告未保留本轮要求的 pull timestamp/dataState/raw JSON path，本轮未重新拉 API；不得将其写成 fresh T+2。
- `/blog/` 页面族贡献约 756 impressions 下跌（约 63%），但不同页面呈现不同问题：有的位次深（如 load-management / OCPP guide），有的位次尚可却 CTR/需求下滑，有候选蚕食（AFIR 两页）。必须页面级分类，不可统一改标题。
- 近 30 天 250 个新 HTML（其中 145 翻译页）是质量与规模化风险暴露，不是已证明惩罚的因果证据；Google 更新亦不是单一确定原因。需要 rollout 后固定成熟页队列的 T+2 数据和 query/page 对照。
- 12-15 的 105 页零展示 noindex 清理发生在本轮初始下滑之后，不是始发原因；但误伤商业产品/价格/合作/案例/工具资产，需解冻后逐页复核。零展示不再可作为自动 noindex 规则。
- 本轮行动：不扩页、不批量改标题、不做 301、不碰 11 页实验；12-24～26 读 rollout 后趋势，12-28 判 11 页预注册实验，R16 冻结至 2027-01-05。
