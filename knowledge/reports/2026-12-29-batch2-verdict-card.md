# 12-29 第二批判定卡（一页版 · 2026-12-06 写）

> 判第一批是 12-28（`verdict_report.py`）；**本卡是第二批（12-29）**。
> 预注册：`preregistration-batch2-2026-12.md` · 登记表 id `batch2-ctr-fixes`。

## 一条命令拉数据（必须覆盖 12-14~12-27）
```bash
cd /Users/kerrychu/anari-charge-website
python3 scripts/gsc_pull.py --start 2026-12-14 --end 2026-12-27 \
  --data-state all --out 08-execution/daily/gsc-cohort-2026-12-27.json
```

## 一条命令出骨架
```bash
python3 scripts/knowledge/batch2_report.py \
  --gsc 08-execution/daily/gsc-cohort-2026-12-27.json \
  --out knowledge/reports/2026-12-29-batch2-verdict.md
```

## 口径（写死，不许放宽）
| 项 | 值 |
|---|---|
| 页面 | 6 页（maintenance / maintenance-contracts / eu-afir / business-plan / gas-station-retrofit / uptime-sla-measurement）|
| 基线 | **7 点击**（11-08~12-05 合计）|
| PASS | **≥14** |
| 部分 | 8–13 |
| FAIL | **≤7** |

## 判读前必须排除（脚本已列，你要逐条核）
1. **位次跌 >3 的页** → 剔除并记录
2. **被并行团队改过 title 的页** → 剔除（`git log --oneline -- site/<页>` 查）
3. **位次 ≤3 却 0 点击** → 疑被 AI 概览吸收，注明「点击天花板受外部限制」
4. 若剔除后 <4 页 → 只能写「数据不足」

## 收尾五件
1. 把结论写满 `knowledge/reports/2026-12-29-batch2-verdict.md` 的「结论」节
2. 更新 `knowledge/experiments/registry.json`：`batch2-ctr-fixes.status = judged` + 一行结果
3. **归因台账记结果**（不写会一直是 pending，周检会报红）：
   ```bash
   python3 scripts/knowledge/attribution_ledger.py update --experiment batch2-ctr-fixes \
       --result pass|fail|inconclusive --evidence reports/2026-12-29-batch2-verdict.md
   ```
4. **若有卡片结论被支持/推翻 → 回写卡片**（先 `card_dependents.py --card <id>` 查依赖）
5. 记 run log + 会话回报 ≤6 行

## 措辞纪律
- FAIL 写「未测出（统计力有限）」，**不写「标题优化无效」**
- PASS 也要写清「两批页面不同、不能合并成一个更大结论」
- **不要**因为结果不好看就改阈值或改分母

## 绝对不要
- 不要用 `--data-state final`（会少最近 2–3 天）
- 不要用 12-13~12-26 的窗口判第二批（会少 12-14 前一天）
- 不要在判定当天再改页面（污染归因）
