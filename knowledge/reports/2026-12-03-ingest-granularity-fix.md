# 摄取粒度问题：尝试与结论（2026-12-03）

## 问题
`cycle.py` 摄取 28 个来源却只有 16 个能蒸馏成卡；12 个待蒸馏全是**博客首页/文档索引页**
（web.dev/blog 正文只有 1 行导航）。根因：`sources_110.json` 里 18 个 URL 指向 blog 首页。

## 尝试过：自动展开首页文章（`ingest.py --expand`）
| 站点 | 结果 |
|---|---|
| web.dev/blog | 静态 HTML 里**没有文章链接**（JS 渲染）→ 取到 0 |
| smashingmagazine.com | 同域 href 为 0 → 取到 0 |
| ahrefs.com/blog | 取到 3 条，但都是 `/blog/category/...` |
| backlinko.com/blog | 取到 3 条，但都是 `/tools/...` |

**结论：自动展开在不同站点上不可靠**（JS 渲染 + 导航噪音 + 每站规则不同），
硬做会产出一堆无价值页面，然后污染蒸馏队列。**已还原该改动**（`git checkout ingest.py`）。

## 采用的方案：人工校准来源 URL
把「博客首页」换成**已人工核实有具体主张的具体文章**（4 条）：
| 原 URL | 新 URL |
|---|---|
| ahrefs.com/blog/ | ahrefs.com/blog/long-tail-keywords/ |
| sparktoro.com/blog/ | sparktoro.com/blog/best-practices-are-meaningless-without-audience-research/ |
| semrush.com/blog/（第一条）| blog.hootsuite.com/content-distribution-strategy/ |
| semrush.com/blog/（第二条）| growth-memo.com/p/ai-search-meta-analysis-q4-2026 |

指向 blog 首页的来源：**18 → 14**。

## 一次险情（已避免）
写去重脚本时，把「URL 重复」的 8 条（含 `support.google.com/google-ads/`、`cxl.com/blog/`、
空串）都替换成了 growth-memo —— 会**销毁 8 个来源**。
`git checkout sources_110.json` 还原后重做，只改 4 条，并核对重复项只剩原有的 3 个。

## 现状
- `ingest.py --all` 实跑：新入库 25 篇、重复 5、失败 8
- raw 共 53 个来源 md · 已蒸馏 26 · **待蒸馏 27**（12-03 新增 15 个）
- 蒸馏仍是人工步骤；`distill_queue.py` 列出缺口

## 下一步（下轮）
从今天新入库的 15 个 **文章类** md 里挑 3-4 篇蒸成卡（有具体主张的才做）。
不再追求「把所有来源都蒸掉」——**首页类来源根本蒸不出东西，该修的是来源而不是流程**。

---

## 更正（2026-12-03 晚）：改错了文件
上一节说「人工校准 `sources_110.json`」——**那个文件不是摄取源**。
`ingest.py` 实际读的是 **`knowledge/sources.json`**（35 个 domains 来源 + 3 篇 papers）。
所以上轮改的 4 条对摄取**没有任何影响**。

本轮在**真正的** `sources.json` 里替换 4 条（ahrefs / sparktoro / salesforce→buffer / snov→hootsuite），
再跑摄取：
| 域 | 结果 |
|---|---|
| seo_geo | 新入库 4（含 Ahrefs 长尾专文 23k、SparkToro 专文 9.8k）；Moz/SEL 403 |
| online_marketing | 新入库 6（Buffer 26 周研究 29k、Hootsuite 分发文 18k）|

之后 `distill_queue`：58 个来源 · 已蒸馏 30 · **可蒸馏待办 0** ——
因为这几篇文章**早已建卡**（round 146/147 换源时用过），不是没蒸。

## 教训
**改数据前先确认「哪个文件被代码读取」。** `sources_110.json` 是登记册，`sources.json` 才是摄取清单。
两者名字太像，我连续两轮改错。
