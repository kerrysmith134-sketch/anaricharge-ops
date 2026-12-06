# 知识脚本冒烟检查（2026-12-06 21:4x）

> 触发：月度循环（2027-01-01）与两个判定日都会调用这些脚本；提前确认没有语法/入口错误。

## 结果
| 检查 | 结果 |
|---|---|
| `scripts/knowledge/*.py` 语法（ast.parse）| **79 个脚本 · 0 错误** |
| 关键脚本只读执行 | `next_domain` exit 0 · `monthly_due` 0 · `objective_status` 0 · `card_dependents` 0 · `geo_citation_rates` 0 |

## 说明
- 先前用 `--help` 逐个探测时，6 个脚本显示 FAIL —— **那是我的探测方式不对**：
  `cards.py / next_domain.py / scorecard.py / objective_status.py / geo_citation_rates.py / monthly_due.py`
  并不实现 argparse 的 `--help`（它们要么必须带子命令，要么直接运行）。
  改用「语法检查 + 只读执行」后全部正常。
- 教训：**"FAIL" 先看是不是探测方式的问题**，再怀疑脚本。

## 不做的事
- 不执行有副作用的脚本（`cycle.py` 摄取、`propose.py --apply`、`apply_cohort.py --apply`）
- 不联网（GSC/Perplexity 相关脚本只验证入口，不拉数）
