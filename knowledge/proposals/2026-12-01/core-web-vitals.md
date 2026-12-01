<!-- 提案：core-web-vitals · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：cwv_thresholds -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### cwv_thresholds · site_building
- **主张**：Core Web Vitals 良好阈值：LCP ≤ 2.5 秒、INP ≤ 200 毫秒、CLS ≤ 0.1。
- **适用条件**：任何页面性能优化与验收
- **反例条件**：若站点主要流量来自不计算 CWV 的来源（如纯邮件/直接访问），优先级可降低但不取消
- **对 ANARI 的动作**：把三条阈值写进发布门禁：新增/改版页在 CI 或本地测量中不得低于“良好”档
- **出处**：web.dev · https://web.dev/articles/vitals（tier A）
