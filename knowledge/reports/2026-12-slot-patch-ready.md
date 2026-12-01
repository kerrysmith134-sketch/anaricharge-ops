# 档位补丁（已生成，等一句批准即可应用）

> 承接 `2026-12-slot-alignment.md`。补丁已按真实 schedule_id 生成并存
> `knowledge/slot-patches/patched-prompts.json`（含完整新提示词）。**未应用**。

## 一、7 个档位：`title 30–60 → 47–60`

| schedule_id | 档位 | 字符数 |
|---|---|---|
| `schedule-25763395-e753-4fea-b45b-3dbb3f6c3f7c` | 内容主编（R3） | 1138 → 1138 |
| `schedule-d2f9d3f9-e151-4d91-91bf-21ca221a501b` | 内容档 #2 | 988 → 988 |
| `schedule-52b0d084-96f0-4c40-b900-0a33d7e2d03d` | 内容验收 + 索引提交（E1） | 1863 → 1863 |
| `schedule-6d16da44-8380-4…` | 内容档 #3 | 1047 → 1047 |
| `schedule-c445c15d-3d89-4…` | 存量刷新与内链加固（Pod A） | 1220 → 1220 |
| `schedule-ef731484-8682-4…` | 位次监控（A18） | 1442 → 1442 |
| `schedule-ddab4c70-052a-4…` | 案例研究工厂 | 1223 → 1223 |

（完整 id 见 `knowledge/slot-patches/patched-prompts.json` 的键）

**为什么改**：`tests/site.test.js:1521` 硬性要求 47–60；档位按 30–60 写，
低于 47 的标题会让那一轮推不上去（门禁红），工作作废。

## 二、1 个档位：知识循环档的验证段升级

`schedule-bdfef363-aef0-46ad-9e5f-c90f9d521915`（1585 → 1831 字符）

旧：
```
若 cycle.py --verify 有待验证项且已到期，用 growth_trend.py 与 north_star.py 对比；
无改善就回滚
```
新：
```
三件套：execution_audit.py（有没有执行）+ cohort_verify.py（本次改动的队列）+ verify.py（全站）
三态判定：PASS / FAIL（有执行但无效→回滚）/ NO_EXECUTION_EVIDENCE（没执行→不能怪技能）
只有 FAIL 才回滚
```

## 三、应用方式（需要你一句「批准档位补丁」）
批准后我会用 `schedule_edit` 逐个更新 `prompt` 字段（8 次调用），
每次都用 `expectedUpdatedAt` 做 CAS，避免覆盖其他人的改动。

## 四、还有一件仍未裁决（不在这批补丁里）
**内容生产 vs 冻结期**：4 个内容档位写「11-30 起恢复生产」，`ops/FREEZE.json` 写「11-29~12-12 冻结」。
这个不是纠错，是策略选择，需要你在 A/B 里选：
- **A. 真冻结**：内容/工厂/pSEO 三档改回维护模式到 12-13
- **B. 真生产**：冻结只限「批量 title/meta 与合并迁移」，允许新增页（趋势归因会更脏）

## 五、诚实说明
我在上一轮的 `slot-alignment.json` 里**有 3 个 schedule_id 是推断的**（当时没拉全量列表）。
本轮已全部替换为实际拉取到的 id，并在该文件加了 `id_correction` 字段标明。
