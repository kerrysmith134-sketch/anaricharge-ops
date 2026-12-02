# 发现的真实缺陷：15 个询盘 CTA 传了表单里不存在的项目类型

## 一、事实（全站扫描，2026-12-02）
站内带 `inquiry?project_type=` 的链接共 **460 个**，其中 **15 个**传的值不在表单选项里：

| 错误值 | 数量 | 出现页面 |
|---|---|---|
| `mobile-charging` | 4 | `blog/how-to-start-a-mobile-ev-charging-business.html` |
| `dc-fast-charging` | 4 | `blog/buying-ev-chargers-from-china.html` |
| `multi-bay-hub` | 3 | `blog/ev-charging-hub-power-sharing.html` |
| `fleet-depot-charging` | 3 | `products/castor.html`（2）· `blog/fleet-depot-charging-queue-scheduling.html`（1） |
| `depot-charging` | 1 | `blog/fleet-depot-charging-layout-design.html` |

表单实际选项：`public-dc-fast-charging` / `commercial-fleet-charging` / `ac-destination-charging` /
`bess-solar-storage` / `distribution-partnership` / `other`。

## 二、为什么这是缺陷（代码级确认）
`inquiry-1` 内联脚本的预填逻辑：
```js
for (i = 0; i < selDirect.options.length; i++) {
  if (selDirect.options[i].value === project_type) { selDirect.value = project_type; return; }
}
```
**匹配不到就什么都不做**（没有兜底）。用户从这 6 个页面点 CTA 进来，
表单的 Project type 仍是空的 —— 与裸访问 `/inquiry` 体验相同，参数白传。

## 三、影响量级（诚实）
- 这 15 个链接对应的页面展示量很小（`buying-ev-chargers-from-china` 55/28d、
  `how-to-start-a-mobile...` 212/28d、`castor` 未在队列内）
- 参数没生效的后果是**多一次手动选择**，不是提交失败
- 之前（round 40/41）把 `project_type` 的 `invalid` 事件当成"拦住真实客户"，
  已更正为"校验拦截 ≠ 流失"

**结论：真实但轻微。不是"询盘丢失"的原因。**

## 四、修法（12-13 解冻后，需你批准才算改站点）
| 方案 | 成本 | 说明 |
|---|---|---|
| A. 把 15 个链接的值改成最接近的现有选项 | 低 | 例如 `fleet-depot-charging`→`commercial-fleet-charging`、`dc-fast-charging`→`public-dc-fast-charging` |
| B. 在预填脚本加兜底映射 | 中 | 未知值回落到 `other`，并保留原文进 message |
| C. 加一条发布门禁 | 中 | 扫到 `project_type=` 值不在 options 内就报错 |

建议 **A + C**：A 修存量，C 防再犯。**本轮不做任何站点改动**（冻结期）。

## 五、沉淀
新卡 `cta_param_must_match_form_options`：任何「按钮带参数预填表单」的链路，
参数值必须与选项值完全一致；改表单选项前先全站搜参数。

## 六、边界
- 只查了 `project_type` 一个参数；`power` / `country` / `segment` 可能存在同类问题，本轮未查
- 未验证这 15 个链接的实际点击量（GSC 页面维度看不出单个链接）
