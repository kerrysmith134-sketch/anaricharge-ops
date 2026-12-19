# Account Intelligence Engine v1 — 方案（kickoff）· 2026-12-19

> 状态：**提案 / 待用户确认试点范围**（尚未开始跑账户研究）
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

## 11. 需要你确认（否则我按「推荐 A + 手动 pilot」开工）
1. 试点：**A（Sénégal public DC）** 还是 B（Uruguay fleet）？
2. 先做**手动 pilot**（0 代码，先出 20–30 候选人 + 5–8 dossier）还是先写**引擎脚本 + fixtures**？
3. 公开网络研究（官网/招标/新闻）可用吗？有无来源白名单/禁区？
4. 谁来承担 `verified_by`（人核验签名）？
