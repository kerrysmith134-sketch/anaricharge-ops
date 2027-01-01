<!-- 提案：internal-linking · 2027-01-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：link_building_four_buckets, manual_link_placement_weak, anchor_text_over_control_penalty, linkable_assets_pass_authority, replicate_competitor_backlinks, skyscraper_technique, broken_link_building, guest_posting_boundaries -->

## 2027-01 知识更新（由 knowledge/propose.py 提案）

### link_building_four_buckets · link_building
- **主张**：主流外链获取策略可归为四类：Adding links（手动添加）、Asking for links（邮件请求）、Buying links（付费购买）、Earning links（打造值得被自然链接的内容）。
- **适用条件**：外链渠道立项或预算分配时；用于判断一个外链方案属于哪一类、是否符合 Google 政策
- **反例条件**：若某外链动作无法归入四类之一（例如纯站内内链、技术性链接转移），则该分类不适用；若四类之间无法区分，分类失效
- **对 ANARI 的动作**：外链立项先归类：优先「Earning links」（可被引用资产），次选「Asking links」（定向外联）；「Buying links」违反 Google link spam 政策，不做
- **出处**：Ahrefs · https://ahrefs.com/blog/link-building/（tier B）

### manual_link_placement_weak · link_building
- **主张**：可手动自助添加的链接（个人资料页/目录/论坛签名等）要么是 nofollow、要么非常弱，几乎不动排名，且竞争对手同样做得到。
- **适用条件**：评估 directory/profile/论坛签名类外链价值时；适用于任何开放自助提交链接的站点
- **反例条件**：若该站是真实编辑引用/推荐而非任何人可自助提交，则不属此类；若实测该来源带来可归因的排名或询盘提升，则本判断被推翻
- **对 ANARI 的动作**：不把 profile/目录/论坛签名外链计入有效 referring domains；外链 KPI 只统计编辑性、可被引用的链接
- **出处**：Ahrefs · https://ahrefs.com/blog/link-building/（tier B）

### anchor_text_over_control_penalty · link_building
- **主张**：过度控制外链锚文本（给不同页面塞进所有「正确词」）会提高 Google 判定为操纵并惩罚的概率；让链接页作者自然措辞更安全。
- **适用条件**：发外联请求或审核外链锚文本时；适用于所有外链获取
- **反例条件**：若链接来自站内（自己可控）或来自自然引用，则不受此限制；若 Google 官方调整锚文本相关政策，以官方为准
- **对 ANARI 的动作**：外联请求不指定精确匹配锚文本；接受自然锚文本（品牌词/URL/泛词）；禁止批量精确匹配锚文本
- **出处**：Ahrefs · https://ahrefs.com/blog/link-building/（tier B）

### linkable_assets_pass_authority · link_building
- **主张**：给「可被链接的资产」获取高质量链接，再通过内链把链接权重转移到需要排名的「money pages」，是给难获链的商业页建外链的常见路径。
- **适用条件**：当 money page 本身难以直接获得链接、且站内已有可被引用的资产页（数据/工具/指南）时
- **反例条件**：若 money page 本身可直接获得相关编辑链接，则无需绕道资产页；若内链传递后 money page 位次无变化，则该路径在本站未验证
- **对 ANARI 的动作**：优先为工具/数据/指南等 linkable asset 获取外链，再在资产页用描述性内链指向对应产品/成本页（每页 ≥1 条）
- **出处**：Ahrefs · https://ahrefs.com/blog/link-building/（tier B）

### replicate_competitor_backlinks · link_building
- **主张**：复刻竞争对手的外链：既然有人链向你竞争对手，也可能愿意链向你；先从谁链接了竞争对手首页开始研究。
- **适用条件**：当竞品外链可观察、且你的页面/内容质量不低于被链接的竞品时
- **反例条件**：若目标链接是竞品独有资源（独家数据/付费合作/个人关系），则难以复刻；若同一页面只容单一链接位且竞品已占位，则可能无法同时收录
- **对 ANARI 的动作**：每月导出竞品首页与被链最多页面的外链源，筛出可复刻的相关来源，做定向外联
- **出处**：Ahrefs · https://ahrefs.com/blog/link-building/（tier B）

### skyscraper_technique · link_building
- **主张**：摩天楼技术：找到被大量网站链接的过时/劣质页面，在自己站点做出明显更好的版本，再展示给所有链接了原页面的人。
- **适用条件**：当某主题已存在多个被链接的旧页面、且我们能做出实质更优内容时
- **反例条件**：若原始页面仍持续更新且质量已优，或无法制作显著更好的版本，则该技术不适用
- **对 ANARI 的动作**：选题前查目标关键词「被链接最多的旧文」；仅在能做出可证明更优的版本时启动，并以外链更新为 KPI
- **出处**：Ahrefs · https://ahrefs.com/blog/link-building/（tier B）

### broken_link_building · link_building
- **主张**：断链重建：找到外链很多但已失效的页面，在自己网站做替代内容，再通知所有原链接者。
- **适用条件**：当存在大量外链指向已 404/失效且我们有对应内容时
- **反例条件**：若失效页无实质外链，或替代页只是泛泛相关，则不应投入；若通知后原链接者无回应/转换率极低，则性价比不成立
- **对 ANARI 的动作**：用外链报告筛失效页 → 只挑 10+ referring domains 的失效页 → 做等价替代 → 逐个通知原链接者（不发群发）
- **出处**：Ahrefs · https://ahrefs.com/blog/link-building/（tier B）

### guest_posting_boundaries · link_building
- **主张**：客座投稿本身可有效，但被部分 SEO 视为 spammy，因为有人做到过火；只要与主题相关，客座作者链接到自己资源仍属合法。
- **适用条件**：做 guest post 投稿或接受客座作者投稿时
- **反例条件**：若客座文章只为换链、内容低质或与站点不相关，则属 spam；若站点要求付费或强制带链，则按 link spam/sponsored 处理
- **对 ANARI 的动作**：客座投稿只投同主题站、内容独立有价值；不为换链而写，不要求精确锚文本；付费/强制带链一律拒绝或按 sponsored 标注
- **出处**：Ahrefs · https://ahrefs.com/blog/link-building/（tier B）
