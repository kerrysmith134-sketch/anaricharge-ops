# 这套机制能做到什么、做不到什么（2026-12-02 自评）

> 写这份的目的：**防止把"机制建成"误当成"答案正确"。**
> 下面每条都尽量给证据，不给安慰。

## 一、最硬的一条：③ 完全没有证据
| 项 | 状态 |
|---|---|
| 执行 | 未开始（冻结至 12-12）|
| 数据 | 无（窗口 12-13~12-26，判定 12-28）|
| KPI 改善证据 | **0 条** |

**所以"这套技能升级有效"目前是假设，不是结论。** 任何引用请带这一句。

## 二、知识卡的质量边界
| 事实 | 含义 |
|---|---|
| **120 张卡里 B 级 77 张（64%）** | 过半是书籍摘要/二手经验，不是一手研究（2026-12-04 更新）|
| **全量核对后：95 张来源与主张一致（88.0%）** | 13 张带来源警告（**10 weak**：书本层/书店页/聚合站 · **2 partial**）· dead-link 0 · blocked 0（2026-12-04）|
| 11 张卡的 URL 是书店页/聚合站（已标 `weak`）| 点进去不能回查原文 |
| A 级 41 张做过来源与主张一致性核对（`source_quality` 全为 ok）| 但「一致性」是人工判读，非同侪复核 |
| **链接检查只看 HTTP 状态** | `krug_cognitive_load` 的 URL 曾 200 但内容已换，后 404（2026-12-04 换源）——状态码正常不代表还是那篇文章 |
| A/B 标的是**来源类型**，不是**URL 可回查性** | 别把"A 级"当"已验证" |

## 二之二、时效审计只覆盖 70%
`freshness` 现在区分：**fresh 64 · aging 8 · stale 6 · undated_book 28**（共 106）。
那 28 张是书籍摘要卡（`published: "book-summary"`），**没有版本年份可算年龄** ——
所以"无逾期项"只对 **78 张**成立。要覆盖全部，得逐本补出版年份（55 本书，books.json 里没有年份字段）。

## 三、自检的结构性盲区
周检 **45 项**********全是**用我们自己的假设检查我们自己的产物**：

- `selftest` **19** 个用例的"预期"由我写 → **共同的误解不会被任何用例发现**
- `conflict_scan` 只对比我们自己定的 `invalidated.json` 7 条
- `audit` 检查的是一致性（字段齐不齐），不是正确性（结论对不对）

**换句话：机制能保证"内部自洽"，不能保证"外部正确"。**

## 三之一、四类「静默写入」事故（2026-12 累计）
| 类型 | 例子 | 现在的护栏 |
|---|---|---|
| 打印成功但没写 | cohort JSON NameError | 回读文件核对 |
| 该写的没写全 | rebuild_sections 丢尾部 | 审计规则 + 幂等重建 |
| **不该写的地方写了** | **apply_cohort 在沙箱演练改了生产 14 页** | `--site-dir` 显式 + 默认拒绝生产 + `site_repo_guard` 周检 |
| 写对了但数字算错 | own_data 卡被算成未核对 | 覆盖率按可核对对象定义 |
| **演练开关绕过生产冻结** | 2026-12-04 `FREEZE_TODAY=12-13 --apply` 把 11 页写进生产（已还原）| 冻结校验强制拒绝 `FREEZE_TODAY + --apply`；`apply_cohort` 自身也查冻结期 |
| **跨平台脚本细节失效** | `sed '\+'` 在 BSD sed 不生效 → bump 计数恒为空，12-13 会在 apply 后失败 | 改 `grep -oE`；且用真实输出而非合成字符串验证 |

## 四、生成与审查是同一个模型
卡片由我写、由我审、由我抽查。**同一个模型的系统性偏差，在自检里是看不见的。**
今天被推翻的 7 条结论，全部是**后来用真实数据**推翻的，没有一条是被自检抓到的。

## 五、测量面的已知缺口
| 缺口 | 影响 |
|---|---|
| GA4 会话不可用（CMP 默认 denied）| 没有跳出率、渠道占比、会话级转化 |
| GSC 查询维度只覆盖约 40% 曝光 | 不知道多数页面的真实搜索词 |
| GEO 只测 Perplexity 单引擎 | ChatGPT/Claude/Gemini 的引用完全没测 |
| 询盘只有 2 条 | 任何"转化率"都是单例 |
| **品牌词占可见曝光 14.9%** | CTR 分母含永远不会点的流量 |

## 六、判断受时间点影响
- 28 天窗口 vs 90 天窗口结论相反（AI 来源：6 vs 尖峰）
- 回溯定稿会让同区间数字变化（+2 点击 / +400 展示）
- **"结论"应始终配窗口 + 拉取时点**

## 六之二、闭环中间一步是人工的（2026-12-03 量化）
`cycle.py` 的链条：**摄取（自动）→ 蒸馏成卡（人工）→ 校验/索引/提案（自动）**。
2026-12-03 实跑：raw 里 28 个来源 md，**16 个已蒸馏、12 个待蒸馏**（12-01 的 9 个 + 12-02 的 3 个）。
→ 所以"闭环可复跑"目前指：**自动部分可复跑，人工部分会积压**。
清单工具：`python3 scripts/knowledge/distill_queue.py`（只列缺口，不自动造卡）。

**2026-12-03 复核后更严格**：加上「页面需含 ≥5 个 100 字以上的成段论证句」这一条后，
53 个已摄取来源里 **可蒸馏待办 = 0**，其余 27 个是索引/列表页。
→ 说明问题不是"没人蒸馏"，而是**摄取来的几乎全是落地页**。
真正的修法是**来源必须是具体文章 URL**（人工挑选），而不是抓首页后再展开。

**进一步查了那 12 个为什么蒸不出来**：它们基本都是**博客/文档首页**——
`knowledge/sources_110.json` 里 114 个来源中 **18 个 URL 指向 blog 首页**
（ahrefs.com/blog、sparktoro.com/blog、web.dev/blog…）。首页只有导航与列表，
没有可提炼的主张，所以蒸馏环节天然卡住。

**这不是"人懒"，是摄取源选错了粒度。** 修法：把来源从"博客首页"换成"具体文章 URL"，
或让 `ingest.py` 支持从首页再抓 top-N 文章链接。

## 七、这套机制没有覆盖的东西
1. ~~没有用户反馈回路~~ → **2026-12-02 已补**：`scripts/knowledge/feedback.py`
   用法：`feedback.py add --card <id> --note "客户说 X 不成立" --by kerry`
   效果：卡片标 `needs_review=true`、写 `feedback_history`，周检 freshness 会列为需复核；
   处理完 `feedback.py close --card <id> --resolution "..."`。
   边界：仍需要人主动登记，不会自己发现"哪条不对"。
2. **没有外部专家审阅**：所有卡片没有第二个人读过
3. **语言风险**：卡片是中文摘要英文/中文来源；专业术语翻译可能有偏差
4. **业务相关性未验证**：卡片"正确"不等于"对我们当前的瓶颈有用"
5. **成本未计量**：不知道这套机制每周消耗多少时间/额度

## 八、如果重来一次，我会先做哪两件事
1. **先建立执行与测量**，再建知识库 —— 现在 94 张卡在等一个还没开始的实验
2. **先定"什么算有效"**（预注册），再动手 —— 我们第 87 轮才做预注册，之前改了 4 次判定日期

## 九、边界
- 这份自评也是我写的，同样受第四条限制
- 没有对照实验证明"这套机制比不做更好"
| **测试开关绕过生产约束** | 2026-12-04：`FREEZE_TODAY=12-13 --apply` 把 11 页补丁写进生产（已 checkout 还原，未提交未部署）| 冻结校验强制拒绝 `FREEZE_TODAY + --apply`；演练只能用 worktree 或 dry-run |
| **GEO 检索缺失无法归因到域权重** | 2026-12-05 排除索引（319/328 已索引，含目标页）与形态（50kw 页 50 个价格点仍未被检索）后，剩「域权重/外链」与「检索工具偏好平台站」两个候选，**但两者都无法用现有工具测量**（无 Ahrefs API、GSC Links 不在 API）| 结论只能写「未归因」，不能写「外链是原因」|
| **三道「假闸」同时存在** | 2026-12-05 实测发现判定链三道闸形同虚设：执行证据闸把卡片引用算成证据（0/11 也报有执行）、主判<5 闸数的是队列定义页数（数据缺页不变）、位次恶化闸只在注释里从未实现。**共同点：正常路径永不触发，只在异常时走到，而平时没人测异常** | 已修 + 加反向自测 `cohort_gate_selftest.py`（6 条反例，6/6）；教训：**任何「只在异常时生效」的闸，必须同时写它的反例测试** |


## 2026-12-17：Google 原生生成式 AI 搜索数据可编程读取

Google 于 2026-12-09 更新 Search Analytics API：新增可选 `scope=generativeAi`，可对 `type=web`、`webMultimodal`、`discover` 拉取生成式 AI 功能表现。返回 clicks、impressions、CTR；没有 average position，也没有 individual query 维度；历史数据从 2026-05-18 起。API 支持 page/date/country/device 等报告维度。参考：
- https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms
- https://developers.google.com/webmaster-tools/v1/searchanalytics/query
- https://support.google.com/webmasters/answer/16984139 (Search GenAI dimensions: page/country/date/device)
- https://support.google.com/webmasters/answer/16983858 (Discover GenAI dimensions: page/country/date)

### 必须保留的限制
1. 这只衡量 Google Search / Discover 生成式 AI surface，不代表 ChatGPT、Claude、Perplexity 或其他第三方模型的引用。
2. API 不返回单条 query，也不返回平均排名；Search Console Insights 的 AI query groups / impression share 是另一项 UI 能力，正在逐步开放，不得冒充 API 已支持。
3. Search Analytics API 的维度表可能只返回 top rows；页面维度求和必须标为 returned-row aggregate，不能伪称权威全站总量。实现另做 `dimensions=[]` 汇总请求：Search 的 web/webMultimodal 使用 `aggregationType=byProperty`；Discover 不支持 `byProperty`，使用 `byPage` 并保留 `responseAggregationType`，不能把 Discover 口径冒充为 Search 属性级口径。
4. 空 rows、API error、auth failure、跳过采集、旧快照必须是不同状态。空 rows 表示该具体 API 请求窗口没有返回记录，不能据此推断整个站点没有展示量、没有资格，或第三方 AI 引用率为零。
5. GSC API 的 `startDate`、`endDate` 与 `first_incomplete_date` 固定按 Pacific Time (`America/Los_Angeles`)；时间戳保存 `report_timezone`、`pulled_at_report_tz`。旧 `property_tz` 字段仅作兼容别名。使用 `dataState=all` 且按 date 分组时，如果包含未完成数据，必须保留 `first_incomplete_date` 并标记 provisional 区间。

### Anari 实现状态
- `scripts/gsc_pull.py` 新增独立 `generative_ai` 节点；各 surface 均有无维度汇总请求（Search 使用 byProperty，Discover 使用 byPage）和分维度请求；Search 的 page = byPage、date/country/device = byProperty，Discover 的 page/date/country 全部 = byPage；Discover device 记入 `unsupported_dimensions`；使用 `startRow` 分页，AI rows 不生成 position 字段。
- `scripts/metrics/ai_visibility.py` 将原先静态写死的 API unavailable 状态改为读取同一轮 GSC raw snapshot；GA4 AI-referral sessions、外部 GEO 引用抽样和 Google 原生 GenAI 数据保持分列。
- Daily dashboard 优先复用 36 小时内且含 GenAI 节点的 raw snapshot；缺失或过期时使用已有只读 token 补采，并保存独立 `gsc-generative-ai-YYYYMMDD.json`，dashboard 记录文件路径与 SHA-256。原始标准 GSC 文件不被覆盖。
- `ai_visibility.py` 支持文件/内存快照并显式检查 freshness；旧时间戳不会被伪装成 PT。
- Flywheel 将最新 AI visibility 写入独立 `ai_visibility` observation：GA4 AI referrals、外部 GEO citation sample、Google GenAI Search/Discover 分列；该字段不进入 O1-O4、KPI gap 或自动动作。
- 当前这轮是代码与离线测试接入；尚未访问生产 OAuth secret，也未实际调用 Anari Search Console property。**是否获得权限、API 是否为此 property 返回数据、实际返回 rows 和 freshness 仍是待真实运行验收。**
