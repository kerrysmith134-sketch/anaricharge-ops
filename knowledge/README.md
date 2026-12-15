# ANARI 专业能力知识库（学习与进化机制）

> 目的：把「建站 / SEO-GEO / 在线营销 / 关键词策略 / 广告 / 外链 / 社媒运营」七个领域的
> **权威一手材料**变成**可执行的 skill 变更**，再用真实 KPI 验证它是否有效。

## 为什么不是"多读几篇文章"
2026-12-01 用户反馈：对效果不满意，核心是团队不够专业。
问题不是"没看资料"，而是**看的资料没有变成可执行、可验收的动作**。所以本机制只产出三种东西：

1. **principle card（原理卡）**：一条可验证的主张 + 出处 + 适用条件 + **反例条件（falsifier）**
2. **skill 变更提案**：把卡片映射到具体 skill 文件的具体段落，附 diff
3. **验证记录**：这次变更对应哪个 KPI、观察窗口、是否达标、是否回滚

**不产出**：读书笔记、摘要、"最佳实践清单"这类无法验收的中间物。

## 目录
```
knowledge/
  sources.json        权威来源注册表（7 域 × 分级 × 频率 × 抓取方式）
  raw/<YYYY-MM-DD>/   原始抓取（markdown/文本 + 元数据），只增不改
  cards/<YYYY-MM>.json principles 卡片（结构化，含引用与 falsifier）
  proposals/<YYYY-MM-DD>/ skill 变更提案（diff + 理由 + 验证计划）
  LEDGER.jsonl        每轮循环记录（抓了多少、出几张卡、提了几个改动、验证结果）
```

## 三条硬规则
1. **每条主张必须有出处**：URL + 发布方 + 日期。没有出处的卡片一律作废。
2. **每张卡必须有 falsifier**：什么情况下这条不成立。写不出 = 还没读懂，不许入库。
3. **每次 skill 变更必须挂 KPI**：改完 14 天后用 `growth_trend.py` / `north_star.py` 对比；
   无改善 → 回滚并在 LEDGER 记录"无效"。

## 循环节奏
- **每月 1 日**：月度摄取（博客/论文/官方文档更新）
- **每季度首月**：书本级深读（一本一领域，产出 20+ 卡）
- **每次变更后 14 天**：验证与回滚判定
- **每月报 5 个数字**：周点击 / 周曝光 / 引用域 / 商业词进 ≤15 / 询盘 — 外加 **skill 采用度**（`knowledge/skill-adoption.json`）。升级了 ≠ 用上了：`skill 采用度` 读 12-01 后只有 2/131 卡被引（1.5%）→ 下次升级后 14 天目标 ≥10 张（≥7.6%）。
- **2026-12-28 21:00（北京）一次性验证档** `schedule-26543053`：到期跑 `verify.py --current-window 2026-11-30~2026-12-26 --confounds …` + `skill_adoption.py` → 判 PASS/FAIL/INCONCLUSIVE_OVERLAP → 更新 attribution_ledger + registry。
- **找卡（3 秒）**：`python3 scripts/knowledge/card_search.py <关键词>` → 输出 `id / claim / action / skill_target / source`；用卡后写 `cards: <id>` + run_log `--cards <id>`（R19）。
