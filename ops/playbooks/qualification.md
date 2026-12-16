# Playbook · 询盘资格（六条件，缺一项不进 SAQO）

> 口径来自 `AGENTS.md` 与 `08-execution/inquiry/*`：北极星是 SAQO，不是询盘条数。

1. **真人联系方式**（邮箱/电话可回，非一次性地址）
2. **ICP**：EV 充电/储能项目的业主、CPO、EPC、集成商、车队、物业
3. **市场**：在 22 国交付口径内（或明确可服务）
4. **需求**：功率段/场景/数量至少一项明确
5. **触发**：有时间表、预算、招标或已选址其一
6. **接受**：对方明确接受方案/报价方向

处理：
- 缺 1–2 项 → SAL，问清缺失项（一次问完，不来回）
- 6/6 → SAQO，`lead_lifecycle.py set <sid> saqo --value <usd>`
- 明确拒绝 → lost + 原因


## Lead Fit / Intent Score（2026-12-16，辅助销售分流）

只读工具：python3 scripts/metrics/lead_priority.py score <submission_id>；周期反馈：python3 scripts/metrics/lead_priority.py report --days 90。

- Lead Fit（ICP/市场/联系人/目标行业/产品线）与 Lead Intent（已确认需求/触发、量化项目范围、采购/时间信号）分别评分；每项显示组件、文本证据和缺失字段。
- 文本识别出的 CPO / EPC / Fleet / Distributor / Energy Project Owner 只是候选标签，必须人工确认；未知不是 False。
- 分值只供人工排序，不是 Deal Probability，不改变 new/MQL/SAL/SAQO 状态，不自动同步 CRM，也不能代替 SAQO 六条件。
- marketing consent 与销售资格完全独立，不得参与 Lead Fit / Intent。
- 只用 D1 生命周期账本的人工核验状态统计 SAL/SAQO/Won/Pipeline；待 intake review 记录不得进入销售反馈统计。
- 周期报告按 source content path、ICP segment、project category 和 lost reason 汇总计数；默认不计算转化率。样本少于 5 条时标为 descriptive_only。
- 内容反馈只作为内部选题/页面分析证据。R16 冻结期间不得据此修改网站或新增内容页。
