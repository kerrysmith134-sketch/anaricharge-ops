# 执行手册（12-13 解冻执行 / 12-28 判定）

> 用途：任何会话接手时，不必重新推导，照这个跑。
> 前提：先看 `ops/FREEZE.json` 确认冻结状态。

## A. 验证时间表（已按功效分析修正，2026-12-02）
| 时间 | 做什么 | 性质 |
|---|---|---|
| 12-13 | 执行 5 页零点击补丁 | 产生执行证据 |
| 12-20 | 7 天方向读数（`cohort_verify --force`） | 方向，不判定 |
| **12-28** | **14 天队列判定（11 页 / 主判 7）** | **可判三档**：假阳 2%/假阴 45%（12-04 重算）（执行 12-13 + 14 天） |
| 12-28 | 全站 `verify` | 方向参考（全站 62 次点击，+15%≈9 次，仍在噪声边缘） |

原因见 `knowledge/reports/2026-12-power-analysis.md`：14 天 + ≥2 点击的判据假阳性 22%、假阴性 25%，不可用。

## A-old. 原 12-15 全站验证（已降级为方向参考）

```bash
cd /Users/kerrychu/anari-charge-website
python3 scripts/knowledge/verify.py --baseline knowledge/baselines/2026-12-01.json
```

**判定规则（已修正过，别再改回"任一达标即 pass"）**
| 项 | 作用 |
|---|---|
| GSC 28d 点击 +15% | **授予 PASS**（二者之一） |
| SAQO ≥ 1 | **授予 PASS**（二者之一） |
| 加权位次变差 ≤2 | 护栏（不能单独授予 PASS） |
| submit_failure = 0（7天） | 护栏 |

**先看执行证据（关键）**
```bash
python3 scripts/knowledge/execution_audit.py
```
- 执行证据现在有三类：卡片/方法论引用、run log、**队列补丁是否真的落到站点文件**（最硬）。
- 若判读「无执行证据」→ 结论是 **NO_EXECUTION_EVIDENCE**，不是"技能无效"。
  技能影响的是我们怎么做内容/投放，14 天没执行就必然没变化。
- 只有「有执行证据 + KPI 仍不涨」才是 **FAIL**，才走下面的回滚。

**再做队列级验证（机械判定，不临场改口径）**
```bash
python3 scripts/knowledge/kpi_preflight.py                    # 口径体检（6 项，必跑）
python3 scripts/knowledge/cohort_verdict.py --dry            # 先看规则
python3 scripts/knowledge/cohort_verdict.py --gsc <新拉的 gsc.json>
```
判定只读 `cohorts/2026-12.json` 里写死的规则：primary 7 页 ≥6（12-04 修正；原 8 页 ≥4） 点击 · brand 单列 · 分段 + 分组诊断。

**再做队列级验证（分段报告：4–7 位 / 8–15 位分开看）**
```bash
python3 scripts/knowledge/cohort_verify.py --cohort knowledge/cohorts/2026-12.json
```
队列 = 这次实际改动的 5 个零点击页，基线是它们自己的历史数据，信号比全站 2 点击/日 集中得多。
成功标准：**14 天点击 ≥ 6 = PASS**（假阳 2%）；**5 = 数据不足**；≤4 = 未测出（假阴 45%，按 7 页/396 曝光重算） ≤ 3 位。**必须分段报告**：
4–7 位（8 页）与 8–15 位（4 页）基准不同，合并会掩盖差异。预期增量 10–15 点击/28 天。

**如果 FAIL**：
```bash
python3 scripts/knowledge/verify.py --rollback          # 生成逐卡回滚清单
# 按 knowledge/reports/rollback-plan.md 删除各技能的对应卡片行
python3 scripts/knowledge/rebuild_sections.py           # 重建索引
python3 scripts/knowledge/audit.py                      # 确认七项绿
```
并在 `knowledge/LEDGER.jsonl` 对应轮次写 `verification: "failed"` + 原因。

## B. 12-13 解冻后：零点击页修复（**一条命令**）

```bash
bash scripts/knowledge/execute_cohort.sh            # dry-run：14 页校验 + 冻结状态
bash scripts/knowledge/execute_cohort.sh --apply    # 真执行：应用→构建→门禁→发布→部署复核→执行证据
```
脚本自带：冻结期硬拒绝（--apply）、任一步失败即停、改前校验旧值、改后自验、自动备份。

### 分步版（如果要人工逐步确认）

**12-13 前可先做沙箱预演（隔离，不碰真站）**
```bash
rsync -a --delete --exclude=.git 06-site/anari-new-site/ /tmp/site-gate-test/
python3 scripts/knowledge/apply_cohort.py --apply --site-dir /tmp/site-gate-test/site
cd /tmp/site-gate-test && node --test tests/site.test.js && node validate.js && node scripts/check-facts.js
```
2026-12-02 已实测：14 页补丁在沙箱里 **35/35 通过、validate 327 页 0 error**，
并借此发现「meta/og/twitter description 必须三者一致」这条隐藏约束（脚本已修）。

```bash
python3 scripts/knowledge/apply_cohort.py            # dry-run：先看 14 页能不能改
python3 scripts/knowledge/apply_cohort.py --apply    # 真写（自动备份到 /tmp/cohort-backup-<ts>/）
```

脚本会：① 校验旧标题能精确匹配（站点变了就拒绝改）② 同时改 title / og:title / twitter:title / meta
③ 写后自验（新标题在、旧标题不在）④ 备份原文件。
**改完必须跑门禁并发布**（脚本不替你发布）。

⚠️ 12-13 两个已知注意点（沙箱彩排发现）：
1. `npm run build` 会把新标题/描述同步进 **10 个 `.md` 镜像** → 提交时一并带上
2. `dateModified` 在提交前构建里不会变（既有行为）→ 不用临时改流程，提交后下次 build 生效

### 原手工流程（备用）

执行单：`knowledge/reports/2026-12-zero-click-playbook.md`

顺序（按位次优先，收益最大）：
1. `/blog/ev-charging-revenue-share-hotels-parking`（89 展示，位次 4.6）
2. `/about`（113 展示，位次 4.9）
3. `/products/`（63 展示，位次 5.2）
4. `/products/fora`（24 展示，位次 5.2）
5. `/blog/ev-charging-station-feasibility-checklist`（67 展示，位次 5.6）
6. `/markets/thailand`（20 展示，位次 6.8）
7. `/regulations/saudi-arabia`（42 展示，位次 7.0）

**每页门禁（缺一不可）**
```bash
cd 06-site/anari-new-site
npm run build && node --test tests/site.test.js && node validate.js && node scripts/check-facts.js
SCOPE="site/" bash scripts/tools/publish.sh --msg-file /tmp/msg.txt site/
bash scripts/tools/deploy-sync-check.sh
```
改完必须记录 before（展示/位次/CTR）到 `knowledge/reports/`，14 天后只看这 7 页。

## C. 每月 1 日：知识循环（自动档位会喊你，也可手动）

```bash
python3 scripts/knowledge/cycle.py --month YYYY-MM --domains <本月域>
# 滚动顺序：seo_geo → link_building → keyword_strategy → ads → online_marketing → social → site_building
```
硬要求：**本月至少读 1 篇一手论文**（arXiv/官方研究），不能只看综述。

## D. 每周（10 分钟）
```bash
python3 scripts/knowledge/weekly_ingest.py --top 4     # 收 9 个 RSS
python3 scripts/knowledge/weekly_distill.py --top 6    # 出候选清单 → 深读 1-2 篇 → 写卡
```

## E. 改卡片后的标准动作（顺序不能乱）
```bash
python3 scripts/knowledge/cards.py validate knowledge/cards/2026-12.json --layers
python3 scripts/knowledge/rebuild_sections.py     # 以卡片库为准重建技能索引
python3 scripts/knowledge/selftest.py             # 故障注入 7 用例
python3 scripts/knowledge/conflict_scan.py --strict
python3 scripts/knowledge/audit.py                # 七项
```

## F. 常见坑（都踩过）
1. **事件名 ≠ 原因**：`submit_failure` 实际是前端校验（detail=project_type），不是链路故障
2. **别改判定规则放宽**：PASS 必须来自改善，否则机制变成"永远成功"
3. **别批量改标题**：11-29 一周改 168 个标题 → 位次恶化且无法归因
4. **技能不是知识库**：卡片全文留 `knowledge/cards/`，技能只放一行动作 + id
5. **只看综述会被误导**：FAQ/schema 那条结论就是这么错的

## H. 12-28 判定：三条命令（已用合成数据演练过）
```bash
# 1) 口径体检
python3 scripts/knowledge/kpi_preflight.py

# 2) 拉完整窗口数据（必须覆盖 12-13~12-26）
python3 scripts/gsc_pull.py --start 2026-12-13 --end 2026-12-26 \
  --out 08-execution/daily/gsc-cohort-2026-12-26.json

# 3) 机械判定（未到 12-28 会被拒；数据不足 14 天会被拒，--force 也跳不过）
python3 scripts/knowledge/cohort_verdict.py --gsc 08-execution/daily/gsc-cohort-2026-12-26.json
```

### 演练结果（2026-12-02 用**合成数据**跑通，非真实结论）
输出结构确认包含：
- `primary`（主判）· `brand`（单列不判定）
- 分段：4–7 / 8–15
- 分组：known / impressions_only
- 预览提示（未到日期时标注）+ 判定行

**合成数据结论为 PASS（5/阈值 4），此数字仅为格式演练，不代表任何真实结果。**

## I. 周检（每周一次，10 分钟）
```bash
bash scripts/knowledge/weekly_checks.sh          # 八项全跑（含 94 张卡链接检查）
bash scripts/knowledge/weekly_checks.sh --quick  # 跳过网络检查
```
2026-12-02 实跑：**八项全通过**。
覆盖：七项一致性审计 · 故障注入自检(15) · 旧信念冲突扫描 · 时效 · 口径体检 ·
判定窗口守卫 · GEO 采样节奏 · 来源链接（0 死链，10 张 weak 已标）。

## J. 回滚路径（2026-12-02 **已演练通过**）
如果 12-13 的 14 页补丁上线后出问题（KPI 反向、或页面异常），按此回滚：

```bash
cd 06-site/anari-new-site
git revert --no-edit <补丁提交>       # 或 git revert HEAD
npm run build
node validate.js && node scripts/check-facts.js && node --test tests/site.test.js
SCOPE="site/" bash scripts/tools/publish.sh "回滚：14 页 title 恢复" site/
bash scripts/tools/deploy-sync-check.sh
```

### 演练结果（2026-12-02，/tmp/rb-git 克隆沙箱）
| 步骤 | 结果 |
|---|---|
| 应用 14 页补丁 | ✅ 14 文件改动 |
| 构建 + validate + facts + tests | ✅ 全过 |
| `git revert --no-edit HEAD` | ✅ 干净回滚 |
| 回滚后再跑构建与三项门禁 | ✅ 全过 |
| **与原始基线的差异** | **0 文件** |

**结论：回滚路径可用，且能回到与提交前完全一致的状态。**

### 一个护栏（今天新增）
`apply_cohort.py --apply` 现在默认目标为生产仓库时**拒绝执行**；
沙箱演练必须 `--site-dir /tmp/<sandbox>/site`，生产执行入口 `execute_cohort.sh` 显式带
`--i-know-this-is-prod`。周检含 `site_repo_guard.py`（冻结期内站点仓库必须干净）。

## K. 执行后重提索引（2026-12-02 加）
14 页改的都是 **title/meta**，发布后要通知搜索引擎重抓，否则新标题只能等自然重抓。

`execute_cohort.sh` 已加第 6.5 步：
```bash
( cd 06-site/anari-new-site && node scripts/build-indexnow.js --submit )
```
- 该脚本**默认 dry-run**，只有 `--submit` 才真的提交
- 设计为**永不阻塞**（网络错/4xx 只告警，退出码 0）——不会让执行流程失败
- 手动补跑：`npm run indexnow:submit`

沙箱实测（dry-run）：识别到 6 个 lastmod 变化的 URL 待提交。

## L. 线上标题核对（2026-12-02 加，执行链第 6.6 步）
`deploy-sync-check` 只比整体指纹，**不看每个页面的标题**。若某页没部署成功或 CDN 未刷新，
12-28 会把它算成「没变化」→ 误判补丁无效。

```bash
python3 scripts/knowledge/cohort_live_check.py --expect new   # 执行后必须 14/14 是新标题
python3 scripts/knowledge/cohort_live_check.py --expect old   # 执行前应为 14/14 旧标题
```
实测（2026-12-02 执行前）：`--expect old` → **14/14 符合**；`--expect new` → 0/14（预期，
说明工具能分辨两版）。带 3 次重试（/products/fora 有一次瞬时失败）。

## M. 基线复核（2026-12-02 已做，12-13 前再做一次）
对比对象：`cohorts/2026-12.json` 里每页的 `impressions_28d/clicks_28d/position` vs **重新拉**的
GSC 11-03~11-30 页面维度数据。

```bash
python3 scripts/gsc_pull.py --start 2026-11-03 --end 2026-11-30 --out /tmp/gsc-base-verify.json
# 逐页比对（阈值：偏差 ≥15% 或 ≥20 展示 即视为漂移）
```

**2026-12-02 实测**：当时 14 页偏差全部在阈值内（最大 −6 展示），**0 页漂移**；
全站该窗口 64 点击 / 9,201 展示 / 位次 20.15。→ **基线可用于 12-28 对比。**

若 12-13 前复核出现漂移，处理：更新 cohort 基线数值并在报告里注明"基线已重算"，
**不改判定阈值**（阈值是预注册的一部分）。

## N. 月度循环前置：来源校准（2026-12-03 加）
`cycle.py` 抓的是 `knowledge/sources.json` 里的 URL。若里面是博客首页，抓回来只有导航，
**蒸不出任何卡片**（实测：53 个来源 md → 可蒸馏 0）。

所以每次跑 cycle 之前先做 3 件事：
```bash
python3 scripts/knowledge/sources_consistency.py   # 1) 看两个来源文件是否一致
python3 scripts/knowledge/distill_queue.py          # 2) 看上次剩没剩真文章
# 3) 人工：把 sources.json 里的首页 URL 换成具体文章（1-3 条），再跑 cycle
```
判据：`distill_queue` 显示「可蒸馏待办 ≥1」才值得跑 cycle；否则 cycle 只会增加索引页噪音。

## O. 12-28 判定后必做：查询类型分层（2026-12-04 加）

**若判定 FAIL 或 INSUFFICIENT，先跑这一步再写结论**：
```bash
python3 scripts/knowledge/cohort_query_mix.py --start 2026-12-13 --end 2026-12-26
```
它按 GSC `page+query` 维度输出每个主判页的 top 查询与类型：
| 类型 | 含义 | 结论怎么写 |
|---|---|---|
| `brand` | 品牌/导航查询 | 点击无意义，不算失败 |
| `intent_or_question` + 零点击 | 问句型，AI 概览常吸走点击 | 写「点击天花板受外部限制」，不写「标题无效」 |
| `other` + 位次 9–15 | 长尾意图词 | 这里才是「标题没接住意图」 |

依据卡片：`high_position_zero_clicks_serp`（own_data）。
**顺序不能反**：先分层，再定性；否则会把 SERP 特性误判成补丁失败。

## P. 判定后的动作树（2026-12-05 加）

> 判定只有三档，但**每档之后做什么**必须有预先约定的动作，否则容易「临场找个理由继续」或「一怒回滚」。

### P1. PASS（主判 ≥6 点击）
1. **不回滚**：11 页标题保留
2. 写 `reports/2026-12-28-verdict.md`，并更新 `STATUS.md` ③ 为「已通过（≥6/14 天）」
3. **第二批**：`cohort_batch2_candidates.py`（候选 <10 → 按预注册作废，转内链/参数页实验）
4. 若「问句型页」也涨了 → 在 verdict 里单列，作为**反例**（原本预期这类涨不动）
5. 把验证结果写进 `knowledge/rules.json` 对应规则的 `verification` 字段

### P2. INSUFFICIENT（正好 5 点击）
1. **不写 PASS、不写 FAIL**
2. 延长观察：`gsc_pull.py --start 2026-12-13 --end 2026-12-31`，用 **21 天窗口**重跑
   `cohort_verdict.py --gsc <21d 文件>`（脚本会按覆盖检查；21 天口径在预注册里已允许）
3. 若 21 天仍 5 → 写「数据不足（统计力 55%）」，**不判无效**；下一批改用更高曝光的页

### P3. FAIL（≤4 点击）
**先做三件事，再决定是否回滚**（顺序不能反）：
1. **分层**（第 O 节）：主判页 top 查询类型 → 决定是「外部限制」还是「补丁无效」
2. **位次**：`cohort_verdict` 的「位次恶化检查」是否超 3 位 → 超阈不判 PASS 已实现；
   若位次也恶化 → **回滚**（runbook J）
3. **AI 概览**（报告骨架 5b 节）：若 6 页里 ≥3 页 top 查询为商业意图 → 写「未测出（含 AI 概览压制）」
**回滚判据（写死）**：仅当「位次恶化 >3 位」**或**「分层显示 3+ 页属 other + 位次 9–15 且零点击」才回滚；
否则保留标题（保留比回滚便宜，且改动本身无副作用）。

### P4. 任何结论之后（三件收尾）
```bash
python3 scripts/knowledge/execution_audit.py        # 证据链
python3 scripts/knowledge/objective_status.py       # 三部分现状
python3 scripts/metrics/run_log.py append --agent R1-lead --task "12-28 判定：<结论>" --output <报告> --qa pass
```
并把「这次验证推翻了/确认了哪张卡」写进 `knowledge/rules.json` 的 `verification` 字段——
**没有这一步，③ 就只是「跑过一次」，不会改变下一次的行为。**

记录命令（2026-12-05 新增）：
```bash
python3 scripts/knowledge/rule_verification.py set no_execution_no_verdict \
    --verdict confirmed --evidence reports/2026-12-28-verdict.md --note "<一句话>"
python3 scripts/knowledge/rule_verification.py list     # 看哪些规则被验证/未验证
```

`verdict` 四档：`confirmed` / `refuted` / `inconclusive` / **`tested`（只被合成数据或自测覆盖，不等于真实数据确认）**。
**12-28 的结论要写成 confirmed/refuted；不要用 tested 充数。**

### P4b. 归因台账 + 卡片回写（2026-12-06 加，**缺这步③就断链**）
```bash
# 1) 台账记结果（不写就永远是 pending，周检会报红）
python3 scripts/knowledge/attribution_ledger.py update --experiment cohort-2026-12-titles \
    --result pass|fail|inconclusive --evidence reports/2026-12-28-verdict.md
# 2) 若这次判定改动了某张卡的 claim：先查依赖，再改卡，再改下游
python3 scripts/knowledge/card_dependents.py --card <card_id>
```
**规则**：判定结果如果支持/推翻了某张卡（如「标题改写能提 CTR」），**必须回写那张卡**，
否则技能文件会继续教下一批人做已被证伪的事。改完跑 `audit.py` 与周检。
