# GEO 自动采样的最终根因（2026-12-05）

## 结论
**自动采样不可行，12-08 必须人工。** 但这次拿到了确切原因，不再是"偶尔失败"。

## 三次尝试的实测
| 路径 | 结果 | 原因 |
|---|---|---|
| Perplexity `/search?q=`（12-03）| 只渲染侧栏 ~1900 字符 | 前端改版，表单需 JS 交互 |
| `wb.py nav` + `wb.snap`（12-05）| `snapshot` 报错 | 扩展面板干扰 |
| `wb.py nav` + `wb.eval`（12-05）| **`extension_error: Another browser extension has opened its own panel inside this page`** | **密码管理器/自动填充在 Google 页面上弹面板，挡住 evaluate** |

## 关键发现：`WB_KEEP_TABS=1`
`wb.py` 每次调用结束后会 atexit 关掉自己碰过的标签（R10 三层机制）。
所以「nav 一次、eval 一次」跨进程必然拿不到标签——**必须先设 `WB_KEEP_TABS=1`**。

## 为什么会话结束后浏览器仍干净
即使 eval/snap 失败，`wb.py hygiene` 仍能清理（实测「清理前 1 → 清理后 0」），
**失败不会留下标签**。

## 对 12-08 的影响
1. 人工采样路径不变（`HANDOFF-DATES.md` 第一节）
2. 若要尝试脚本化，唯一可行方向是：
   - 用一个**禁用扩展**的干净 Chrome profile
   - 且需在**同一进程**内完成 nav → 读文本（`WB_KEEP_TABS=1`）
3. 不建议在 12-08 当天现场调试——**先人工拿到 9 条，脚本化留到明年**

## 边界
本报告只证明"当前环境下自动读 Google/Perplexity 回答会失败"，不是"永远不行"。
换 profile 或换引擎后需重新实测。
