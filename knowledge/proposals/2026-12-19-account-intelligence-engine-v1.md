# Account Intelligence Engine v1 — 方案（kickoff）· 2026-12-19

> 状态：**已采纳默认决策 / Stage 1 手动试点进行中**（2026-12-19；候选研究已启动，尚无人核验）
> 前置：Mission v1（PR #20，merged `b77a066`）提供了 account → evidence → task → approval → receipt → commercial_result 的契约。
> 依据：`knowledge/reports/2026-12-19-ai-growth-army-operating-model.md` 的 Stage 1「Account-signal pilot」。

## 1. 目标（一句话）
把**可观察信号**变成**有证据的账户档案（AccountDossier）**和**可被 Mission v1 校验的 GTM Mission 草稿**，交给人审 → 人批 → 才进入执行。
v1 **只读**：不联系任何人、不写信、不写 D1/Brevo、不投钱、不改站。

## 2. 为什么现在做
- 商业反馈链路的真实读数：D1 ledger **2 条**（1 条 SAL Uruguay commercial-fleet-charging，1 条 SAQO $80k Sénégal public-dc-fast-charging）；`P1_COMMERCIAL_PROOF = 0`。
- 流量数据（GSC 曝光/点击）只能告诉我们「有人在搜」，**不能告诉我们哪个账户值得追**。
- Operating model 的 Stage 1 验收：每个账户必须有 `verified entity / trigger / buyer role / source / date / fit rationale / contact route / next action`。
- Mission v1 的 `account`（segment/markets/verification_status/evidence_ids）、`evidence`（sha256/verification_status）、`growth_tasks`（requires_approval/approval_scope）正好是这些字段的承载。

## 3. v1 范围（建议）
- **单一国家 + 单一 buyer segment** 的窄试点；
- 20–30 candidate accounts → 5–8 human-verified dossier → ≤3 条 validated Mission draft（`status: draft`）；
- 输出是文件（`ops/missions/` 草稿 + 一份 pilot 报告），**不是外联**。

## 4. 输入（只读）
| 来源 | 用法 |
|---|---|
| D1 询盘 / 生命周期 ledger | 真实 inbound 意向（当前 2 条）——优先账户候选 |
| GSC 页面/query 需求 | 只作「需求存在」旁证，**不当账户证据** |
| 公开信息：官网 / 新闻稿 / 招标（TED/UNGM/国采）/ 注册与融资公告 | 账户实体与 trigger 的主要证据 |
| 现有市场/法规/产品/案例资产 | fit rationale（需求匹配） |
| WAVE4 shortlist（media/editorial）| **不是**买家账户 → v1 不用 |

## 5. AccountDossier v1 数据模型（映射 Mission v1）
```json
{
  "account_id": "ACC-...", "name": "...", "domain": "example.com",
  "segment": "CPO|EPC|FLEET_OPERATOR|REGIONAL_INTEGRATOR|DISTRIBUTOR|ENERGY_COMPANY|PROJECT_OWNER|OTHER",
  "markets": ["SN"], "verification_status": "unverified|verified|disputed",
  "buyer_roles": ["operations", "procurement", "project owner"],
  "trigger": {"type": "tender|funding|expansion|inbound|...", "date": "YYYY-MM-DD", "source_url": "...", "summary": "..."},
  "fit_rationale": "...",
  "contact_route": "公开商务邮箱 / 官网联系表单 / 仅公开电话（不写个人隐私）",
  "next_action": "research | account_qualification | opportunity_brief | email_draft",
  "evidence": [{"evidence_id": "EVD-...", "evidence_type": "...", "source_url": "...",
                "captured_at": "...", "sha256": "...", "verification_status": "unverified|verified"}],
  "confidence": "low|medium|high（只是证据强度的标签，不是概率）"
}
```
→ 转 Mission：`account` + `evidence[]` + `growth_tasks[]`（v1 仅 `research` / `account_qualification` / `opportunity_brief` / `email_draft`，**不含** `email_send`）；`commercial_result.stage = "unknown"`、六条件 `null`（unknown ≠ false/0）。
→ 每条草稿必须 `python3 scripts/metrics/mission_contract.py validate <file>` 通过；`status: draft`。

## 6. 证据标准（硬门槛）
- **证据等级**：A = 官方/招标/注册/年报；B = 公司官网/新闻稿；C = 第三方媒体；D = 目录聚合页（**仅作线索，不算 verified**）。
- 每条 evidence 必须：可打开的 URL + `captured_at` + 内容 `sha256` + `observation`（≥10 字符）+ 类型。
- `verified` 需人核验（`verified_by` / `verified_at`）；**只有 D 级或单一来源 → 保持 unverified，不进入 proposed mission**。
- `rejected` 证据不可支持账户或任务；**unknown 不许写成 0/false**。

## 7. 引擎流水线（只读、可复跑）
```
signals（D1 / GSC / 公开招标与新闻）
 → candidate pool（去重：domain + 规范化名称；去抑制/黑名单）
 → 证据抓取（URL / 时间 / sha256 / observation）→ 等级
 → fit 评分（仅用于排序，不是成功率）
 → AccountDossier → Mission draft（validator 通过）
 → 人工 review（verified / rejected）
 → 人批 approval（之后才可能进 Stage 2 的 SDR 执行）
```
**不做**：自动发信、自动提交表单、自动加 CRM、写 D1、爬登录墙/付费墙。

## 8. 评分（透明门槛，不是概率）
- 硬门槛：实体可核（官网/注册）、至少 1 条**带日期的 trigger**、市场与 segment 符合 ICP、证据已核验、不在抑制名单。
- 排序维度 0–3：segment fit / market fit / trigger strength / evidence quality / 公开联系路径可得性。
- 只用于排下一轮 review 队列；**不输出"转化概率"**。

## 9. 试点建议（需要用户拍板）
| 选项 | 依据 | 说明 |
|---|---|---|
| **A. Sénégal — public DC fast charging（推荐）** | 现有唯一 SAQO：$80k · public-dc-fast-charging · Sénégal | 真实商机 + 市场小；可找 CPO / EPC / 项目业主 |
| B. Uruguay — commercial fleet charging | 现有唯一 SAL（来自 `/products/aquila`） | 车场/车队场景；体量小 |

**建议成功标准（2 週）**：20–30 candidates → 5–8 verified dossiers → ≥1 条通过 validator 的 Mission draft。
**Stop line**：2 週 <5 条 verified dossier → 停下复盘，不扩量。
**KPI**：verified accounts / dossiers reviewed / approved Missions；**最终仍看 SAL/SAQO，不看曝光或 AI 引用数**。

## 10. 护栏
- 不改站（R16 冻结到 2027-01-05）、不写 D1/CRM、不发信、不花钱、不改 schedule
- 只用公开信息；不放个人手机号/私人邮箱；遵守来源 ToS
- 无证据就不写；unknown 保持 null；任何 external_action 需 approval（Mission v1 强制）

## 11. 初始决策（2026-12-19 已确认）
1. 试点：**A — Sénégal public DC fast charging**。
2. 启动：**手动 pilot 优先**；在人工验证前不写自动化引擎。
3. 研究范围：公开官网、公共采购/招标、政府与监管/发展机构、项目业主/CPO 官网、可靠新闻；不访问登录墙/付费墙/封闭群组。
4. `verified_by`：由业务负责人/用户本人承担；研究人员或 Agent 仅搜集资料，不得自行标记 verified。
5. 本轮仅候选研究；不外联、不写 D1/CRM、不改站、不花费、不触发 Provider。

## 12. Stage 1 运行记录（2026-12-19）
- Candidate registry：`ops/research/senegal/2026-12-19-candidate-pool-v1.json`（28 个候选线索、30 条来源记录，8 个首轮人工复核对象；全部 `unverified`）。
- Pilot report：`knowledge/reports/2026-12-19-senegal-account-signal-pilot.md`。
- 当前计数：28 candidate seeds / 30 source records / 8 dossier review drafts / 0 human-verified dossiers / 0 validated Mission drafts。
- UNDP Site #1 与 Site #2 两项公共充电枢纽采购均已过截止日期；仅作为规格/复制需求信号，不作为开放招标。
- 新增 CETUD AMI C_PSMTES_038：EV 与充电基础设施标准咨询，2026-11-13 截止，已过期；CETUD 是标准/项目影响方，不是已证实的硬件买家。
- SENELEC DP 12/2026 的顾问采购临时中标结果被二手采购结果页报告为 EDF International–Tactis（2026-10-22）；尚需官方最终结果确认。EDF–Tactis 单列为生态观察对象，不作为设备买家。
- Arco Mobility 公司帖自述 6 周 Beta 超过 6,000 次充电、约 100,000 kWh、200+ 辆车和 180+ 驾驶者，并称下一步将开放公众充电；全部数据仍属公司自报。
- 累计 15 条短摘录 SHA-256 归档：`ops/research/senegal/source-excerpts/2026-12-19-excerpt-archive-v1.json`；哈希仅绑定摘录本身，不是整页网页哈希。
- 下一检查点：2027-01-02；若未达到至少 5 个 verified dossier，暂停扩张并复盘，不自动进入代码阶段。



## 13. 第二轮公开证据补强（2026-12-19）
- JIWO/CHARJE 官方品牌站链接回 jiwo.sn，称 2022 年 6 月在 Dakar 启动首个充电点、2023 年 3 月达到 10 个充电点；公司博客于 2023-05-01 宣布 Thiès 新增 5 个站点。均为公司自述，不等同于独立验收或当前运营证明。
- CHARJE 合作页面目前宣称 50+ 站点、99.9% 可用率、5k+ 用户，但同页实时可用/占用计数显示为 0，另有一张 60kW DC / 3 充电器的 Dakar 站点卡。判定为页面数据不一致，不能作为已核验装机量或在线遥测。
- JIWO/CHARJE 的角色假设更新为 CPO/network operator + 平台/集成商，但当前站点清单、资产所有权、设备品牌/功率、采购权限与新增 capex 仍待核实。
- Zaman Capital 对外公告称 2024-11-21 与 Africa Green Transport 签署投资合作协议以共同开发充电网络，并成立 AGT E-MOTORS 负责项目；未披露投资额、资金实际到位、采购订单或已投运站点。500 辆出租车项目也只能视为协议/计划信号。
- SEN'INFOGREFFE 是塞内加尔司法部 RCCM 官方信息门户，但完整文件/服务需注册；本轮没有取得 Arco、JIWO 或 AGT 的可用工商摘录。没有检索到公开结果不能推断企业未注册。
- 最新计数：28 candidates / 30 sources / 8 dossier drafts / 0 human-verified / 0 Mission drafts；累计 15 个短摘录哈希。所有状态保持 unverified。
