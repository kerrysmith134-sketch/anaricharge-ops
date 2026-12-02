# GA4 会话归零的根因：不是采集故障，是同意门禁（默认 denied）

> 承接 round 95（当时我判定为"GA4 断采/疑似 bug"）。本轮查了代码与提交历史，修正结论。

## 一、时间线（site 仓库实证）
| 日期 | 事件 |
|---|---|
| **11-11 09:05** | `ca0239cf` 上线 CMP：`consent-boot.js`，`analytics_storage` **默认 `denied`** |
| 11-12 起 | GA4 外部会话从 ~3/天 掉到 **0** |
| 11-26~11-27 | 又两次修 GA4（`d0979cf6`、`cafc672a`：consent default 前置 + gtag 直载）|

## 二、根因（高置信，但未在浏览器验证）
**Consent Mode 的预期行为**：`analytics_storage: denied` 时，Google 标签只发 **cookieless ping**，
**不产生 GA4 会话/用户**（这些 ping 只用于建模）。所以：

- 0 会话 ≠ 采集坏了
- 0 会话 = **几乎没人点"同意分析"**

这与"11-11 上线 CMP、11-12 会话归零"的时间点完全吻合，也能解释为什么 11-27 的"GA4 彻底修复"
（显式 consent default + 直载 gtag）之后**仍然没有会话**。

## 三、对 round 95 结论的修正
| 我之前说 | 修正 |
|---|---|
| 「GA4 自 11-12 起断采（疑似代码 bug）」 | **不是 bug**：是同意门禁生效后的正常结果 |
| 「需修 consent-boot」 | **未证实有缺陷**；`consent default → update` 的顺序在 11-27 已修过 |
| 「AI 渠道归零」 | 仍是撤回状态（会话本身不可见）|

**我没验证的部分**：没在浏览器用 DebugView/Realtime 看是否真的只发 ping。这一点必须保留为"未验证"。

## 四、现在的真实处境
| 指标 | 可信源 | 现状 |
|---|---|---|
| 自然搜索点击/展示 | GSC | ✅ 正常（48 点击/18 天） |
| 询盘 | D1 | ✅ 2 条 |
| 表单失败 | D1 `site_events` | ✅ 11-26 起 |
| **会话/渠道/转化率** | GA4 | ⛔ **不可用**（同意率接近 0） |

## 五、需要你决策（策略选择，不是修 bug）
| 选项 | 含义 | 代价 |
|---|---|---|
| **A. 接受现状** | 报数只用 GSC + D1；GA4 只作历史参考 | 失去会话级分析（跳出率、来源占比）|
| **B. 提高同意率** | 优化横幅文案/位置（"帮助我们改进"而非法律腔）| 需改站点（解冻后），且提升幅度未知 |
| **C. 调整同意策略** | 例如 analytics 默认 granted（有法律风险，需法务判断）| 不推荐，除非有明确法律依据 |

**我建议 A + 试 B**：先接受 GA4 不可用（不影响 ③ 的判定，因为 ③ 用 GSC 点击 + D1 询盘），
解冻后再做一次横幅文案测试。

## 六、检验方法（等有人能开浏览器）
1. GA4 → 管理 → DebugView：访问页面，看是否出现 `page_view`（有 ping 但无 session 即证实）
2. GA4 → 报告 → 用户获取：确认 11-12 后会话是否只有 consented 用户
3. 站点：`localStorage.anari_consent_v1` 的分布（需真实用户设备，做不到）

## 七、边界
- 未用浏览器验证；"只发 ping"是 Consent Mode 的标准行为，非我实测
- 同意接受率未知（无法测），所以"几乎没人同意"也是推断

---

## 八、补充验证（round 99）：GA4 记录本身没坏
按 eventName×date 拉 11-10~12-02：

| 日期 | 事件合计 | 主要事件 |
|---|---|---|
| 11-10 | 209 | page_view 107 · session_start 49 |
| 11-11 | 118 | page_view 78 · session_start 12 |
| **11-12** | **2** | 只有 `lead_sal` 1 + `opportunity_created` 1（**我们脚本发的 MP 事件**）|
| 11-20 | 3 | page_view 1 · session_start 1 |
| 11-27 | 12 | page_view 6 · form_start 3 |
| 11-28 | 44 | page_view 16 · form_start 6 |
| 11-30 | 26 | user_engagement 9 · page_view 8 |
| 12-01 | 6 | user_engagement 2 · gtm.dom 1 |

**结论修正（更精确）**：
1. GA4 **能收事件**（11-27/28/30 都有 page_view、form_start）→ 不是采集故障
2. 但 `session_start` 在外部来源上几乎为 0 → 与「denied 时不产生会话」一致
3. 11-12 那两个事件来自我们自己的 Measurement Protocol（服务端发送，不受同意门禁影响）
4. 11-27/28 的事件大概率是我们自测（tagassistant 会话）

**所以最终判定**：同意门禁 → 外部会话不可见；非采集故障、非流量归零。
