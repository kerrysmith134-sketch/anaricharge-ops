# 12-14 第二批操作卡（一页版 · 2026-12-06 写）

> 第二批 = **6 页 CTR 修复**（title/meta/og + 首屏答案块）。预注册：
> [`preregistration-batch2-2026-12.md`](../preregistration-batch2-2026-12.md) · 登记表 id `batch2-ctr-fixes`
> **前置：12-13 第一批已执行完成**（否则本批顺延）。

## 0. 前置检查（任一不过就停）
```bash
cd /Users/kerrychu/anari-charge-website/06-site/anari-new-site
git status --porcelain -- site/ | wc -l        # 期望 0
python3 -c "import json;print(json.load(open('../../ops/FREEZE.json'))['active'])"   # 期望 False
git log --oneline -1                            # 记下 sha
```
冻结若仍 active → 停，等 12-13 之后再跑。

## 0.4 执行前：草案门禁（先跑这个）
```bash
python3 scripts/knowledge/draft_check.py --file knowledge/experiments/2026-12-batch2-drafts.md
```
**必须 `问题 0 处` 才继续**：校验 title 30–60 / meta 140–160 / 与现有 title 不重复 / 不与 12-13 队列页重叠 / h1 对齐。

## 0.5 执行前：title/h1/og 一致性
```bash
python3 scripts/knowledge/title_consistency_check.py --pages <六个页面>
```
**h1 与 title 重合度低的页，改 title 前要同步调 h1**（否则 Google 可能仍展示 h1，实验等于没做）。

## 1. 六页清单（顺序执行，一页一改一提交）
| # | 页面 | 改什么 |
|---|---|---|
| 1 | `/blog/ev-charging-station-maintenance` | title/meta + 决策表首屏 |
| 2 | `/blog/ev-charger-maintenance-contracts` | title/meta + 12 条款答案块 |
| 3 | `/regulations/eu-afir` | title（带时间线）+ **h1** + og:title + 日期表 |
| 4 | `/blog/ev-charging-business-plan` | title（6 个数字）+ **h1** + 假设表 |
| 5 | `/blog/gas-station-ev-charging-retrofit` | title（清单）+ **og:title** + 5 条前置条件 |
| 6 | `/blog/ev-charger-uptime-sla-measurement` | title（Measure & Prove）+ **og:title** + 首屏口径 |

**每条改前**：`cp` 原文件到 `/tmp/batch2-backup-<slug>.html`（回滚用）。

## 2. 每页的固定动作
```bash
# 改 title/meta/og + 首屏段落（正文只加段落，不动事实数字）
node scripts/add-date-modified.js --bump-changed --write
npm run build
node validate.js                 # 期望：scanned N pages · 0 error(s)
node scripts/check-facts.js      # 期望：PASS
# 六页改完后一次性发布（不要一页一部署）
SCOPE="site/" bash scripts/tools/publish.sh --msg-file /tmp/batch2-msg.txt site/
bash scripts/tools/deploy-sync-check.sh   # 期望 0
```

## 3. 期望输出（缺一条就停）
| 步 | 期望 |
|---|---|
| validate | `0 error(s)` |
| check-facts | `PASS`（0 不一致） |
| published | `✅ 发布完成：<sha>` |
| sync | `线上已同步` |
| 线上抽查 | 6 页各 200 且新 title 生效（`curl -s URL \| grep -o '<title>[^<]*'`）|

## 4. 跑完四件
1. 写 `knowledge/reports/2026-12-14-batch2-result.md`（sha / 6 页改前改后 title / 各门禁结果）
2. 更新 `knowledge/experiments/registry.json`：`batch2-ctr-fixes.status = running`
3. 记 run log
4. 会话回报 ≤6 行：sha / 6 页是否全绿 / 线上抽查 / 异常 / 下一步（12-21 方向、12-29 判定）

## 5. 失败怎么办（别临场发挥）
| 症状 | 处置 |
|---|---|
| validate 报错 | 还原该页（`cp /tmp/batch2-backup-*.html`），跳过该页继续其它页 |
| check-facts 报错 | **停**；说明动了事实数字（本批不该动）→ 还原该页并记录 |
| 部署后线上不一致 | `bash scripts/tools/deploy-site.sh` 重试一次；仍不行停并报 |
| 页面被并行团队改过 | 该页从本批判读中**剔除**（写进 result 报告） |

## 6. 绝对不要
- 不要改正文的事实数字（只加段落/表格）
- 不要动 12-13 队列的 11 页（观察窗 12-13~12-26）
- 不要一页一部署（6 页合成一次发布）
- 不要在 7 天内再改同一页（会污染 12-29 判定）

## ⚠️ 2026-12-12 修正：该页已剔除主判
`/blog/ev-charger-maintenance-contracts` 在 **12-12 04:05** 被存量刷新档位改过 title
（`12 Clauses Buyers Miss` → `12 Clauses That Cap Cost`）→ **它不再是未干预基线页**。
- 主判从 6 页改为 **5 页**，基线仍 **7 点击**，PASS 仍 **≥14**
- 该页可继续按草案执行（作为二次观察），但**不计入 12-29 主判**
