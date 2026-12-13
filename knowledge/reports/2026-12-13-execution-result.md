# 12-13 队列执行结果（11 页标题 + 摘要对齐）

## 结论：**已执行并上线**（commit `4cbdc89a`）

| 步 | 期望 | 实际 | 判定 |
|---|---|---|---|
| 0 | 今天 2026-12-13 + 已过冻结期 | 北京 10:00 · 已过冻结 | ✅ |
| 1 | 计划 11 · 可改 11 · 后验 11 | 11 / 11 / 11 | ✅ |
| 2 | 应用成功（备份） | 已应用（备份在 `/tmp/cohort-backup-*`） | ✅ |
| 2.5 | bump 11/11 | 11/11 | ✅ |
| 3–4 | build + 五道门禁 | 通过 | ✅ |
| 5 | 发布完成 sha | **`4cbdc89a`** | ✅ |
| 6 | 线上已同步 | sitemap 指纹一致（`6fa2343a…`）· site_commit=4cbdc89 | ✅ |
| 6.5 | IndexNow | 提交 **13/13 接受**（11 队列页 + 2 相关页 lastmod 更新） | ✅ |
| 6.6 | 线上 11 页标题 `符合 11` | **首次报「符合 0」→ 查出是校验脚本 bug → 修复后 11/11** | ✅（见下） |
| 7 | 执行证据 | `execution_audit`：**队列补丁已落地 11/11** | ✅ |

## 执行中发现的 bug（已修，值得记住）
**`cohort_live_check.py` 读错字段**：队列 JSON 早已把字段改名为 `new_title`/`old_title`，
但脚本仍读 `patch["title"]` → `new` 恒为空 → `--expect new` **必然报「都不匹配」**，
而它打印出的"实际标题"其实**正是新标题**。若没人核对文案，会把成功误判成失败、进而回滚。

**修复**：改为 `new_title or title` / `old_title or title` 双读。修复后 `--expect new` → **11/11 符合**。

## 线上核验（修复后实测）
```
cohort_live_check --expect new → 核对 11 页 · 符合 11 · ✅ 全部符合期望
execution_audit.py            → 队列补丁已落地：11/11 页 · 判读「队列已执行」
```
新标题示例（线上实际）：
- `/blog/ev-charging-revenue-share-hotels-parking` → `Hotel EV Charging Revenue: 5 Host Deal Models (2026)`
- `/products/` → `DC Fast Chargers 20–1200 kW: Cost, Lead Time, OCPP 2.0.1`
- `/markets/israel` → `Israel EV Charging: Permits, 40 °C Heat, IEC Rules`

## 窗口与后续
- **观察窗**：2026-12-13 ~ 2026-12-26（GSC 数据要看 12-15 之后才逐步进）
- **12-20**：方向读数（`cohort_verdict --directional`，**不下结论**）
- **12-28**：14 天机械判定（排期档 `schedule-9125b72a`，阈值 primary ≥6 点击）
- **12-29**：第二批判定（已因 1 页污染改为 5 页主判）

## 异常与边界
1. 执行当天上午站点 HEAD 由 `909022e1` 变为 `2ef2491b`（并行团队解冻后补 uptime 页内容），
   **未触及 11 队列页**，补丁 dry-run 仍 11/11 可改，不影响执行。
2. 6.6 假失败已修复；**未因此回滚**（回滚会浪费一次干净执行）。
3. IndexNow 提交了 13 个 URL（含 2 个 lastmod 变化的非队列页），属正常去重结果。

## 下一步（不等人）
- 12-15 起每天跑一次 `gsc_pull.py --data-state all`，确认队列页开始有展示
- 12-20 方向读数（只记方向，不判定）
- 12-28 判定按 `reports/2026-12-13-operator-card.md` 收尾
