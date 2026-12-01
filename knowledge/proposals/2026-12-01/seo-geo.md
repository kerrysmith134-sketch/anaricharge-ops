<!-- 提案：seo-geo · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：ai_overviews_unique_value, cloaking_prohibition -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### ai_overviews_unique_value · seo_geo
- **主张**：Google 官方指出：为受众创造独特、非商品化的内容，长期看比任何其他建议都更能影响站点在生成式 AI 搜索中的表现。
- **适用条件**：GEO / AI 引用优化相关的一切动作
- **反例条件**：若站点内容本身就是聚合/转载（无独有内容），此条不适用于该页
- **对 ANARI 的动作**：GEO 投入优先做“只有我们能产出”的资产（实测数据集/DOI/原始测量），而不是改写别人的综述
- **出处**：Google Search Central · https://developers.google.com/search/docs/fundamentals/ai-optimization-guide（tier A）

### cloaking_prohibition · seo_geo
- **主张**：对用户与搜索引擎呈现不同内容（cloaking）属于明令禁止的操纵行为，会被处置。
- **适用条件**：任何按 UA/地理位置/登录态差异化呈现内容的实现
- **反例条件**：若差异化是为合规或本地化且双方内容等价（如语言版本），不构成 cloaking
- **对 ANARI 的动作**：上线任何 UA/IP 分流、A/B 隐藏内容前，检查两种视角的内容是否等价；FAQ 隐藏式折叠不算 cloaking
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）
