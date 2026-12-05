# 12-08 GEO 第 8 次采样 · 人工执行清单

> 用途：Perplexity 前端改版后脚本无法自动发起查询（见 `reports/2026-12-03-geo-sampler-readiness.md`）。
> 你在**自己的 Chrome** 里跑下面查询，把结果贴回本文件末尾的表格，我用 `geo_manual_ingest.py` 入库。

## ⚡ 最小可完成版（9 条，约 15 分钟）——**先做这个**

时间紧就只跑这 9 条（4 簇各 ≥2），跑完就能入库；完整 20 条可留到下次。

| # | cluster | 查询 | cited_our | mentioned_our | top_domains |
|---|---|---|---|---|---|
| Q01 | cost | how much does a 120 kW DC fast charging station cost | | | |
| Q03 | cost | EV charging station cost for business site | | | |
| Q05 | cost | EV charging installation cost transformer upgrade | | | |
| Q06 | grid | install EV charging without grid upgrade | | | |
| Q10 | grid | battery storage peak shaving EV charging station | | | |
| Q11 | market | EV charging infrastructure market Jordan | | | |
| Q13 | market | EV charging highway Romania | | | |
| Q16 | product | modular DC charger upgrade 120 kW to 480 kW | | | |
| Q19 | product | OCPP 1.6J DC fast charger manufacturer | | | |

**记法（3 秒一条）**
- `cited_our`：来源列表有 `anaricharge.com`/`anariev.com` → 1；没有 → 0；**看不到来源 → `?`**
- `mentioned_our`：回答正文提到 ANARI/Anari/安纳瑞 → 1；否则 0
- `top_domains`：前 3 个域名，逗号分隔；**没有 AI 回答 → `no_ai_answer`**

跑完：
```bash
python3 scripts/knowledge/geo_manual_ingest.py --dry
python3 scripts/knowledge/geo_manual_ingest.py
```

---

## 怎么记（每条一行）

### 先确认工具
- **主工具**：Perplexity（`perplexity.ai`，登录态）。脚本已无法自动发起查询（2026-12-03 实测），
  所以由**人在自己的 Chrome 里跑**。
- **备选**：Google 搜索（会出 AI Overview 时也算 AI 回答），或 ChatGPT 带搜索。
- **12-04 实测结论**：浏览器自动化抓取 AI 回答文本**不可靠**（wb 快照失败、Perplexity 只渲染侧栏），
  不要再尝试脚本化 —— 人读人填是本轮唯一路径。

### 三个字段怎么判（判据写死，避免自我安慰）
- `cited_our`：**来源/引用列表**里出现 `anaricharge.com` 或 `anariev.com` → 1；否则 0
- `mentioned_our`：**回答正文**出现 `ANARI` / `Anari` / `安纳瑞` → 1；否则 0
  （**只看正文，不看来源**；两者独立，这正是 ghost citation 拆分的意义）
- `top_domains`：来源列表前 3 个域名，逗号分隔（例：`pv-magazine.com, evreporter.com, iea.org`）

### 三种特殊情况（都要如实写，不许编）
| 情况 | 怎么填 |
|---|---|
| 该查询**没有 AI 回答**（只有普通结果）| `cited_our=` `mentioned_our=` 留空，`top_domains` 写 `no_ai_answer` |
| AI 回答**存在但看不到来源列表** | `cited_our` 写 **`?`**（未知，不是 0），`mentioned_our` 照常判 |
| 页面打不开/被限流 | 整行留空并在备注列写 `unavailable` |

**为什么区分 `?` 和 `0`**：`0` 是"看了来源，没有我们"；`?` 是"没看到来源"。
把 `?` 当 `0` 会系统性低估我们的被引率。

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
