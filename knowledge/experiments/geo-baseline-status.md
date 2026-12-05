# GEO 逐页基线状态（自动生成）

> 生成于 2026-12-06T00:18:12 · 源 `knowledge/experiments/geo-baseline.json`

| 页面 | 入链 | 查询 | 基线 | 证据 |
|---|---|---|---|---|
| `/cost/200-kw-dc-fast-charging-station` | 5 | 200 kW DC fast charger cost | 未知 | ask error: timed out |
| `/cost/240-kw-dc-fast-charging-station` | 15 | 240 kW DC fast charger cost | 限流（未知） | attempt=2 chars=73 sources=0（无效/生成中） → 疑似限流（生成卡住，非抓取失败） |
| `/cost/30-kw-dc-fast-charging-station` | 5 | 30 kW DC fast charger cost | **未被引** | attempt=1 chars=2234 sources=9 ours=0 |
| `/cost/360-kw-dc-fast-charging-station` | 12 | 360 kW DC fast charger cost | 限流（未知） | attempt=2 chars=73 sources=0（无效/生成中） → 疑似限流（生成卡住，非抓取失败） |
| `/cost/40-kw-dc-fast-charging-station` | 7 | 40 kW DC fast charger cost | 限流（未知） | attempt=2 chars=72 sources=0（无效/生成中） → 疑似限流（生成卡住，非抓取失败） |
| `/cost/60-kw-dc-fast-charging-station` | 14 | 60 kW DC fast charger cost | **被引** | attempt=1 chars=1946 sources=5 ours=1 |

## 读法
- **被引**：Perplexity 返回来源里含 anaricharge/anariev
- **未被引**：正文>300 字且有来源，但来源里没有我们
- **限流**：生成卡在「进行中 55 秒」、main 仅 ~70 字 → 未知，**不当 0**

