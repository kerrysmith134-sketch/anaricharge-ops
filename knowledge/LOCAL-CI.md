# 本地 CI（GitHub Actions 被 billing 阻塞时的替代门禁）

**2026-12-15 用户指令：GitHub billing 不充值，用本地 CI 替代。**

## 为什么
GitHub Actions 在 Private 站点仓被拒跑，annotation 原文：
> The job was not started because recent account payments have failed or your spending limit needs to be increased.

→ runner 空、steps=0、失败在启动前。**这类红叉 ≠ 测试失败。**
Public 的 ops 仓 Actions 正常（可继续用），site 仓用本地 CI。

## 怎么跑
```bash
# 两仓都跑（默认）
bash scripts/tools/local_ci.sh
# 只跑站点 / 只跑运营
bash scripts/tools/local_ci.sh --site-only
bash scripts/tools/local_ci.sh --ops-only
# 验 PR worktree（先 merge main 进去）
SITE_DIR=/path/to/worktree bash scripts/tools/local_ci.sh --site-only
```
- 报告：`08-execution/tech/local-ci/<timestamp>.md`（含两仓 HEAD/dirty + 每条门禁 pass/fail）
- 退出码：0 全绿 / 1 有失败

## 覆盖（= GitHub workflows 的本地等价）
| 来源 workflow | 本地 |
|---|---|
| `site-gates.yml` 7 步 + 执行位 + lint | `scripts/tools/verify-gates.sh --quiet`（多覆盖 page factory / feeds / hreflang / flywheel 等）|
| `lead-capture-worker` tests（PR #59 起）| `node --test tests/lead-capture-worker.test.js`（若存在）|
| `ops-seo-tests.yml` | `python3 -m unittest scripts.metrics.test_growth_trend scripts.ops.test_workflow_run` |
| `brevo-crm-regression.yml` | `python3 -m unittest scripts.metrics.test_brevo_crm scripts.metrics.test_lead_lifecycle` |
| compile 步骤 | `python3 -m py_compile`（用临时 `PYTHONPYCACHEPREFIX`；`compileall` 写 ~/Library/Caches 被沙箱拒）|

## 规则
1. **PR 合并前必须本地 CI 全绿**，并在 PR 里贴报告路径（取代 GitHub 要求的检查）。
2. GitHub 上红叉若 annotation 是 billing → 记录"未运行"，不当测试失败；不重试、不充值。
3. 本地 CI 有失败 → 真失败，先修。
4. `--site-only` 的 site 检验最好在 **merge main 之后的 worktree** 上跑（PR 分支通常落后 main）。


## Worker 的 wrangler 认证（2026-12-15 修复）
- **坑 1**：直接跑 wrangler → HOME=~kerrychu → 用已过期/未登录的 ~/.wrangler → `Not logged in`
- **坑 2**：`.secrets/cf_token` 的 API token 已失效（whoami: Failed to retrieve account IDs）
- **可用**：`.tools/home` 下的 OAuth（kerrysmith134@gmail.com，scopes 含 workers_scripts:write / d1:write）
```bash
bash scripts/tools/wrangler_oauth.sh whoami          # 设置 HOME=.tools/home 并 unset CLOUDFLARE_API_TOKEN
cd 06-site/anari-new-site/workers && bash ../../../scripts/tools/wrangler_oauth.sh deploy
```
- 记录：2026-12-15 用 OAuth 部署 anari-leads → Version ID `d6c0b698-e9c4-41ca-b6d5-81e7979e4420`；PR #59 已合并+站点已发布
