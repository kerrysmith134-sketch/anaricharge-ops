# 重要发现：AI 搜索已经是我们第二大的非直接来源（chatgpt.com 6 会话 / 28 天）

## 一、数据（GA4 sessionSource，28 天，property TZ）
| 来源 | 会话 |
|---|---|
| (direct) | 142 |
| **tagassistant.google.com（我们自测）** | **24** |
| google（自然搜索） | 16 |
| **chatgpt.com** | **6** |
| bing + cn.bing.com | 2 |
| yandex.ru | 1 |

**chatgpt.com 是除 direct 与自测之外的第二大来源，达到 Google 自然的 37.5%。**

## 二、它带来了唯一一个 6/6 的 SAL
D1 `attr_last.referrer` 原文：
```
https://www.anaricharge.com/about?utm_source=chatgpt.com
```
→ 用户是**从 ChatGPT 的回答里点了一个带 UTM 的链接**过来的（落在 /about），
随后提交询盘（Novekta，塞内加尔，60–240 kW 公共快充网络），六条件 6/6。

## 三、这与「AI 引用 0/9」不矛盾，但改变了它的含义
| 指标 | 值 | 说明 |
|---|---|---|
| GEO 采样被引 | 0/9 查询 | **只覆盖 9 个固定查询** |
| AI 来源会话 | 6 个/28 天 | **覆盖长尾**（真实用户通过各种查询进来） |

**结论**：我们的 GEO 测量严重低估了现实 —— 9 个固定查询既不是全部入口，也不是最有价值的入口。

## 四、这直接改变 GEO 的 KPI 设计
| 之前 | 现在 |
|---|---|
| GEO 主指标 = 9 查询被引次数 | GEO 主指标 = **AI 来源会话数 + 其中的询盘数** |
| 采样被引 0 → 看起来毫无进展 | 6 会话 / 1 个 6/6 SAL → 已在产出 |

采样仍然有用（诊断"为什么被引/没被引"），但**不该作为主 KPI**。

## 五、已沉淀
- 基线补 `ai_referrals`（chatgpt 6 / google 16 / tagassistant 24）
- 新卡 `ai_referral_already_material`（B/own_data，91 张）
- 动作：AI 来源会话数列为主 KPI 之一，与 GSC 点击并列

## 六、边界与风险
- **UTM 会被剥离**：用户复制链接或中转页会丢失 source → 6 是**下限**
- GA4 阈值/采样可能吞掉小来源 → 真实可能更高
- 只有 2 条询盘，不能算"AI 渠道转化率"
- `tagassistant 24 会话`再次证实我们自己的测试流量占比很高（已在前面的更正中处理）
