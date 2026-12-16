# Google 算法更新监测 · 2026-12（团队版）

> 用于 weekly review 的固定一节：**每次更新 48h 内回答"是否影响我们"**；不能只贴新闻。
> 数据源：Google Search Status Dashboard + Marie Haynes / SEJ 复盘 + 自己 GSC。

| 日期（PT） | 更新 | 类型 | 我们的影响（待做/已做） |
|---|---|---|---|
| 11-10 → 11-24 | **November 2026 core update**（Panda-style） | 核心 | **周展示 12-01 后掉头；12-07~13 点击 −52%**。暴露面：30 天 250 新 HTML + 145 翻译页 |
| 11-12 | Gemini 4 Hydrogen 全球 | AI 搜索 | 多段问题/query fan-out → "是什么"类被摘要截流（假说，未单独验证） |
| **12-08 → 12-09** | **December 2026 spam update**（~28h） | 垃圾 | 12-09 日点击 0-1；12-11 位次 25.8 → 12-13 **33.1** |
| 12 月待发 | **December 2026 core update**（已预告） | 核心 | 更长/更复杂问题 + 个性化 → "Do intent"；**未发生，风险待命** |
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


---

## 2026-12-16 官方时间线校正与因果边界

本附录优先于上文较早的“待发”表述；旧表保留作历史记录，不再作为当前状态。

| 事件 | 官方时间 | 截至 2026-12-16 的状态 | 运营解释 |
|---|---|---|---|
| November 2026 Core Update | 2026-11-10 至 2026-11-24 | 已结束 | 与站点下滑重叠，但不能单独归因 |
| December 2026 Core Update | 2026-11-24 07:02 PST 开始 | 12-16 02:00 PST 官方状态页仍标 Active | 不是“12 月待发”；继续记录窗口 |
| December 2026 Spam Update | 2026-12-08 00:29 至 2026-12-09 04:45 PST | 已完成 | 不等于本站受到人工处罚，也不能仅凭日期吻合确定因果 |

官方状态：
- https://status.search.google.com/
- https://status.search.google.com/incidents/heo3hA3QQ3rnMjqxFW5z

### 需要纠正的旧表述
- “Panda-style”没有找到 Google 官方依据，不应继续使用。
- “December 2026 Core Update 待发”已经过期；官方状态页显示它在 11 月 24 日启动。
- “Core / Spam update 导致本站下滑”不能写成确定结论；目前只能写时间相关性与待验证假说。

### 诊断纪律
区分成熟旧页损失、新页组合变化、品牌/非品牌需求、页面×查询意图、SERP 零点击、AI 引用活动、索引/canonical/抓取和 CWV、以及 D1/SAL/SAQO/Pipeline。不要用单日点击或全站平均排名作算法因果证据。Google AI Search 使用核心 Search ranking 与索引检索，可能 query fan-out；无需 AI 专用 Schema。R16 冻结期只做诊断和允许的修复。
