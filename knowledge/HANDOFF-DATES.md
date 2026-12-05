# 日程交接卡：12-08 / 12-13 / 12-20 / 12-28（任何会话都能照做）

> **为什么有这个文件**：这四步不能依赖"某个会话还在跑"。
> 若负责的会话已结束，新会话（或人）照本文件即可执行，无需读历史对话。

> ⚠️ **节奏预判（2026-12-05 算过）**：上次采样 2026-12-02 04:07，门槛 6.5 天 → 最早 **12-08 16:07**（系统本地时）。
> 而 GEO 排期档是 **12-08 14:00 北京 = 08:00 CAT**，距上次仅 **6.16 天 < 6.5** → **周二档会被节奏守卫拒绝**。
> → **正常做法：让周二档报「未到」，改到 12-10 周四档采样（8.16 天，符合每周一次）**。
> 不要为了让周二档跑通而 `--force` 或调低门槛（那是事后迁就排期）。

## 一、GEO 8 周采样：**已完成（8/8）· 2026-12-05 判定「开始被引」**

> 2026-12-05 17:00 并行会话跑完第 8 次（14 条，被引 3）；累计被引 **4 次 ≥2** →
> 按协议转「归因」阶段（报告：`reports/2026-12-05-geo-8th-sample.md`）。
> **12-08/12-10 不再需要采样**；下一步是复制被引页结构到 `/cost/`（单变量复测）。

> **排期档行为（12-05 起）**：GEO 排期档（周二/周四 14:00 北京）跑 `geo_ai_layer.py` 时，
> 因协议已完成会**主动拒采**并打印「8 周协议已完成（8/8）」——这是**预期行为，不是故障**。
> 需要额外复测（如 50kW 窄页实验）时加 `--extra`，额外样本不进 8 周口径。

### 已作废的旧计划（保留供追溯）：12-08 首试自动、失败转人工

> 2026-12-05 实测：`geo_ai_layer.py` **又能用了**（3/3 查询拿到回答+来源）。
> 12-03 的「只能人工」结论已过期。

> **口径提醒**：GEO 引用是**引擎依赖**的——2026-12-05 实测同一条身份型查询，
> Perplexity 层引用了我们（anariev 产品页），内置 web_search 层 0/4 出现我们。
> 报告必须写清「哪个引擎、哪条查询」，不得写成「AI 引用我们 / 不引用我们」。

### 首选：自动（约 5 分钟，12-08 **16:07 之后**才跑，否则 cadence 会拒绝）
```bash
python3 scripts/knowledge/geo_cadence.py                       # 确认已过门槛
python3 scripts/metrics/geo_ai_layer.py --ids Q01,Q03,Q05,Q06,Q10,Q11,Q13,Q16,Q19
```
**自动跑也会写采样台账**（`geo-citations-ai-history.jsonl`，`mode=auto`，含 per_query）——
原来只有人工 ingest 会写，`geo_cadence` 因此永远显示 7/8。
判定成功：每条 `answer_chars > 0` 且 `sources` 非空。
**脚本现在会标 `⚠️低置信`（来源空或回答<1500字 = 疑似页面没渲染完），并从被引率分母里排除**——
这些条要**人工补测**，不能当「未被引」。（12-05 实测：同一条 Q19 两次 3598字/8来源，
第三次 1146字/0来源，属渲染不全。）
低置信 ≥2 条 → 转下面人工。

### 兜底：人工（约 30 分钟）
1. 用**自己的 Chrome** 打开 `perplexity.ai`（登录态）；备选 Google 搜索（有 AI Overview 时）
2. 打开 `knowledge/data/geo-answers-2026-12-08.md`，按表跑 **≥9 条**（每簇 ≥2）
3. 每条记三字段（判据已写死在该文件顶部）：`cited_our` / `mentioned_our` / `top_domains`
   - 看不到来源列表 → 写 `?`（未知），**不要写 0**
   - 该查询没有 AI 回答 → `top_domains` 写 `no_ai_answer`
4. 入库：
   ```bash
   python3 scripts/knowledge/geo_manual_ingest.py --dry     # 先看解析
   python3 scripts/knowledge/geo_manual_ingest.py           # 再写入
   python3 scripts/knowledge/geo_ledger_check.py            # 台账检查
   ```
**验收**：`geo-citations-ai-history.jsonl` 新增 1 条，`checked ≥9`，`partial=false`。

## 二、12-13 · 执行 11 页补丁（已获用户授权，一条命令）
```bash
bash scripts/knowledge/execute_cohort.sh --apply --yes
```
**必须逐项看到**（缺任何一条就停，不要重试）：
| 步 | 期望 |
|---|---|
| 0 | `今天 2026-12-13` + `✅ 已过冻结期` |
| **0.5** | **`✅ site/ 干净`**（若报「有 N 个未提交改动」→ 并行团队在写，先等其提交，别硬跑）|
| 1 | `计划 11 页 · 可改 11 · 后验通过 11` |
| 2 | 应用成功（备份在 `/tmp/cohort-backup-*`）|
| 2.5 | `✅ bump 11/11 页` |
| 3-4 | build 通过 + 五道门禁全绿（`--test` 35/35、validate 0 error、facts PASS、入链、ci-static）|
| 5 | `✅ 发布完成：<sha>` |
| 6 | `线上已同步` |
| 6.6 | 线上 11 页标题核对 `符合 11` |
| 7 | 执行证据（`0/11` → `11/11`）|

### 若第 5 步失败（分两种情况，别混）
1. **push 失败**（`git log` 里没有新提交）→ 修好分支/门禁后重跑整条命令
   > 该路径 2026-12-05 已演练：`deploy-site.sh` 成功（1.91s，/、/inquiry、/privacy 均 200，
   > sync 指纹一致）。所以 12-13 若需手动部署，命令本身是通的。
2. **push 成功但部署失败**（`git log` 已有新提交、`deploy-site.sh` 报错）→ **不要 revert**，
   按顺序手工补齐：
   ```bash
   cd 06-site/anari-new-site && bash scripts/tools/deploy-site.sh
   bash scripts/tools/deploy-sync-check.sh          # 期望：已同步
   cd ../.. && python3 scripts/knowledge/cohort_live_check.py --expect new   # 期望：符合 11
   python3 scripts/knowledge/execution_audit.py     # 期望：11/11
   ```

**之后**：`python3 scripts/knowledge/execution_audit.py` 应显示 `11/11`。
**若失败**：不要手工修；回滚见 runbook J 节（`git revert <sha>` + 门禁复跑）。

## 三、12-20 · 7 天方向读数（**不判定**）
```bash
END=$(TZ=America/Los_Angeles date -v-2d +%F); START=2026-12-13
python3 scripts/gsc_pull.py --start $START --end $END --out 08-execution/daily/gsc-cohort-$(date +%F).json
python3 scripts/knowledge/cohort_verdict.py --gsc 08-execution/daily/gsc-cohort-$(date +%F).json --directional
```
**只写方向，不写 PASS/FAIL**（脚本会带 `📐 方向读数（非判定）`）。

**三条硬约束（12-20 当天核对）**：
1. `--start` 必须是 **2026-12-13**（窗口起点，不能因为 T-2 自己缩）；
2. `END` 必须 ≥ 12-18（覆盖 ≥5 天才够方向读数；只有 4 天 → 等到 12-21 再读）；
3. 拉数必须 `--data-state all`（默认已是 all；显式传 final 会少最近 2–3 天）。
→ 覆盖不足时脚本会拒绝，**不要加 `--force` 硬读**。

**读数时同步记三件事**（写进 `reports/2026-12-20-directional.md`）：
① 主判 7 页点击/展示与基线差；② `cohort_live_check.py --expect new` 确认线上已是新标题；
③ `cohort_contamination_check.py` 看窗口内有无他人改动。

## 四、12-28 · 14 天机械判定
```bash
# 1) 拉完整窗口
python3 scripts/gsc_pull.py --start 2026-12-13 --end 2026-12-26 --out 08-execution/daily/gsc-cohort-2026-12-26.json
# 2) 窗口内变更登记（谁动过队列页）
python3 scripts/knowledge/cohort_contamination_check.py --since 2026-12-13 --until 2026-12-26
# 3) 判定（阈值 ≥6；5 = 数据不足）
python3 scripts/knowledge/cohort_verdict.py --gsc 08-execution/daily/gsc-cohort-2026-12-26.json
# 4) 若 FAIL/INSUFFICIENT → 按查询类型分层再定性（runbook O 节）
python3 scripts/knowledge/cohort_query_mix.py --start 2026-12-13 --end 2026-12-26
```
**一条命令出报告骨架（推荐）**：
```bash
python3 scripts/knowledge/verdict_report.py --gsc 08-execution/daily/gsc-cohort-2026-12-26.json \
    --out knowledge/reports/2026-12-28-verdict.md
```
它会把「执行证据 / 窗口变更登记 / 机械判定 / 查询分层」填好，**结论与措辞仍需人写**。

**六道闸（2026-12-05 全部实测会拦；反向自测 `cohort_gate_selftest.py` 6/6）**：
1. 判定日未到 → 拒绝（12-28 之前不判定）
2. 窗口覆盖不足 → 拒绝（`--force` 跳不过数据缺口）
3. 执行证据 0/11 → 拒绝出 PASS/FAIL（不是出 FAIL；演练才加 `--ignore-execution`）
4. 数据文件里主判页 <5 → 拒绝（只能写数据不足）
5. 位次恶化 >3 位 → 即使点击达标也不判 PASS
6. 窗口内 title/meta 被改 → 拒绝（确认可忽略才 `--acknowledge-contamination`）

⚠️ 第 3–5 道闸是 12-05 才修好的：此前分别表现为「0/11 也报有执行证据」
「数据缺页仍判 FAIL」「位次恶化只在注释里、从未实现」。
**看到 PASS/FAIL 不代表闸都过了。**

**判读规则（写死）**：
- ≥6 点击 → PASS（假阳 2%）
- 5 点击 → **数据不足**，不写 PASS/FAIL
- ≤4 → **未测出（统计力 55%）**，不写「公式无效」
- 窗口内被改过 title/meta 的页 → 从主判剔除；剔除后 <5 页 → 只能写「数据不足」

## 五、做完之后（每次都要）
1. 会话里用 `python3 scripts/knowledge/objective_status.py` 出证据，再写结论
2. 结论写进 `knowledge/reports/2026-12-28-verdict.md`（或当天日期）
3. 更新 `knowledge/STATUS.md` 与本文档的「已完成」标记
4. 记 run log

## 六、如果日期已过还没做
补做也可以，但要**如实写「补做，非当日」**，并在报告里给出实际执行时间——判定结论的可信度取决于数据窗口，不是补做时间。

## 七、已排期（2026-12-04 用户批准，2026-12-04 创建）
| 日期（北京） | 任务 | schedule id | 到点做什么 |
|---|---|---|---|
| **2026-12-13 10:00** | 执行 11 页零点击队列补丁 | `schedule-e25cf318-9330-4ce1-9714-fd6e5469bc27` | `execute_cohort.sh --apply --yes` + 9 项核对 |
| **2026-12-28 10:00** | 队列 14 天判定 | `schedule-9125b72a-7d51-4a93-a9f1-f114fde4acb5` | 拉数 → 变更登记 → 三档判定 → 查询分层 |

两条都是 `RRULE:FREQ=DAILY;COUNT=1`（一次性），投递到固定会话（**不是新建会话**，符合 R13）。
**仍然需要人工的两步**：12-08 GEO 采样（要登录态浏览器）与 12-20 方向读数（只读、可选）。
