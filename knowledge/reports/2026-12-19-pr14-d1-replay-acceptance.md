# PR #14 验收：本地 CI + 生产 D1 只读回放 · 2026-12-19

> ChatGPT 最新提交：PR #14 `fix(metrics): backfill missing D1 attribution into lifecycle ledger`
> 分支 `fix/lifecycle-attribution-backfill-2026-12-18` · 原 head `78967a62` → 同步 main 后 **`055bb03`** → 已合并 **`6e63b60`**
> 关闭 ChatGPT 列的 3 个 blocker：本地完整 CI / 生产 D1 只读回放 / 分支同步 + 独立 Review。

## 1) 本地 CI（R17）
| 运行 | 结果 |
|---|---|
| PR worktree `bash scripts/tools/local_ci.sh --ops-only`（head 055bb03）| **全绿** · ops py_compile pass · ops unittest pass → `08-execution/tech/local-ci/20261219-144230-pr14-worktree.md` |
| main 全量 `bash scripts/tools/local_ci.sh`（f3f1010）| **全绿** · ops py_compile / ops unittest / site verify-gates 7 道+lint / site lead-capture-worker tests → `08-execution/tech/local-ci/20261219-144304.md` |
| 本地 python3.12 复跑（PR head）| Lead Priority **141/141** · Brevo CRM **18** + lifecycle **31**（与 ChatGPT CI 数字一致）|
| GitHub Actions（head 055bb03）| Lead Priority 3.12/3.13 pass · Brevo CRM 3.12/3.13 pass（4/4 job）|

## 2) 生产 D1 只读回放（credentialed, read-only）
**方法**：把 main 的 `08-execution/inquiry/lifecycle.jsonl` 复制到 PR worktree → 用 PR head 的
`python3 scripts/metrics/lead_lifecycle.py sync` 对 **D1 只读**查询、只改本地 ledger 副本。

**输出**：
```
sync 完成：D1 记录 2 条，本次新增 0 条、元数据更新 2 条，待人工复核 0 条；
归因字段回填 2 项，归因冲突 0 项（账本共 2 条）
```
**pre/post diff**：只有 `attr_last` 被回填（2 条都是从 None → 值）；`attr_first` / `content_path` **没有变化**。

| submission | status | content_path | attr_first | attr_last（本次回填）|
|---|---|---|---|---|
| `3e83d52a` | sal | `[{"p":"/inquiry",...}]` | referrer `/products/aquila` | referrer `/products/aquila` · landing `/inquiry` · line other |
| `ad436b61` | saqo ($80k) | **空** | **空** | referrer **`/about?utm_source=chatgpt.com`** · landing `/inquiry` · line C-organic |

**结论（回答 ChatGPT 要的"历史 SAQO 是否有可回填的真实归因值"）**：
- 回填机制**生效**（2 项 attr_last，0 冲突；非空本地值未被覆盖）
- **但历史 SAQO 的 `content_path` / `attr_first` 在 D1 里仍是空 → 没有页面路径可回填**
- 回填后重跑 `lead_priority report`：`content_path_feedback` 不变 → `/products/aquila`（1 SAL）、`(unknown)`（1 SAQO）
  → **P1_COMMERCIAL_PROOF 仍为 0**（如实）；SAQO 的页面归因仍是 unknown
- 新增的 `attr_last.referrer=/about?utm_source=chatgpt.com`：这是 **last-touch referrer**，不是 content-path 归因，且 `/about` 不在 commercial page family → **只作观察，不计入页面反馈**

## 3) 分支同步 + 独立 Review
- 把 `origin/main`（f3f1010）merge 进 PR 分支 → merge commit `055bb03`；PR 0 behind / mergeable；已 push
- 独立 review 读过的关键点（无 blocker）：只回填 missing 字段；非空本地值 immutable；冲突只存 SHA-256 哈希+字段名+首次时间（不复制原文）；`_snapshot_value` 把 NULL/空串/`[]`/`{}`/JSON null 当缺失；`_snapshot_values_equal` 用 canonical JSON 保类型（`True != 1`）
- 合并：PR #14 **merged → `6e63b60`**；合并后 main 复跑 Lead Priority 141 / Brevo 18 OK
- 合并后已对 main 的 ledger 正式执行 `lead_lifecycle.py sync`：**回填 2 项 attr_last，冲突 0**（本地 ledger，不改 D1）

## 4) 这对"哪些页面带来高意向询盘"的结论
- **仍然只有 `/products/aquila`（product）有直接内容路径证据 = 1 SAL**
- **SAQO $80k 仍无法归因到页面**（content_path/attr_first 空；仅 last-touch referrer `/about?utm_source=chatgpt.com`）
- solution / cost / partner 页面：0 条直接证据 → 不编
- 这符合 PR #14 的设计：回填不会凭空造出页面路径；D1 没有值就保持 unknown

## 5) 下一步（真实询盘数据验收）
1. **页面路径采集**：SAQO 这类记录缺少 content_path 是 **analytics consent 门禁** 的结果（track.js）→ 不能绕过、不能补造
2. 解冻后（R16 至 2027-01-05，用户批准后再动）评估 **conversion-context 字段**（表单进入页/显式 CTA 上下文），与 analytics-consent 的历史 path 分开——需要隐私评审（PR #14 audit 已列为 frozen-site follow-up）
3. D1/GSC 的"商业阶段"读数：目前只有 2 条 ledger（SAL 1 / SAQO 1）；样本太小，只能报计数，不能报转化率
4. 下一轮仍以 **高质量询盘 / SAQO** 为最终评价，不以曝光或 AI 引用数充数

## 6) 边界
- 未改 D1（只读）、未改 Brevo、未发布内容、未动站点/R16 实验
- 唯一写入：本地 `08-execution/inquiry/lifecycle.jsonl`（attr_last 回填 2 项，gitignored）；以及 git（PR/报告）
