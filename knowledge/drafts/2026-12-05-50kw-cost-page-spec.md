# `/cost/50-kw-dc-fast-charging-station` 建页规格（2026-12-05 起草，执行不早于 12-13 队列完成）

> 预注册：`preregistration-geo-narrow-pages.md`（v3）
> 模板：`/cost/120-kw-dc-fast-charging-station`（8 周采样里被 AI 引用的那一页）

## 1. 头部字段
| 字段 | 值 | 约束 |
|---|---|---|
| title | `50 kW DC Fast Charging Station Cost (2026): Capex & ROI` | 30–60 字符 ✓（48）|
| H1 | `What does a 50 kW DC fast charging station cost?` | **查询原句**（对齐被引 120kW 页）|
| meta description | `What a 50 kW DC charger costs in 2026: hardware $25k–$80k, installed $40k–$120k, plus grid, civil and commissioning lines.` | 140–160 字符 |
| canonical | `https://www.anaricharge.com/cost/50-kw-dc-fast-charging-station` | |
| FAQ | **4 条**，JSON-LD 与正文逐字一致 | validate 会拦不一致 |
| dateModified | 由 `npm run build` 前置自动写入 | 不手写 |

## 2. 数字（全部来自站内已核页面，不新增）
| 项 | 数字 | 出处 |
|---|---|---|
| 硬件（50kW 单元）| **$25k–$80k** | `/blog/50kw-dc-charger-installation-cost`（22 国项目基）|
| **all-in 单站** | **$40k–$120k** | 同上 |
| 并网/电气工程 | **$30,000–$120,000** | 事实库 `cost.grid_connection_range` |
| 电网重地（新变压器/增容）| 单这一项可 **>$100k**，可超过硬件 | `/blog/50kw...` |
| 运营成本 | **$4,350–$8,500/月**（全包，电费为主）| `/blog/50kw...` |
| 参考：DOE 口径 | 硬件 $38k–$90k/枪 + 安装 $20k–$60k → 美国重并网站常 $80k–$150k | 同上（引 DOE）|

**只用这 6 组数字**。若写作需要更多，先从事实库/已核页取，取不到的**不写**。

## 3. 结构（复制被引页）
1. **Executive brief**（3 句）：50kW 是什么功率段、单站 all-in 区间、什么时候 50kW 是错的选择
2. **表 1：五项预算分解**（设备 / 安装土建 / 并网 / 调试 / 许可），每项给区间 + 占总额比例
3. **表 2：功率段对照**（20/30/40/50/60/90/120 kW：设备区间 + 典型场景 + 单枪/双枪）
4. **FAQ（4 条，与 JSON-LD 逐字一致）**
   - What does a 50 kW DC fast charger cost installed?
   - Is 50 kW enough for a highway site?
   - What drives the price above $120k?
   - How long does a 50 kW site take to energise?
5. **内链 ≥10 条**（控制内链混淆，见归因报告「追加证据」）：`/cost/`、`/blog/50kw-dc-charger-installation-cost`（锚文本用「安装成本指南」避免蚕食）、
   `/blog/transformer-upgrade-ev-charging`、`/blog/ev-charging-grid-connection-cost`、`/products/pales`、`/depot/` hub、`/markets/` 相关国别页（任选凑满 10 条）

## 4. 与 `/blog/50kw-...` 的防蚕食
| 页 | 定位 | 锚文本 |
|---|---|---|
| `/cost/50-kw-...`（新）| **成本表 + 对照** | 「50 kW 成本表」|
| `/blog/50kw-...`（既有）| 安装流程/时间线叙事 | 「50 kW 安装成本指南」|

两页 H1 不同、主表不同；28 天后检查两页 GSC 展示是否互相挤压。

## 5. 发布步骤（解冻后）
```bash
cd 06-site/anari-new-site && git pull --ff-only
# 1) 按 /cost/120-kw 模板生成 site/cost/50-kw-dc-fast-charging-station.html
# 2) npm run build（会写 dateModified + sitemap + .md 镜像 + llms）
# 3) node validate.js && node scripts/check-facts.js && node scripts/audit-inbound-links.js --min 3
SCOPE="site/" bash scripts/tools/publish.sh --msg-file /tmp/msg.txt site/
bash scripts/tools/deploy-sync-check.sh
# 4) curl 线上 200 + 标题一致
```

## 6. 验收
- validate PASS · facts PASS · 入链 ≥3
- 线上 200 · title/H1 与本文档一致
- **不动** `/blog/50kw-...`、**不动**第一批 11 页
