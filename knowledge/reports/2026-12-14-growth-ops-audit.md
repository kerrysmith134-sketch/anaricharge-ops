# 2026-12-14 双仓库增长运营审计记录

## 审计范围与证据边界
- Website repo: kerrysmith134-sketch/anaricharge-website
- Ops repo: kerrysmith134-sketch/anaricharge-ops
- 核对时间：2026-12-14（GitHub API 时间为 UTC；用户时区 Africa/Johannesburg）。
- 本轮通过 GitHub 读取当前 main、相关代码/工作流、PR 元数据、提交历史和运营知识文件。没有直接访问 Cloudflare Dashboard、D1 生产数据库、GA4/GSC OAuth token、用户本机文件系统或浏览器登录态；因此不声称完成真实生产表单提交、D1 回读、线上部署或当前 GSC 拉数。

## 可确认的现状

### 网站仓库
- main 最新核对 HEAD：1d03ca1fe214b72e9d3dbaa2efb6eaf3f186dc70（2026-12-14）。
- 最近提交持续做标题、正文、IndexNow 更新；12-13 的 11 页 CTR 修复已由现有执行记录标记为上线，IndexNow 13/13 接受，线上标题校验 11/11。
- 第一批实验观察窗到 2026-12-26，正式判定 2026-12-28；提前改受测页面会污染实验。
- PR #56 fix(content): remove discontinued AC wallbox claim from homepage 仍 Draft/open，head a26e55d42c55d93ac3cfda198533200ed86f3bd8，未合并。它修正首页把 AC wallboxes 写成在售产品的事实错误，并在 fact library 加回归约束。
- PR #56 的 Site Gates 和 Browser Audit 运行均失败；PR Gatekeeper skipped（分支前缀 fix/ 不在该工作流自动处理的 seo/, content/, chore/, docs/, week 白名单内）。Cloudflare Workers bot 评论该提交部署失败。GitHub 作业步骤/日志在本次可用接口中不可读；根因未知。**不得合并或声称部署完成。**
- 主页错误文案当前仍在 main，修正只存在 Draft PR。产品事实以 website site/AGENTS.md 为准：AC 与便携线已下架，Castor 为 DC wallbox。

### 询盘链路
- site/inquiry.html 已具备 EN 主询盘两步渐进表单；第一步要求姓名、工作邮箱、国家/地区、项目类型，第二步预算/项目细节/功率/站点数/时间线/并网容量为可选。
- 询盘渠道包括 WhatsApp、邮箱、Web3Forms 兼容 fallback 和 Cloudflare Worker/D1。Worker 代码描述了 D1 先落库、Brevo 受 consent 控制、去重、限流、suppression 和 fallback 记录。
- 表单代码/Worker 静态存在不等于生产配置和真实端到端已验收。本轮没有 D1 生产读取权限或浏览器执行证据，当前生产可用性标记为 **未重新验收**。
- 运营知识中最近可明确引用的业务基线来自 2026-12-04：累计询盘 2 条；D1 为询盘真值。不能把此数字表达为 12-14 当日实时数。

### 数据与团队
- 2026-12-04 GSC 基线：窗口 2026-11-05~12-02，页面维度 69 clicks / 10,076 impressions / 0.68% CTR / 20.16 weighted position。它不是 12-14 实时数据。
- knowledge/cards/2026-12.json 实际含 131 张卡；knowledge/INDEX.md 原文写 65，属于明确的文档不一致，已在本次更新中修正。
- knowledge/reports/2026-12-skill-loading-gap.md 记录 54 个排期只显式点名 2 个技能；目前不能把知识库存在等同于执行时加载。
- 根级 AGENTS.md 的起始交接路径/目录图与当前被跟踪的仓库结构不一致；knowledge/STATUS.md 仍以 12-06 为更新日期，不能再单独用作 12-14 的现状依据。

## 本次已提交到 Ops PR 的治理修正
- 建立增长运营章程：明确 SAQO/Pipeline 北极星、真值数据源、P0–P3 优先级、任务-技能加载矩阵、实验保护、发布边界和日报证据标准。
- 修正 AGENTS 的接手入口与被跟踪目录说明。
- README 添加当前权威入口与历史资料边界。
- STATUS 增加 12-14 superseding addendum，补齐 12-13 实验已执行、PR #56 仍 Draft、GA4/D1 口径边界。
- INDEX 将 131 张卡的实际数对齐。
- 本 PR 是文档/运营治理变更，不等于对网站生产环境的修复或发布。

## 今天仍不能安全完成的事情
1. 修复/重跑 GitHub Actions 与 Cloudflare Workers Builds：当前作业日志不可读取，须在 GitHub/Cloudflare 控制台取得失败日志后定位，不可盲改 workflow 或绕过门禁。
2. 合并 PR #56：仍为 Draft 且必需门禁失败，等待失败原因和正常验收。
3. 执行第二批 6 页实验：先核对操作卡的所有前置条件与当前网站仓库状态；不能仅因为执行日期已到就跳过门禁。
4. 生产询盘真实验收：需对 EN/ES/RU/PT 表单、D1 写入、submission_id 幂等、fallback、通知和销售跟进做经授权的受控测试，避免把测试询盘混入真实商业统计。
5. 取得最新 GSC/D1/CRM 数据：当前轮没有 OAuth/生产 DB 权限，必须在授权数据连接/本地任务环境里运行官方拉数脚本。

## 2026-12-14 additional verification after the initial audit

- A new offline regression workflow was added in Ops PR #2: `.github/workflows/brevo-crm-regression.yml`.
- GitHub Actions run `49239835855` completed successfully on both Python 3.12 and Python 3.13.
- Both matrix jobs passed `py_compile` and ran the mocked Brevo CRM suite: **10/10 tests passed per Python version**.
- Tests cover contact lookup/create, no marketing-list enrollment on CRM-only contact create, fail-closed permission handling, Deal create/update association, dry-run write prohibition, and `verify` detecting/accepting contact associations.
- This validates the mocked client behaviour only. It does not verify Brevo production scopes, real contact/Deal data, D1 reconciliation, or deployment. PR #2 remains Draft pending controlled staging verification.


---

## 2026-12-14 follow-up: lifecycle integrity and release-gate evidence

### Lifecycle ledger P0 findings (implemented on website/Ops PR #2 branch)

A deeper read of `scripts/metrics/lead_lifecycle.py` found four integrity gaps that directly affect the SAQO / attributable Pipeline North Star:

1. `load()` silently skipped malformed JSONL rows. A later save could permanently remove the skipped source record.
2. Qualification flags were mutable without an appended audit event.
3. `set --value` could assign Pipeline value before SAQO/Won.
4. Read-modify-write was not serialized, so concurrent operators/agents could overwrite each other's changes.

These are now addressed on Ops PR #2: strict fail-closed JSONL parsing (including duplicate/missing IDs), atomic temp-file + fsync + replace, an exclusive file lock around transactions, before/after qualification events, and stage-gated nonnegative Pipeline amounts with event history.

**CI evidence:** PR #2 head `85fe429e25bdbf0c8093d70e72223effcddb1d78`, Actions run [49255929834](https://github.com/kerrysmith134-sketch/anaricharge-ops/actions/runs/49255929834) passed on Python 3.12 and 3.13. Each runtime completed 10 Brevo CRM tests + 11 lifecycle-ledger integrity tests (21/21 per runtime). These are offline mocked/unit tests; they do not validate the production D1 database, the actual local JSONL file, filesystem permissions, or a real Brevo tenant.

### Website PR gatekeeper interpretation

The current `.github/workflows/pr-gatekeeper.yml` intentionally treats `ops/*.md` as Tier B and `.github/workflows/*` as Tier C. Tier B/C runs the human-review checklist and exits non-zero. Therefore PR #57's Gatekeeper failure (Tier B docs) and PR #58's Gatekeeper failure (Tier C workflow change) are deliberate manual-review barriers, not failed page-content validations. Do not bypass this control merely to turn checks green.

### Cloudflare Workers Builds scope

The site repo's Cloudflare Workers Build integration reports failed branch builds on PR #56, #57 and #58, including docs-only PR #57. Cloudflare's current documentation states that Workers Builds settings (including Build watch paths) are managed in Workers Builds project settings, not Wrangler config. The relevant dashboard setting is Workers project → Settings → Build → Build watch paths. Restrict it to actual deployed/runtime inputs after the owner confirms the complete build input set. This should prevent docs-only branches from triggering irrelevant builds, but it does **not** explain the current build failures and must not be presented as a diagnosis.

### Current release blocks

- PR #56: Site Gates and Browser Audit failures remain unexplained because the available Actions API exposed no step/log artifacts. Cloudflare branch build is also reported failed. Do not merge/deploy until the failed Site Gates/Browser Audit are diagnosable and pass.
- PR #57: documentation only; Gatekeeper intentionally requires human review; Browser Audit failure logs remain unavailable.
- PR #58: path-check was changed to fail open (run Browser Audit whenever commit comparison cannot be established), but the latest scope-check still fails before visible step logs; rerun did not resolve it. Keep Draft until there is a successful observable run.
- No production D1/Brevo read/write, live Worker deployment or production site promotion was performed as part of this follow-up.

### Operator preflight before production promotion

1. Run strict read-only `lead_lifecycle.py list/show` against the actual operator ledger and resolve any malformed or duplicate records before the new fail-closed writer is used.
2. Validate `fcntl` lock behaviour and file ownership/permissions on the actual operator host (macOS/Linux only).
3. Run a controlled Brevo staging test with an approved test contact/deal: create/reuse contact, create/link Deal, re-read linked IDs, verify reconciliation, and confirm no marketing list membership unless consent explicitly exists.
4. Verify D1 rows, outbox delivery, sales notification and Brevo Deal link for one synthetic end-to-end inquiry; do not use a real prospect as the first test.
