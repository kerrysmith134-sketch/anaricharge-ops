<!-- 提案：experimentation · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：measure_every_ad, caples_three_headline_classes -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### measure_every_ad · ads
- **主张**：广告必须可测量：用可追踪方法判断哪条文案/标题有效，而不是凭感觉判断好坏。
- **适用条件**：任何付费投放与文案测试
- **反例条件**：低流量场景单条广告样本不足，只能做方向性比较
- **对 ANARI 的动作**：标题改动必须挂 UTM 或以 GSC 页面级对比记录 before/after；不做无追溯的批量改
- **出处**：Claude Hopkins《Scientific Advertising》Google Books 简介 · https://books.google.com.sg/books?id=BTcqkImEB-MC（tier B）

### caples_three_headline_classes · ads
- **主张**：成功标题分三类：自利（读者利益）、新闻（新信息）、好奇；自利最稳，好奇最弱。
- **适用条件**：标题与广告文案 A/B
- **反例条件**：品牌广告无即时响应时无法用 keyed 测试衡量
- **对 ANARI 的动作**：标题台账按三类打标，统计哪类在我们品类 CTR 最高（当前全部无分类，等于无法学习）
- **出处**：John Caples《Tested Advertising Methods》公开摘录 · http://archive.org/download/500-page-swipe-clayton-makepeace/QuickStart%20Copywriting%20System%20HD_text.pdf（tier B）
