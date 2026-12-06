# 查询级诊断：为什么"有展示、零点击"（2026-12-06）

> 起因：页面均位 13.5、376 展示、0 点击的页，看起来"改标题就能拿点击"。
> 结论：**只有拿到「页面 × 查询」维度才能判断**；而且这个维度被 GSC 隐私过滤，只能当方向性参考。

## 新能力：`gsc_page_queries.py`
GSC 常规拉取把 page 与 query 分开，本地无法把查询归到页面。本脚本用 `dimensions=['page','query']` 拉一次并缓存
（`08-execution/daily/gsc-page-queries.json`），可按页或按 top N 页分析。

**关键限制（实测）**：page×query 只覆盖全站展示的 **43%**（4,586 / 10,547），点击只看到 6 / 70。
→ 对低流量页会严重低估（例：`feasibility-checklist` 页级 69 展示，page×query 只看到 5）。

## 案例 1：`/blog/ev-charger-maintenance-contracts`（376 展示 / 0 点击 / 均位 13.5）
真有「位次 ≤20 且展示 ≥3」的查询 **7 个**（如 `ev charger maintenance contract` 39 展示 @12.3）→ **有点击机会**。
但同时有 **2 个查询位次 ≤3、0 点击**：
- `how to manage ev charging service contracts?` — 位 **1.7**，35 展示，**0 点击**
- `operador de ponto de carga: melhores práticas e fo…` — 位 **1.6**，8 展示，0 点击

→ **位次第 1–2 却零点击 = 典型的零点击吸收（AI 概览 / 精选摘要 / 直接答案）**，不是标题问题。

## 案例 2：`/blog/ev-charging-station-feasibility-checklist`（队列页）
page×query 只看到 5 展示、位次 28.2 → 按此判"无点击机会"会**误判**（页级有 69 展示 @5.5）。
→ 这正是覆盖率 43% 的坑。

## 沉淀成规则
1. **判断"该不该改标题"，先看查询级位次分布**（位次 ≤20 且展示 ≥3 才算机会）
2. **位次 ≤3 却零点击 → 先怀疑零点击吸收**（AI 概览/摘要），标题改动无效
3. **page×query 数据只覆盖 ~43%，低流量页不可据此否定机会**——必须与页级数据交叉看
4. GSC 的 AI 报告只到聚合层（无单条 AI 查询），所以"零点击吸收"只能推断，不能逐条证实
