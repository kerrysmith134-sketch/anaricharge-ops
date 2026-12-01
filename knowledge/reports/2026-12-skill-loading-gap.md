# 知识「可及性」审计：技能被注入了知识，但档位不叫它

> 2026-12-02 · 审计 54 个排期档位的提示词

## 核心发现（一句话）
**我们在 31 个技能里注入了 132 张卡，但 54 个档位的提示词里只有 2 个技能名被显式叫过**
（`internal-linking` 2 次、`programmatic-seo` 1 次）。

其余 29 个技能（含承载 19 张卡的 `geo-ai-visibility`、18 张的 `marketing-measurement`、
9 张的 `cro-inquiry`）**从没在任何档位提示词里被点名**。

## 为什么这是问题
技能的加载机制是「被点名或被判断为相关时才载入」。
档位提示词不点名 → 执行 agent 只能靠自己的判断去翻技能目录 → **大概率不会翻**。
结果：知识写进了技能，但**干活的时候没用上**，这与"没学"没有区别。

这与 12-01 发现的问题同源（当时是技能指向了没人用的 `02-skills`），
只是这次更隐蔽：**知识位置对了，但调用入口缺失**。

## 应该点名但没点名的档位（按匹配度）
| 档位 | 应该先读 | 为什么 |
|---|---|---|
| #29 GEO / AI 可见度 | `geo-ai-visibility` | 该技能有 19 张卡，GEO 档位却从未引用它 |
| #27 CRO 转化优化与询盘链路 | `cro-inquiry` | 9 张卡（表单/失败率/认知负荷） |
| #25 每日简报 / #43 数据飞轮 / #50 月度归因 | `marketing-measurement` | 18 张卡（口径/OMTM/零点击/执行证据） |
| #40 技术 SEO 巡检 | `seo-audit` / `seo-geo` | 优先级公式与审计清单 |
| #34 存量刷新与内链加固 | `internal-linking` | 已点名 2 次，✅ |
| #37 关键词策略师 | `keywords` / `seo-keyword-cluster` | 意图分层、一词一页 |
| #42 广告小额验证 | `paid-ads-ops` | 五级认知、增量性（eBay 实验） |
| #22 社媒分发 / #35 监听 | `social-distribution` | STEPPS、平台属性、一稿多用 |
| #32 营销外联 | `press-release` / `email-enrichment` | 数字公关≠外链、许可三问 |
| #46 案例研究工厂 | `case-study-builder` | 参考客户与 Limits 写法 |
| #47 月度策略复盘 | `marketing-measurement` + `icp-persona` | 渠道取舍、JTBD |
| #28 生命周期培育 | `lifecycle-marketing-campaigns` | 三问许可（anticipated/personal/relevant） |

## 建议的最小修法（不改逻辑，只加一行）
在每个档位开头加一行：
```
> 开工前先读 skill `<名称>`（`knowledge/INDEX.md` 里有该技能的卡片索引）。
```
**12 个档位 × 1 行**，成本极低，但把"知识存在"变成"知识被用"。

## 需要用户批准
改档位提示词属于**修改排期**，需明确同意。
这批可和之前 8 个档位补丁（title 约束 + 知识循环验证口径）合并成一次应用。

## 顺带确认（无问题）
- 档位里提到的技能名**全部存在**（没有指向不存在技能的情况）
- 技能里的卡片 id **全部有效**（无孤儿）

## 复跑
```bash
grep -c "geo-ai-visibility" <档位列表>
```
