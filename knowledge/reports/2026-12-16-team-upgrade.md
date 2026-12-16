# AnariCharge 虚拟营销团队升级 — 2026-12-16

## 本轮目标
将 Google Search generative AI 表现接入正式数据管道，并建立 Agent 对 Skill / 方法论的结构化采用度记录。这是一个工程能力切片，不是新内容生产计划。

## 审计基线
- Base main: 68686f9ab68c9ac2981917ee2152a479fc709d6d
- 12-15 采用度文件：131 张卡中 2 张在业务执行产物中被引用（1.5%），方法论引用 0，21 个被追踪技能中 3 个在产物中被提及，run-log cards_cited 为 0。
- 这些历史数据是产物文本提及代理，不证明真实加载或效果；不能把 1.5% 直接称为“真正使用率”。

## 工程改动
1. GSC API collector 增加 scope=generativeAi / type=web，分开请求 property aggregate、page、date；保留窗口、属性时区、拉取时间、dataState、first_incomplete_date、API 状态与错误。
2. GenAI Search 不输出 average position 或单条 query；无 rows 保留为 unknown/null；AI scope 错误不影响标准 Web GSC / GA4。按 date 查询返回的 first_incomplete_date 会把该窗口标记为 incomplete 且 KPI ineligible，保留原始数值但不得用于正式目标判定。
3. North Star 增加独立 google_search_generative_ai 区域，不与标准 Web 搜索指标相加。
4. run_log 增加 --skills / --methods 结构化字段；技能写入 skills_declared（自我声明），并独立记录磁盘 SKILL.md 是否存在；文件存在不被视为已读取证明。
5. skill_adoption 报告同时显示旧文本代理与新的 run-log 字段，区分技能声明、运行时文件存在和产物文本提及；历史 skills_loaded 字段仅作兼容读取。
6. Python 3.12 / 3.13 CI 加入 mock API、缺指标和 run-log 文件存在测试。

## 外部证据
- Google Search Analytics API（2026-12-09 更新）有 scope=generativeAi，type=web；自 2026-05-18 提供数据，不返回平均排名，dataState=all + date group 可有 first_incomplete_date。
- Search Console Insights AI query groups 是独立 UI，逐步开放；单条 AI queries 因隐私不披露。
- Google AI Search 仍使用核心 Search ranking / index retrieval / RAG，并可能 query fan-out；没有专用 AI-only Schema 捷径。
- Bing AI Performance 是跨 Copilot 等支持面板的聚合 citation activity；grounding queries 是归组短语，不是用户原始完整问题；引用数据不是排名也不是全量日志。
- OpenAI 的 OAI-SearchBot、GPTBot、ChatGPT-User 用途不同；PerplexityBot 与 Perplexity-User 也不同。Claude Web Search 提供带引用的实时检索，但公开文档没有披露可供网站主复现的排名公式。

## 重要限制
- runtime .agents/skills 在 .gitignore 中，不在 GitHub tracked tree；本轮提交了针对 marketing-measurement / geo-ai-visibility 的 append-only delta 提案，没有声称实时 Skill 已同步。
- Search Console Insights 的 AI query groups 是否对 anaricharge.com 开放，尚待账号 UI 核验。
- 本轮未使用 OAuth secrets 拉取真实 GenAI API 数据；真实 smoke test 仍待在实际运行目录执行。
- R16 网站冻结仍有效；本轮没有修改网站仓库、发布内容或页面。
- 本轮 2026-12-16 改动属于 12-01 Skill upgrade 实验的后续干预/混淆因素；正式判定仍按 12-28，不移动窗口、不声称因果。

## 验收
- 新增离线测试覆盖 API 参数、metadata、无平均排名、空行 unknown、North Star 的成功/失败/缺失状态、run-log 技能文件存在性。
- GitHub Actions Python 3.12 / 3.13：待 PR 实际运行。
- 真实 GSC GenAI API smoke test：待执行。
- runtime Skill append、snapshot、strict binding check：待执行。
