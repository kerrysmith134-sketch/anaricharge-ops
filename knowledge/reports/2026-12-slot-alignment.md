# 团队档位与知识库的对齐审计（2026-12-01）

> 目的：目标 ③ 说的是「迭代团队与 skill」。skill 改了，**档位提示词没改**，等于团队还在按旧指令干活。
> 本报告只做审计与建议，**不修改任何排期**（改排期需用户明确同意）。

## 一、严重：7 个档位写「title 30–60」，但站点测试要求 47–60

| # | 档位 | schedule_id |
|---|---|---|
| 1 | 内容主编（R3） | `schedule-25763395-e7…` |
| 2 | 内容档 #2 | `schedule-d2f9d3f9-e1…` |
| 3 | 内容验收 + 索引提交（E1） | `schedule-52b0d084-96…` |
| 4 | 内容档 #3 | `schedule-6d16da44-83…` |
| 5 | 存量刷新与内链加固（Pod A） | `schedule-c445c15d-3d…` |
| 6 | 位次监控（A18） | `schedule-ef731484-86…` |
| 7 | 案例研究工厂 | `schedule-ddab4c70-05…` |

**站点测试真实约束**（`tests/site.test.js:1521 / 1697 / 1825 / 1881`）：
```js
assert.ok(title.length >= 47 && title.length <= 60, ...)
```

**后果**：档位写 40 字符标题 → 它自己觉得合规 → 推到门禁 **红** → 那一轮工作作废，还得人修。
这是"团队还在按旧标准做事"的典型，跟知识库无关，纯粹是提示词与测试不一致。

**建议改法（7 处同一句）**
```
title 30–60 → title 47–60（站点测试强约束：tests/site.test.js 校验 47–60；低于 47 会被门禁拒绝）
```

## 二、中等：验证口径没跟上（知识循环档）

`schedule-bdfef363-…`（知识循环）第 6 步写的是：
> 用 `growth_trend.py` 与 `north_star.py` 对比；无改善就回滚

这是 **12-01 之前的旧口径**。现在验证是三件套：
1. `execution_audit.py`（有没有执行）
2. `cohort_verify.py`（这次改动的队列有没有效）
3. `verify.py`（全站 PASS/FAIL/NO_EXECUTION_EVIDENCE）

**风险**：档位若按旧口径跑，会把「没执行」直接判成「无效」并回滚 —— 而回滚掉的可能是对的技能。

**建议改法**
```
把「验证」段替换为：
  python3 scripts/knowledge/execution_audit.py
  python3 scripts/knowledge/cohort_verify.py --cohort knowledge/cohorts/<当月>.json
  python3 scripts/knowledge/verify.py --baseline knowledge/baselines/<基线日期>.json
判定三态：PASS / FAIL（有执行但无效→回滚）/ NO_EXECUTION_EVIDENCE（没执行→不能怪技能）
```

## 三、未决：内容档与冻结期的冲突（仍未裁决）

4 个内容类档位写着「2026-11-30 起恢复生产」，而 `ops/FREEZE.json` 写的是 **11-29 ~ 12-12 冻结**。
11-30 当天已经因此新增了 1 页（`fleet-depot-charging-queue-scheduling`）。

**这需要用户二选一**（我在 11-30 周报里提过，尚未答复）：
- **A. 真冻结**：内容/工厂/pSEO 三档改回维护模式 → 12-13 再放开
- **B. 真生产**：冻结改为只冻结「批量 title/meta 与合并迁移」，允许新增页 —— 但趋势归因会更脏

## 四、其余检查结果（无冲突）
| 检查项 | 结果 |
|---|---|
| 「批量改标题」类指令 | 0 处（内容档已写明"不得改 title 凑动作"） |
| 「多堆 schema 提引用」 | 0 处 |
| 「表单字段越多越好」 | 0 处 |
| 外链数量导向 | 1 处（P6 社媒"1 条链接"，属平台配额，不是外链数量导向，判定为误报） |

## 五、需要用户批准的三件事
1. 修 7 个档位的 `title 30–60 → 47–60`（低风险，纯纠错）
2. 更新知识循环档的验证段（中风险，但旧口径会误回滚）
3. 冻结与内容生产的 A/B 裁决

**在获得批准前，我不会改任何排期。**
