<!-- 提案：web-perf · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：cwv_thresholds, cwr_field_data_75 -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### cwv_thresholds · site_building
- **主张**：Core Web Vitals 良好阈值：LCP ≤ 2.5 秒、INP ≤ 200 毫秒、CLS ≤ 0.1。
- **适用条件**：任何页面性能优化与验收
- **反例条件**：若站点主要流量来自不计算 CWV 的来源（如纯邮件/直接访问），优先级可降低但不取消
- **对 ANARI 的动作**：把三条阈值写进发布门禁：新增/改版页在 CI 或本地测量中不得低于“良好”档
- **出处**：web.dev · https://web.dev/articles/vitals（tier A）

### cwr_field_data_75 · site_building
- **主张**：Core Web Vitals 达标判定用真实用户数据的 75 分位（分移动/桌面），不是实验室单次跑分。
- **适用条件**：性能验收与看板
- **反例条件**：若站点流量太小（<100 次/月），字段数据不足，只能用实验室数据做代理并标注
- **对 ANARI 的动作**：性能看板标注数据来源（field/lab）；我们流量小，只能报 lab 并注明不能等同 CWV 达标
- **出处**：web.dev · https://web.dev/articles/vitals（tier A）
