# 来源链接审计：40 张 A 级全可达，10 张 B 级来源是低质 URL（2026-12-02）

## 一、工具
新增 `scripts/knowledge/source_links_check.py`：
- 默认查 A 级（40 张）· `--all` 查全部（94 张）
- 判定：200/301/302/307/308 可达 · 403/429/203 反爬（需人工看）· **404/410 死链** · 5xx/超时待复查

## 二、结果：**0 死链**
| 范围 | 结果 |
|---|---|
| A 级 40 张 | 39 可达 · 1 反爬（PubMed 203，正常） |
| 全部 94 张 | 无死链；2 张 403、6 张 5xx/超时（Amazon/GitHub/丹麦域名，属反爬或瞬断） |

## 三、真正的问题不在死链，在"链接质量"
10 张 B 级卡引的是**低质 URL**（已标 `source_quality: weak`）：

| 卡 | 域名 | 性质 |
|---|---|---|
| `four_jobs_of_seo` | sobrief.com | 书摘聚合站 |
| `seo_four_jobs_order` | sobrief.com | 同上 |
| `incomparable_offer` | skillhub.360.com | 技能转载站 |
| `links_from_assets` | podcast.fm | 播客搜索页 |
| `link_relevance_over_volume` | amazon.com.au | 书店商品页 |
| `keyword_worksheet_mapping` | amazon.co.uk | 书店商品页 |
| `trend_not_single_week` | managementboek.nl | 书店商品页 |
| `omtm_single_metric` | github.com | 转载的 skill 仓库 |
| `north_star_quantifies_value` | github.com | 同上 |
| `beachhead_and_references` | siliconvalley.um.dk | **PDF 路径已失效** |

**这些卡的主张本身来自书（可接受），但 URL 不是可回查的一手记录。**
读者点进去看到的是书摘/商品页，不是"作者在书里说过这句话"的证据。

## 四、为什么 B 级可以接受、但仍要标
按分层规则：书 = L1 核心框架，允许用公开摘要（B 级）。
但**B 级 ≠ URL 可以随便**。标 `weak:` 的作用是：以后有人要用这张卡做决策时，知道"这条不能单独当证据"。

## 五、建议（下个循环做，不急）
1. 书类卡片的 URL 换成**出版社/作者官方页**（如出版社书籍页、作者官网）
2. `beachhead_and_references` 的 PDF 已失效 → 换 Moore 书官方页或出版社页
3. 每月循环跑一次 `source_links_check.py --all`，死链必须当天修

## 六、边界
- 只做了 HTTP 可达性，没做内容比对（本轮之前另抽查过 3 张 A 级卡的原文一致性）
- Amazon/GitHub 的 403/5xx 不一定是永久失效，需人工确认

## 七、换源进展（2026-12-02 晚）
| 目标 | 结果 |
|---|---|
| `beachhead_and_references` 丹麦 PDF（已失效）| ✅ **已换**为 HarperCollins 官方书页（web_fetch 实测 200，标题含 "Crossing the Chasm, 3rd Edition"）|
| O'Reilly《Lean Analytics》 | ❌ 403（Akamai 拦截），无法验证 |
| Penguin Random House《Hacking Growth》 | ❌ 我猜的 book ID 404——**不猜 ID**，保留 weak |
| HarperCollins / O'Reilly（curl）| ❌ 403，但 `web_fetch` 能拿到 HarperCollins——**以后换源优先用 web_fetch** |

**剩余 9 张仍为 weak**：宁可标注"来源不可回查"，也不换成未验证的链接。

## 九、换源第三批（2026-12-02 晚）
| 卡 | 原来源 | 新来源 | 验证 |
|---|---|---|---|
| `omtm_single_metric` | GitHub 转载 | **leananalyticsbook.com（作者官方站）** | 200，首屏原话「Do you know your One Metric That Matters?」|

weak：10 → **7 张**（已换源 3 张：beachhead / north_star / omtm）
剩余 7 张：trend_not_single_week · four_jobs_of_seo · seo_four_jobs_order · incomparable_offer ·
link_relevance_over_volume · links_from_assets · keyword_worksheet_mapping
（O'Reilly 系 403；作者站未找到；Amazon 系反爬——不猜、不编）

## 十、链接检查的盲区：200 ≠ 内容匹配（2026-12-02 发现）
`source_links_check.py` 只判 HTTP 状态。实测 `krug_cognitive_load` 的 ixdF 链接返回 **200**，
但打开已是文章列表/推荐位，**原文章内容不在了**。

→ 已标 `source_quality: weak:page-mismatch`，并在 `MECHANISM-LIMITS.md` 记录为检查盲区。
→ 若要做完整核对，必须**比对内容**（A 级已逐条做；B 级尚未）。
