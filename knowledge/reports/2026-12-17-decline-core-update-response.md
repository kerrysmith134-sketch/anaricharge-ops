# 数据仍在下滑 · 2026-12-17 处置（核心更新仍在 rollout）

## 1) 数字：确实还在跌（7d vs 7d，GSC 页面维度，PT）
| 指标 | 12-02~12-08 | 12-09~12-15 | 变化 |
|---|---:|---:|---:|
| 点击 | 21 | **8** | **−62%** |
| 曝光 | 4,008 | **2,887** | **−28%** |
| CTR | 0.52% | 0.28% | −0.24pp |
| 加权位次 | 21.06 | 26.07 | +5.0 位 |

- 日级（12-11 起）：12-11 0/351 · 12-12 0/262 · 12-13 0/460 · 12-14 2/366 · 12-15 **3/337**
- 按页面族：**/blog −756**（占跌幅 63%）· /markets −217 · /regulations −167 · /academy −43 · 首页 −33
- 跌的页面 154 vs 涨的 114 → **全站面的**
- 12-16 已确认：GSC 手动操作 "No issues detected"、安全问题 "No issues detected"、310/310 收录 100%、sitemap 0 error

## 2) 新事实（今天查到的）：这不是"修完没效果"，是 **December 2026 core update 还在滚**
Google Search Status Dashboard（12-16 08:35 PST 才补发公告，incident AXrqxXXdtSjj3672ux7X）：
> "Released the December 2026 core update on **December 2, 2026** … The rollout may take **up to 3 weeks** to complete."

→ rollout 预计到 **约 12-23**。我们 12-02 起（尤其 12-09~15）的下跌正落在这次 core update 的 rollout 里。
→ 结合此前：**11 月 core update（11-10~24）+ 12-08~09 spam update + 12 月 core update（12-02→~12-23）** 三个更新叠在一起。

**结论**：
- 不是我们 12-15 的 105 页 noindex 或 12-13 队列"又做错了"—— cohort 页（+10.5%/天）反而好于非 cohort（−14.7%/天）
- **12-22 的"止跌裁决"在 rollout 中间 → 不能当定论**。真正的判定点：**12-24~26**（rollout 结束后）和 **01-05**（转正的判据：周曝光 ≥3,800）
- **rollout 结束前不改站**（这时候改动＝边治边伤 + 混淆读数）

## 3) 现在做什么（不等死）
1. **禁止新动作**（R16 冻结合规：freeze_check 0 改动）；每天只看数 + 监控
2. **把 12-22 的"裁决"改成"准备日"**：不再用 12-22 的数字做删/改决定；12-22 只做「rollout 中检视」
3. **提前建好"质量冲刺包"**（rollout 结束后执行；冻结例外需用户批准）：
   - 优先页（7d 跌幅最大，且仍有展示）：`/regulations/eu-afir` −99 · `/blog/ev-charging-load-management` −85 · `/blog/ev-charging-station-maintenance` −79 · `/blog/ev-charging-carbon-credits-lcfs` −58 · `/blog/afir-ad-hoc-payment-requirements` −52 · `/blog/ev-charger-uptime-sla-measurement` −48 · `/blog/nevi-grants-ev-charging-station` −43 · `/blog/ev-charging-franchise-kenya` −40 · `/blog/ev-charging-station-franchise-profit` −40 · `/blog/ev-fast-charger-ocpp-2-0-1-csms-integration-guide` −37
   - 每个页按 `knowledge/SEO-ART-PLAYBOOK.md` Q1–Q6：intent / logo-swap / 2-scroll / front-load / utility；不批量改 title
4. **内链泄漏**（1,346 条 / 170 页 → noindex 页）仍待 12-22 后处理
5. **外部渠道**：WAVE4 暂停（名单事故，12-15）→ 需你决定是否清名单后重开；外联是引用域 4→5 唯一路径

## 4) 需要你拍板（1 件）
**同意把 12-22 的"止跌裁决"顺延到 12-24~26（rollout 结束后）吗？** 若同意，我现在开始准备质量冲刺包 + 告知各档位 12-22 只做中检视、不下结论。
