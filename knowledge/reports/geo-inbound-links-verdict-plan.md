# 内链实验（30 kW）判定方案（2026-12-06 写）

> 状态：**blocked**（等解冻 + 12-13 队列执行完成 + 补丁应用）
> 预注册：`knowledge/preregistration-geo-inbound-links.md` · 登记表 id `geo-inbound-links-30kw`

## 判定要问的问题
**给 `/cost/30-kw` 加 20 条内链后，它在 `30 kW DC fast charger cost` 下的被引率是否显著上升？**

## 基线（已有，2026-12-06）
| 组 | 被引 | 区间 |
|---|---|---|
| 干预页 `/cost/30-kw` | **1/8（12%）** | 2%–47% |
| 对照页（40/90/120/240 合计） | **17/19（89%）** | 69%–97% |
| 且 30 kW 页在 GSC **11 周累计展示 0** | — | 需求侧缺失 |

## 判定步骤（应用补丁后 +14 天）
```bash
# 1) 复采干预页 ≥8 次（串行，注意限流）
python3 scripts/knowledge/geo_repeat_sample.py --page /cost/30-kw-dc-fast-charging-station \
  --query "30 kW DC fast charger cost" --times 8 --cooldown 420 --wait 110 --deadline-min 40
# 2) 汇总 k/n 与区间
python3 scripts/knowledge/geo_citation_rates.py
# 3) 与基线做两组比例检验
python3 scripts/knowledge/experiment_stats.py --a <新 k> <新 n> --b 1 8 --label-a "加链后" --label-b "基线"
```

## 判定口径（写死）
| 结果 | 结论措辞 |
|---|---|
| 新被引率 **≥50%** 且 p<0.05 | 「内链可能有效」 |
| 仍 **≤25%** | 「未观测到内链效应」——**不是「内链无效」** |
| 介于 25–50% 或 p≥0.05 | 「未见显著差异（样本不足）」 |

## 必须同时披露
1. **30 kW 页 GSC 11 周展示 0**——需求缺失是上位约束，内链作用在其之下
2. 对照组 n 也只有 3–10，比较本身偏弱
3. 若中途 Perplexity 改版/限流严重 → 记「未测出（工具受限）」

## 止损
- 采样 8 次里限流 ≥5 次 → 停，写「未测出（限流）」
- 应用补丁后若站点检出大规模改动（>30 页）→ 顺延一周
