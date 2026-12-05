# 并行团队 newsletter 改动对 12-13 的风险核对（2026-12-05）

## 背景
站点仓库有未提交改动（并行团队在写）：`workers/leads-worker.js`、`workers/wrangler.toml`、
`workers/migrations/2026-12-05-newsletter.sql`、`scripts/tools/deploy-site.sh`。
另有已提交 `3911c869 feat(newsletter): 全站页脚 newsletter 订阅（Brevo double opt-in）`。

## 核对结论（逐项）
| 项 | 结论 | 证据 |
|---|---|---|
| newsletter 迁移是否已应用到生产 D1 | **是** | `PRAGMA table_info(newsletter_signups)` 返回 9 列（id/email/name/source/status/brevo_status/ip_hash/created_at/confirmed_at）|
| newsletter 会不会动询盘链路 | **不会** | 新增独立端点 `POST /newsletter`，代码注释明确「不复用询盘的 consent 语义」；询盘仍走 `/nurture` |
| 为什么订阅走 DOI | 合规/送达率 | 代码注释：双重确认才进营销列表（GDPR 口径）|
| `deploy-site.sh` 未提交改动 | **向后兼容** | 新增 `DEPLOY_USE_OAUTH=1` 时才剔除 `CLOUDFLARE_API_TOKEN`；默认行为不变 |
| 对 12-13 publish 的影响 | **无阻断** | 我们调的是同一脚本；若他们提交，行为默认不变 |

## 仍需注意
1. **部署顺序**：他们应先应用迁移再部署 worker —— 现状已满足（表已存在）
2. 若 12-13 当天 `deploy-site.sh` 正好处于半改状态，publish 的自动部署可能失败 →
   **当天第 5 步失败就按 runbook 走手动 `deploy-site.sh`，不要临时改脚本**
3. 页脚新增订阅表单**不改询盘表单**，但会增加页面元素 → 12-13 线上标题核对只看 `<title>`，不受影响
4. 他们的改动**不要替他们 commit**（R12/R14），周检「站点仓库干净」在对方在写期间会报红，属正常

## 结论
**newsletter 改动与 12-13 的 11 页标题实验无冲突。** 唯一需要盯的是部署脚本当天是否稳定。
