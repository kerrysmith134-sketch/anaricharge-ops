# 12-08 GEO 第 8 次采样 · 人工执行清单

> 用途：Perplexity 前端改版后脚本无法自动发起查询（见 `reports/2026-12-03-geo-sampler-readiness.md`）。
> 你在**自己的 Chrome** 里跑下面查询，把结果贴回本文件末尾的表格，我用 `geo_manual_ingest.py` 入库。

## 怎么记（每条一行）

跑完后在文末表格里填：

- `cited_our`：Perplexity 的来源列表里有没有 anaricharge.com / anariev.com（有=1）
- `mentioned_our`：回答正文里有没有提到 ANARI/Anari/安纳瑞（有=1）
- `top_domains`：来源里出现的前 3 个域名（逗号分隔）

## 查询清单（20 条 · 每簇 5 条；**至少跑 9 条**，每个 cluster 至少 2 条）

| id | cluster | 查询 | cited_our | mentioned_our | top_domains |
|---|---|---|---|---|---|
| Q01 | cost | how much does a 120 kW DC fast charging station cost | | | |
| Q02 | cost | DC fast charger price per kW commercial | | | |
| Q03 | cost | EV charging station cost for business site | | | |
| Q04 | cost | 60 kW DC fast charger price | | | |
| Q05 | cost | EV charging installation cost transformer upgrade | | | |
| Q06 | grid | install EV charging without grid upgrade | | | |
| Q07 | grid | EV charger derating high ambient temperature | | | |
| Q08 | grid | EV charging station hot climate desert 45C | | | |
| Q09 | grid | EV charging site limited grid capacity solution | | | |
| Q10 | grid | battery storage peak shaving EV charging station | | | |
| Q11 | market | EV charging infrastructure market Jordan | | | |
| Q12 | market | EV charging stations Cambodia | | | |
| Q13 | market | EV charging highway Romania | | | |
| Q14 | market | EV charging emerging markets supplier | | | |
| Q15 | market | EV charging tender Africa fleet depot | | | |
| Q16 | product | modular DC charger upgrade 120 kW to 480 kW | | | |
| Q17 | product | CCS2 GB/T dual gun DC charger | | | |
| Q18 | product | turnkey EV charging station supplier China | | | |
| Q19 | product | OCPP 1.6J DC fast charger manufacturer | | | |
| Q20 | product | DC fast charger with advertising screen | | | |

## 说明

- 只测 Perplexity（与历史 7 次一致，保证可比）
- 不要改查询措辞——改了就不是同一协议
- 跑不完 9 条也没关系：**跑了几条记几条**，我在入库时按实际条数算有效样本
