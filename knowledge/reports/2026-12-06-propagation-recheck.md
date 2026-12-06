# 卡片传播复核（2026-12-06 21:2x）

> 今天新增/修改了 9 张卡（link_building 3 · ads 1 · seo_geo 2 · online_marketing 1 · 其它修订），
> 复核一次全量传播：**applied.json 的每条绑定是否都能在对应 SKILL.md 里找到 card id**。

## 结果
```
绑定 216 · 未渲染 0
```

## 方法
```python
读 knowledge/applied.json → 逐技能读 .agents/skills/<skill>/SKILL.md
→ 检查每个卡 id 是否为文件子串
```

## 边界
- 只验证 **id 出现**，不验证渲染文本质量（与 2026-12-06 早间那次核验同口径）
- `.agents/` 被 gitignore，技能文本本身靠 `snapshot_skills.py` 快照留存

## 今日两次核验
| 时间 | 绑定 | 未渲染 |
|---|---|---|
| 12-06 早 | 196 | 0 |
| **12-06 晚** | **216** | **0** |
