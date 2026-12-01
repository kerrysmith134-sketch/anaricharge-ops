# Web Performance in Action · Jeremy Wagner

- 领域：site_building
- 提炼依据（公开二手材料，**非书原文**）：https://www.manning.com/books/web-performance-in-action
- 层级：**L1 核心框架（书）**

## 主张清单

### C1 · 性能优化应按关键渲染路径排序：先解决阻塞首屏渲染的资源，再优化其余
- 反例条件：若首屏是纯文本页面，图片/字体优化收益有限
- 交叉验证：操作细节见 L2 材料（cards 中 role=tactical_supplement）
- 结论：`partially`

### C2 · 图片与字体的加载策略对 LCP 影响最大，通常优先于 JS 体积优化
- 反例条件：若首屏是纯文本页面，图片/字体优化收益有限
- 交叉验证：操作细节见 L2 材料（cards 中 role=tactical_supplement）
- 结论：`partially`

## 落地的唯一动作（1 条）
- 成立则落为 role=core_frame 卡片

## 验收
- 窗口：14 天
