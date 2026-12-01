# 队列扩容：5 → 12 页（2026-12-02）

## 为什么扩
上一轮功效分析发现：**5 页 + 14 天窗口测不出 1.5% 级效果**（假阳 22%/假阴 25%），
一度把判定推迟到 12-29。但更优解不是"等更久"，而是**把队列做大**——功效取决于曝光量。

## 扩容后
| 项 | 扩前 | 扩后 |
|---|---|---|
| 队列页数 | 5 | **12** |
| 28 天基线曝光 | 356 | **731** |
| 14 天窗口判据 | ≥2 点击（假阳 22%/假阴 25%，**不可用**） | **≥4 点击 + CTR ≥1.5%**（假阳 11%/假阴 20%） |
| 21 天二次确认 | — | ≥6 点击（假阳 6%/假阴 17%） |

**结论：12-15 重新成为可判定时点**（14 天 + 12 页）。

## 新增的 7 页（全部预校验通过）
| 页面 | 位次 | 新标题 |
|---|---|---|
| `/cost/` | 13.4 | EV Charging Station Cost 2026: 5 Line-Item Bands |
| `/turnkey/anari-os` | 7.7 | ANARI OS: 90-Second Fault Triage With 18 AI Agents |
| `/blog/buying-ev-chargers-from-china` | 10.5 | Buying EV Chargers From China: 9-Point RFQ Check |
| `/solutions/` | 7.6 | EV Charging Solutions: Depot, Corridor, Solar-BESS |
| `/tools/charger-selector` | 7.7 | EV Charger Selector: Match Site, Dwell Time, Grid |
| `/markets/israel` | 8.0 | Israel EV Charging: Permits, 40 °C Heat, IEC Rules |
| `/blog/ev-charging-station-franchise` | 8.3 | EV Charging Franchise Cost 2026: Fees, Royalty, ROI |

校验项（全过）：47–60 字符、≠H1、无弱品牌后缀、全站不重名、meta 140–160。

## 为什么没选另外几页
| 页面 | 排除理由 |
|---|---|
| `/blog/ev-charger-maintenance-contracts` (316 展示) | 11-28 已改过标题，纳入会混淆 |
| `nevi-grants` / `afir-ad-hoc` | 11-27 已改过标题 |
| `ev-charging-load-management` (27.8) / `academy/ocpp` (26.7) / `agents/` (37.3) | **位次太深**，改摘要救不了，属排名问题不是 CTR 问题 |
| `gas-station-retrofit` (16.6) | 边界，留作下一批 |

## 执行与判定
- **12-13 起**按队列改（2 页/天 → 6 天改完 12 页）
- **12-15** 队列判定（若 12-14 才改完，则判定顺延到改完后 14 天）
- 判定后：PASS → 保留方法；FAIL → 回滚并记 `failed`

**注意**：12 页分 6 天改完会产生"部分页先改"的错位。判定时按每页各自的改动日期算窗口，
或在 12-13~12-14 两天集中改完（每天 6 页，仍符合 R2 的 title ≤20/周预算）。
