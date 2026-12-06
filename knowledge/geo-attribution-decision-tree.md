# GEO 归因决策树（2026-12-06 · 一天踩坑后写成）

> 用途：判断「某页为什么/能不能被 AI 引用」时，**按顺序问下来**，避免直接跳到"改页面"或"加内链"。
> 所有数字都能用现有脚本一次拿到。

## 第 0 步：先问需求（最容易被跳过）
```bash
python3 scripts/knowledge/geo_page_precheck.py --page /cost/30-kw-dc-fast-charging-station
```
- **GSC 展示 = 0（28 天与所有周窗口）** → ⛔ **停**。没有搜索需求时，AI 检索阶段就不会把它当候选；
  改标题/加内链/加厚内容都是白费。先换主流档位或先做排名。
  - 实证：`/cost/30-kw` 11 周累计展示 **0**，Perplexity 被引 1/8；`/cost/40-kw` 展示 3，被引 5/5。
- 展示 > 0 → 进入第 1 步。

## 第 0.5 步：AI 爬虫来过吗（数据 2026-12-06 起积累）
```bash
python3 scripts/metrics/ai_crawler_line.py
```
- 回答的是"引擎有没有真的来抓过我们的页"（GPTBot / PerplexityBot / ClaudeBot 等）
- **当前状态：分类器 2026-12-06 才上线，历史行无法回溯 → 至少 30 天后才有判读力**
- 判读规则（积累够数据后）：
  | 现象 | 含义 | 动作 |
  |---|---|---|
  | 爬虫从未来抓该页 | 检索层就没进去 | 先解决可发现性（sitemap/内链/收录），别谈内容优化 |
  | 抓过但没被引 | 内容/来源竞争问题 | 进第 1–2 步 |
  | 抓过且被引 | 正常 | 保持 |
- **注意**：Perplexity 的真实来源池也可能来自搜索引擎索引而非自家爬虫，所以"没爬过"不等于"不会引"（只是必要条件之一）

## 第 1 步：看查询级位次（不要看页面均位）
```bash
python3 scripts/knowledge/gsc_page_queries.py --page <页面>
```
- 页面均位会被长尾拉高（例：376 展示的页，均位 13.5，但主要查询位次 40–85）。
- **只有「位次 ≤20 且展示 ≥3」的查询才算有点击机会**。
- ⚠️ page×query 只覆盖全站展示约 **43%**，低流量页会低估 → 必须与页级数据交叉看。

## 第 2 步：区分三种"零点击"
| 现象 | 判读 | 动作 |
|---|---|---|
| 位次 **≤3**、展示 ≥5、**0 点击** | 疑似**零点击吸收**（AI 概览/精选摘要） | 改标题**无用**；要么做能进概览的结构化答案，要么转别的查询 |
| 位次 4–20、0 点击 | 标题/摘要可优化（本批 12-13 实验就是这一档） | 改标题/meta，14 天后看点击 |
| 位次 >20 | 排名不够 | 先做排名（内容深度/内链/权威） |

## 第 3 步：技术侧排除（快）
`canonical` 自指 · `<meta robots>` 含 index,follow · sitemap 收录 · 线上 200 · 单 h1 · FAQ schema 一致。
任一不过先修技术，再谈内容。

### 已排除：robots.txt 不挡检索型 AI 爬虫（2026-12-06 实测）
```bash
curl -s https://www.anaricharge.com/robots.txt | grep -A2 -i perplexitybot
```
线上 robots **允许** PerplexityBot / Perplexity-User / OAI-SearchBot / ChatGPT-User / ClaudeBot / Claude-SearchBot /
Google-Extended / Applebot 等检索型爬虫（只 `Disallow: /apps/`）；**仅训练型 GPTBot / CCBot / Bytespider 被挡**。
→ **"AI 不来抓"不是我们页面的问题**；被引差异不能归因到 robots。
（Content-Signal: `search=yes, ai-input=yes, ai-train=no, use=reference`）

## 第 4 步：判断"被引"要用概率
```bash
python3 scripts/knowledge/geo_repeat_sample.py --page <页> --query "<查询>" --times 8 --cooldown 420
python3 scripts/knowledge/geo_citation_rates.py
```
- **同查询 ≥8 次有效采样**，报「被引 k/n + 95% 区间」；**n<8 不下结论**（n=4 区间约 5%–70%）。
- 限流要识别：main 仅 ~70 字、卡「进行中 55 秒」→ 记 `rate_limited`，**不当 0**。
- 采样**串行**：并发两个浏览器任务会互相抢标签（报 session has no tab）。

## 第 5 步：只有前三步都过了，才谈"优化动作"
优先级：**结构清晰、能直接回答问题的段落** > 内链 > 视觉/文案。
Google 官方口径：生成式 AI 无专门优化字段，靠 query fan-out 覆盖 + 非商品化内容；本质仍是 SEO。

---

## 一句话
**先问"有没有人搜"，再问"排在几位"，最后才问"怎么改"。**
顺序颠倒，就会像 2026-12-06 那样在 30 kW 页上白忙几小时。
