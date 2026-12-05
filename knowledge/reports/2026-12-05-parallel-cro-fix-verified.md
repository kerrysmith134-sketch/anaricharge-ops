# 并行团队 CRO 修复已上线（2026-12-05 核对）

## 他们改了什么
提交 `2916ad14 fix(cro): 询盘成功页两态`（3 个文件：`/inquiry`、`/ru/inquiry`、`/es/inquiry`，+33 行）
- QA 实测：Turnstile 失败时 Worker 记 `turnstile_failed`，但成功页仍显示"Thank you"→ 用户误以为已提交
- 修法：成功页读 `localStorage.anari_d1_status`；非 `ok` 时显示警示 + 邮件/WhatsApp 兜底
- 他们自述门禁：validate 335 页 0 error / tests 35 pass / facts 65

## 我方独立核对（不采信自述）
| 项 | 结果 |
|---|---|
| 线上 `/inquiry` | **200** · 含 `anari_d1_status` |
| 线上 `/ru/inquiry` | **200** · 含 |
| 线上 `/es/inquiry` | **200** · 含 |
| 部署同步 | ✅ sitemap 指纹一致 · `site_commit=2916ad1` = HEAD |
| **是否碰 12-13 队列 11 页** | **否**（只改 3 个 inquiry 页）→ 不构成观察窗污染 |

## 为什么这条对我们重要
询盘是北极星入口。**"用户以为提交成功、其实没落库"是最坏的漏斗故障**——
它让所有上游努力（内容/GEO/外链）都白费，而且 D1 里看不到。

他们这次的修复方向正确：**不显示虚假成功**。这与我方 11-10 审计里的同一原则一致
（当时 D1 落库失败时成功页也不该说"已收到"）。

## 一个观察（记录，不干预）
他们的 `workers/*` 仍有 4 个未提交改动（newsletter 迁移/worker/wrangler/deploy 脚本）。
按 R12/R14 不替他们 commit；我方 12-13 的 0.5 步只查 `site/`，不受影响。
