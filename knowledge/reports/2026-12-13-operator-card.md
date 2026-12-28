# 12-13 操作卡（一页版 · 2026-12-05）

> 打印/贴屏用。细节见 `HANDOFF-DATES.md` 第二节。
> **用户已在 2026-12-03 授权「冻结结束后直接执行并发布」，无需再次确认。**

> **2026-12-27 状态覆盖**：本卡是 12-13 历史执行记录。卡片中的 2026-12-03 授权不代表当前可写入或发布。R16 网站冻结期延长至 **2027-01-05**；12-28 仅执行只读 GSC 拉数、执行证据/污染核验和统计判读。不得运行本卡中的 `execute_cohort.sh --apply`，不得改网站页面、push 网站提交或部署。当前判定以 `knowledge/reports/2026-12-28-readonly-verdict-runbook.md` 为准。

## 一条命令
```bash
cd /Users/kerrychu/anari-charge-website
bash scripts/knowledge/execute_cohort.sh --apply --yes
```

## 执行前必做（2026-12-06 新卡要求）
**0) 污染复查**（并行团队 12-06 仍在改队列页，必须当天再看一次）：
```bash
python3 scripts/knowledge/cohort_contamination_check.py --since 2026-12-01 --until 2026-12-12
```
期望：仅「仅其它改动」，**无 title/meta 改动**。若出现 title/meta 改动 → 该页从主判剔除并记录。
（12-06 审计：6 个提交触达队列页，均无 title/meta 改动。）

**站点硬规则（2026-12-06 彩排发现）**：title 必须 **47–60 字符**；`<title>` 不得等于 `<h1>`；
`node` 必须在 PATH（`execute_cohort.sh` 已补兜底）。

```bash
python3 scripts/knowledge/draft_check.py --selftest                 # 期望：坏草案被拒绝
python3 scripts/knowledge/cohort_patch_check.py --strict              # 期望：问题 0 处；否则非零退出
python3 scripts/knowledge/title_consistency_check.py --cohort --strict # 缺页/不一致均非零退出
```
**背景**：Google 展示标题不一定用 `<title>`，会参考首个 `<h1>`。
本批已在补丁里给 **5 页加 h1 对齐**（`old_h1`/`new_h1`），门禁问题 0 处。
**跑完后**：若某页 14 天零点击，仍要区分「Google 展示的是 h1」与「补丁无效」——
看该页是否在 5 个 h1 页面里、以及 SERP 实际展示标题是否变化。

## 期望输出（按顺序，缺一条就停）
| 步 | 必须看到 |
|---|---|
| 0 | `✅ 已过冻结期` |
| **0.5** | `✅ site/ 干净` ← **若报「有 N 个未提交改动」＝并行团队在写，等其提交，别硬跑** |
| 1 | `计划 11 页 · 可改 11 · 后验通过 11` |
| 2 | 应用成功 + `备份：/tmp/cohort-backup-*` |
| 2 | 每页输出带 `[h1 已对齐]`（5 页有 h1 补丁）|
| 2.5 | `✅ bump 11/11 页` |
| 3-4 | build 通过 + 五道门禁全绿 |
| 5 | `✅ 发布完成：<sha>` |
| 6 | `线上已同步` |
| 6.6 | `符合 11` |
| 7 | 执行证据 |

## 失败怎么办（别临场发挥）
| 卡在 | 处理 |
|---|---|
| **0.5** | 等并行团队提交 `site/` 后重跑；**不要跳步** |
| **1** | 页面已被别人改过 → 停下来问用户，**不要改补丁** |
| **5 push 失败**（无新提交）| 修分支/门禁后重跑整条 |
| **5 push 成功但部署失败**（有新提交）| **不要 revert**：`deploy-site.sh` → `deploy-sync-check.sh` → `cohort_live_check --expect new` → `execution_audit` |

## 跑完三件
```bash
python3 scripts/knowledge/execution_audit.py     # 必须 11/11（说「队列已执行」）
python3 scripts/knowledge/objective_status.py    # 贴读数
# 写 knowledge/reports/2026-12-13-execution-result.md（sha/各步/异常）+ run log
```

## 绝对不要
- 不要为了让某步通过而改脚本、改补丁、改阈值
- 不要 `git revert` 一个**已经推送成功**的提交（那是部署问题，不是代码问题）
- 不要碰其他 11 页以外的页面；不要顺手改 titles
