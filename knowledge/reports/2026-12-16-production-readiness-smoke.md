# 生产就绪真实数据验收 · 2026-12-16

> 用户要求：PR #6 已过代码质量/自动化回归 → 下一阶段优先 **真实数据 smoke**、**Brevo 侧生命周期 vs D1 ledger 一致性**、
> **需求证据 → 高质量询盘反馈 的完整闭环**。
> 结论先行：**smoke 通过（production_go=True, blockers=0）**，但团队**还不能称生产就绪**——
> 真实数据里发现 4 个集成缺陷，已修 4 个；闭环跑通但**没有一条 P1 商业证据**（0 条）。

## 0) PR #6 合并
- CI：Python 3.12 / 3.13 两个 job 全 pass（run 49816694666）
- 独立复跑：`/opt/homebrew/bin/python3.12 -m unittest ...5 个模块` → **96/96 OK**（合并前）
- **PR #6 已合并** → main `7fc35e6`（merge commit，之前 head `20e9103`）

## 1) 真实数据 smoke：`production_readiness.py`（只读，不打印 PII）

```bash
python3 -m scripts.metrics.production_readiness \
  --ledger 08-execution/inquiry/lifecycle.jsonl \
  --gsc-snapshot 08-execution/gsc-20261216.json \
  --site-workspace "$PWD" --probe-d1 \
  --out 08-execution/tech/2026-12-16-production-readiness.json
```

**第一次跑：`production_go=False`，blocker=1：`d1_live: D1 live status is DEGRADED`**
- `d1_live_read`: `live_read_ok=true` 但 `oauth=expired`、`token=present` → level DEGRADED
  （读是成功的：走 token fallback；但 OAuth 过期 → 按设计不允许 GO）
- 处理：`bash scripts/tools/wrangler_oauth.sh whoami`（会刷新 OAuth token；expiration → `2026-12-16T16:03:04Z`）
- 复跑：`d1-auth: OK · oauth=valid · live-read=ok (wrangler)` → **`production_go=True`，blockers=0**

| 检查 | 结果 |
|---|---|
| lifecycle_ledger | ok · records 2（sal 1 / saqo 1）· saqo_integrity_anomalies 0 · intake not_required 2 |
| gsc_snapshot | ok · window 11-17~12-14 · data_state all · 837 queries · 332 pages · age 1.02h · 无 GenAI 段（非必需）|
| d1_live_read | ok · level OK · oauth valid · live_read_ok true |
| safety | read_only ✓ · lead_pii_emitted: false · d1/crm/website mutations: false |

**运维坑（已记录）**：OAuth token 过期时 smoke 会假红（DEGRADED）→ 先跑 `wrangler_oauth.sh whoami` 刷新再跑。

## 2) Brevo 侧生命周期结果 ↔ D1 ledger 一致性

- `brevo_crm.py verify` → **账本里该推的 2 条 · Brevo 有 2 条 · ✅ Deal、D1 账本与联系人关联一致**
- 逐条比对：

| | SAL 记录 | SAQO 记录 |
|---|---|---|
| ledger status | sal | saqo |
| Brevo deal_name | `SAL · Uruguay · commercial-fleet-charging` | `SAQO · Sénégal · public-dc-fast-charging` |
| Brevo amount | 0 | **80,000** = ledger pipeline_value |
| deal_description | status=sal; qualification=2/6 | status=saqo; qualification=6/6 |
| linkedContactsIds | 17 | 18（都 linked） |
| **deal_stage** | `2dfd4de6…` | **同一个 `2dfd4de6…`** |
| stage_updated_at | 2026-11-10T18:10:55Z（= created_at）| 2026-11-12T06:42:11Z（= created_at）|

**判定**：
- 名字 / 描述 / 金额 / 联系人关联 / 六条件数 **一致** ✅
- **但 Brevo 的 `deal_stage` 从未被推进**：两条 deal 是同一个默认 stage，`stage_updated_at == created_at`
  → 「SAL → SAQO」这个**生命周期结果只存在于 deal_name/deal_description 文本，CRM 的 stage 字段没有反映**
  （Brevo 无公开 pipeline/stage 列表 API：`/crm/pipelines` 404、`/crm/deals/pipelines` 400，实测）
- **结论：Brevo 侧生命周期结果 ≠ D1 ledger（stage 层不一致）** → 需要销售在 Brevo UI 把 Sénégal 的 deal 推到对应阶段
  （或拿到 stage id 后由脚本 PATCH；当前无 stage 名称接口）

## 3) 需求证据 → 高质量询盘反馈：真实数据跑完整闭环

链路（全部真数据）：`gsc-20261216.json`（11-17~12-14）
→ `topic_demand_gate` → `opportunity_rank` → `lead_priority report`（D1 ledger）→ `commercial_topic_priority`

### 3.1 结果

| 环节 | 结果 |
|---|---|
| topic_demand_gate（queue 12-14 去重后）| **PASS 5 · REVIEW 8 · FAIL 2**（skipped: no-slug 9 · duplicate-slug 3）|
| opportunity_rank | 152 页 · total opportunity 96.0 clicks · 冻结/实验页已剔除 · 全部 `deferred_by_site_freeze` |
| lead_priority report | records 2 · sales_eligible 2 · feedback_eligible 2 · **current_saqo 1** · **confirmed_pipeline_usd 80,000** · won 0 |
| content_path_feedback（修后）| `/products/aquila`（1 条 SAL）· `(unknown)`（1 条 SAQO）|
| commercial_topic_priority | 15 topics：**P1_COMMERCIAL_PROOF 0** · P2_COMMERCIAL_SIGNAL 9 · P2_SEARCH_OPPORTUNITY 3 · P3_WEAK_DEMAND_REVIEW 1 · HOLD_INSUFFICIENT_EVIDENCE 2 |

- 所有 topic 的 `direct_content_paths = []` → **has_commercial_proof=false**
- 9 条有 `has_commercial_signal=true`：来自 **product/segment 邻近信号**（dc_ev_charging 1 条 SAQO / $80k）——不是内容路径归因
- 全部 `site_action_status = deferred_by_site_freeze`（R16 至 2027-01-05；publication_authorized=false）

### 3.2 闭环的结论
**链路跑通了（每个环节有真实输出、口径对齐）**，但**证据链没闭合**：
1) SAQO 记录 `content_path=""`、`attr_first=""` → 完全无法归因到内容页
2) 唯一带路径的 SAL 是 `/products/aquila`，**不在内容队列 topic 里** → 没有 topic 能拿到 P1
3) 因此 0 条 P1_COMMERCIAL_PROOF：**「需求证据 → 高质量询盘"的反馈回路存在但还没打通到可执行优先级」**

## 4) 真实数据发现的 4 个集成缺陷（已修 + 测试）

| # | 位置 | 缺陷 | 修复 |
|---|---|---|---|
| 1 | `lead_priority._path_key` | 真实 `content_path` 是 track.js 的**JSON 数组** `[{"p":"/inquiry","t":...}]`，旧代码当路径字符串 → 产出垃圾 key `/[{"p":…}]` | 解析数组取**入口页**；入口是表单页/缺失时回退 `attr_first.referrer` 的同站路径（外站不用）。+4 tests |
| 2 | `opportunity_rank` | GSC 页有 `#anchor` 变体（同页两条）→ normalize 后重复 → commercial join 报 `duplicate normalized page` | `aggregate_page_rows()` 按 normalized path 聚合（sum impressions/clicks，加权位次；代表 URL 去 fragment）。+1 test |
| 3 | `topic_demand_gate` | 队列有 9 条无 slug 的非新页项 + 3 条重复 slug → demand rows 出现空/重复 slug → commercial 报 `duplicate demand slug` | 跳过 no-slug 与重复 slug（打印 skipped 计数）|
| 4 | `production_readiness` | 文档让用 `python3 scripts/metrics/production_readiness.py`，但会 `ModuleNotFoundError: No module named 'scripts'` | `try/except` bootstrap sys.path（直接运行与 -m 都可）|

回归：`python3.12 -m unittest` 5 个模块 **101/101 OK**（原 96 + 新增 5）。
修复提交：见 git log（本报告同批）。

## 5) 仍未闭合 → 下一步（按用户要求）

1. **内容路径采集（最优先）**：SAQO 的 `content_path` / `attr_first` 空；需要查 track.js → worker → D1 → ledger 哪一环丢
   - 建议：按两个 submission_id 对 D1 原行 / worker 日志核；补 `attr_first.referrer` 兜底（已做）
2. **把 `/products/aquila` 这类产品页纳入分析/队列** 或让 content feedback 能被 topic 使用（现在是「有路径，无 topic」）
3. **Brevo stage**：销售要把 Sénégal SAQO deal 推到正确 stage；否则 CRM 的 stage 报表看不到 SAQO
4. **数据量**：2 条 ledger（1 sal + 1 saqo）→ P1  commerc  proof 需要更多带路径的 SAQO/won；当前只能 descriptive。

## 6) 追加：SAQO 记录为什么没有内容路径（D1 原行核查，只读）

`d1_query.py sql` 对两条 submission 的非 PII 字段：
| 字段 | SAL 3e83d52a | SAQO ad436b61 |
|---|---|---|
| created_at | 2026-11-10T17:38:22Z | **2026-11-11T19:12:06Z** |
| form_type | nurture | nurture |
| anon_id / session_id | 有 / 有 | **NULL / NULL** |
| attr_first | 有 | **NULL** |
| attr_last | 有（referrer /products/aquila）| 有（referrer `/about?utm_source=chatgpt.com`，landing /inquiry，line C-organic）|
| content_path | `[{"p":"/inquiry","t":…}]` | **NULL** |

→ **缺口在 D1 采集层（不是 ledger sync、不是 _path_key）**：11-11 那条 submission 的 anon_id/session_id/attr_first/content_path 全 NULL，
只有 attr_last（referrer=/about?utm_source=chatgpt.com）。属 11 月上旬旧版采集的遗留。
- 可选补救：`_content_key` 再加 attr_last.referrer 兜底 → SAQO 会归到 `/about`（不是需求主题，意义有限）；本轮**未改**
- 要真正闭环：查 11-11 前后 track.js/worker 版本的 anon/session/content_path 缺失原因；并对「无 attr_first 的旧记录」单独标注
