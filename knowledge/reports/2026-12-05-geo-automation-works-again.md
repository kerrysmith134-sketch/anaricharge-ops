# GEO 自动采样：12-05 实测可用（推翻 12-03「不可用」结论）

## 发生了什么
12-03 我判定「Perplexity 前端改版 → 脚本无法自动发起查询」，此后所有计划都按**人工采样**设计。
12-05 为了给排期档加兜底提示，顺手跑了一次 `geo_ai_layer.py --ids Q01` —— **它成功了**。

## 三次实测（2026-12-05）
| 查询 | 回答长度 | 来源数 | 结果 |
|---|---|---|---|
| Q01 `how much does a 120 kW DC fast charging station cost` | 1,865 字 | 2 | ❌ 未列入 |
| Q03 `EV charging station cost for business site` | **3,945 字** | **6** | ❌ 未列入（前 3：afdc.energy.gov, qmer…）|
| Q13 `EV charging highway Romania` | 2,825 字 | 2 | ❌ 未列入（前 3：rompetrol.ro, pretcarburant.ro）|

**3/3 都拿到了「真实回答 + 引用来源列表」**，字段完整（`cited_in_sources` / `mentioned` / `doi_cited` 分别记录）。

## 结论修正
- **12-03 的「不可用」是当时的状态，不是永久结论**（12-03 时只渲染侧栏约 1900 字符；
  今天首次 Q01 也是 1,865 字符，但来源列表是完整的 → 说明侧栏≠无数据，需看 `sources` 字段判断）
- **12-08 可以自动化**：`python3 scripts/metrics/geo_ai_layer.py --ids Q01,Q03,Q05,Q06,Q10,Q11,Q13,Q16,Q19`

## 12-08 的执行顺序（已写进 HANDOFF-DATES）
1. **先跑自动化**（9 条最小集）→ 看是否每条都有 `answer_chars > 0` 且 `sources` 非空
2. 若 ≥2 条失败 → 转人工（`geo-answers-2026-12-08.md` 最小 9 条）
3. 无论哪条路径，最后跑 `geo_ledger_check.py`

## 注意事项
- 采样门槛：`geo_cadence.py` 要求距上次 ≥6.5 天 → **12-08 16:07 之后**才能采
- 这 3 次属于**能力探针**，不当作第 8 次采样（第 8 次仍按计划在 12-08）
