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

## 代码级核对（不只是"字符串存在"）
从线上 `/inquiry` 抓到的内联脚本逻辑（逐句）：

```js
var st = ""; try { st = localStorage.getItem("anari_d1_status") || ""; } catch (e) {}
if (st !== "ok") {
  t.textContent = 'We could not confirm your inquiry was recorded.';
  bd.innerHTML  = 'Please also email kerry@anaricharge.com or message WhatsApp +86 188 6620 5186 …';
  b.style.borderColor = "#b45309"; b.style.background = "rgba(180,83,9,0.07)";  // 琥珀警示色
}
```
**关键判断**：默认 `st = ""` → 即"读不到状态"时走**警示分支**（保守默认，方向正确）。
只有显式 `ok` 才显示原"已收到"文案。

## 边界（我没做的测试）
- **未做"强制失败"的浏览器级验证**（需伪造 localStorage 或关 D1）；按卡 `no_false_success_on_form_pages`
  的 falsifier，这只是**未测**，不等于通过。静态逻辑已确认保守默认，浏览器级验收留给下次浏览器空闲时。
- 该脚本只在 `?sent=1` 时运行；若表单跳转丢失该参数，警示不会出现（**已知边界**）。

## 第三层验证：脚本级双分支测试（2026-12-05 已做）
`scripts/knowledge/inquiry_banner_selftest.py`：从**线上** `/inquiry` 抽出那段脚本，用 Node + 最小 DOM 桩跑两例：
| 输入 | 期望 | 实测 |
|---|---|---|
| `anari_d1_status = "ok"` | 保持成功文案 | ✅ 保持 `Thank you` |
| localStorage 无该键（默认 `""`）| 警示 + 兜底 | ✅ `could not confirm…` + `mailto:` 兜底 |

**2/2 通过。** 已接进周检（第 30 项）。

**边界仍是**：这是**脚本分支**验证，不是浏览器端到端（网络/跳转/`?sent=1` 参数未覆盖）。
