# 时间线（2026-12-06 更新）

> 一页看清「什么时间、谁做、看哪份文件」。所有日期为北京时间。

## 十二月
| 日期 | 事件 | 谁 | 入口 |
|---|---|---|---|
| 12-10（周四） | GEO 额外复测（可选，8 周协议已完成） | 排期档 | `geo_ai_layer --extra`（注意限流，见下） |
| **12-13 10:00** | **执行 11 页标题补丁** | 排期档 `schedule-e25cf318` | [一页操作卡](reports/2026-12-13-operator-card.md) |
| 12-20 | 方向读数（**不判定**） | 手工/下一会话 | HANDOFF-DATES 第三节（start=12-13、END≥12-18、`--data-state all`）|
| **12-28 10:00** | **14 天机械判定** | 排期档 `schedule-9125b72a` | `verdict_report.py` 一条命令出骨架 |
| 12-13 后（不早于） | 内链实验：拿基线 → 加 20 条链 | 手工 | `geo_baseline_probe.py` → `internal-links-preview.md` |
| 12-27 起 | 第二批队列窗口 | 手工 | `cohort_batch2_candidates.py`（候选<10 作废）|

## 一月
| 日期 | 事件 | 谁 |
|---|---|---|
| 每月 1 日 10:00 | 知识循环（月度域轮换） | 排期档 `schedule-bdfef363` |
| 每月 1 日 11:17 | 月度归因结账（A37） | 排期档 `schedule-e6465c9d` |
| 每月 15 日 10:15 | 月度策略复盘（A01） | 排期档 `schedule-b327fdc4` |
| 每月任意 | **GSC 生成式 AI 报告抄数**（上一月） | 人工：`gsc_ai_report_template` → ingest |
| 每月 1 日 | 目标校准 `targets-YYYY-MM.json` | 人工（月检会显示 ⏳）|

## 已知阻塞
| 阻塞 | 影响 | 解除方式 |
|---|---|---|
| Perplexity 限流（main 仅 69 字、卡「进行中 55 秒」）| 内链实验基线拿不到 | 等数小时/换网络；先手动确认能出答案 |
| WebBridge 守护进程启动需 full-access | 浏览器自动化不可用时会卡住 | 用满权限重启 `~/.kimi-webbridge/bin/kimi-webbridge start` |
| 并行团队占用站点仓库（workers/*）| 周检「站点仓库干净」报红；12-13 0.5 步会拦 | 等其提交；**不替他们 commit** |
| GSC AI 报告可能未推送到本属性 | 第一方 GEO 指标无数据 | 后台确认；未开放就记 unavailable |

## 一句提醒
**允许"未测"，不允许"没记"。** 没数据就写 `unavailable`，不要留空或填 0。
