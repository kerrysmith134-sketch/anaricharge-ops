# A 级来源抽查：3 张卡与官方原文逐句核对（2026-12-02）

## 为什么做
93→94 张卡里 A 级有 40 张。A 级意味着"一手来源"，但**摘要仍可能走样**。
抽 3 张 link_building 域的 A 级卡，回原文核对。

## 核对结果（全部一致）

### 1. `crawlable_anchors`
- **卡片**：Google 只能抓取带 `href` 的 `<a>` 元素；锚文本应让读者与搜索引擎都能理解目标页。
- **原文**（links-crawlable）：
  > "Generally, Google can only crawl your link if it's an `<a>` HTML element with an `href` attribute."
  > "…improve your anchor text so that it's easier for people and Google to make sense of your content."
- **判定**：✅ 一致

### 2. `nofollow_usage`
- **卡片**：nofollow 应只用于不信任的来源，不应给站点所有外链都加。
- **原文**：
  > "Use nofollow only when you don't trust the source, and not for every external link on your site."
- **判定**：✅ 几乎逐字一致

### 3. `link_spam_definition`
- **卡片**：以操纵排名为主要目的创建指向或来自某站点的链接属 link spam，包括买链接与大规模交换。
- **原文**（spam-policies）：
  > "Link spam is the practice of creating links to or from a site primarily for the purpose of manipulating search rankings."
  > 示例含 "Buying or selling links for ranking purposes" 与 "Excessive link exchanges ('Link to me and I'll link to you')"。
- **判定**：✅ 一致

## 已做
三张卡的 `review_note` 写入原文引用与核对日期，`reviewed_at=2026-12-02`。

## 边界
- 只抽查 3 张（link_building 域），其余 37 张 A 级卡未逐句核对
- 核对靠抓取页面文本，未处理页面改版后的措辞微调
- 建议：每次月度循环抽查 3 张不同域的 A 级卡（滚动覆盖）
