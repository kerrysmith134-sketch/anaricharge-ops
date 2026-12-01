# 队列补丁（12-13 解冻后直接执行）

> 5 个零点击页的 title/meta 替换方案，**已按站点测试规则预校验**：
> 标题 47–60 字符、与 H1 不同、无弱品牌后缀、全站不重复、meta 140–160。
> 当前**未应用**（冻结期）。

| # | 页面 | 现标题 | 新标题（字符） | 依据 |
|---|---|---|---|---|
| 1 | `/blog/ev-charging-revenue-share-hotels-parking` | Hotel EV Charging Revenue Share: Hosts Keep 5–25% | `Hotel EV Charging Revenue: 5 Host Deal Models (2026)`（52） | 搜索者处于方案觉，要"模型"不要"结论" |
| 2 | `/about` | Turnkey EV Charging & BESS Partner: 22 Countries (2026) | `Who Builds Your Charging Site: 22 Countries, 100+ Clients`（57） | 品牌页拿到非品牌曝光，要回答"谁来做我的项目" |
| 3 | `/products/` | Commercial DC Chargers 20–1200 kW & Liquid BESS (OCPP) | `DC Fast Chargers 20–1200 kW: Cost, Lead Time, OCPP 2.0.1`（56） | 商业意图搜索要价格与交期，不是规格罗列 |
| 4 | `/products/fora` | Fora 480–1200 kW Split DC Hub: 6–12 Dispensers, 600 A | `480–1200 kW Split DC Hub: 6–12 Guns, 600 A, Redundancy`（54） | 型号退副位，规格前置 |
| 5 | `/blog/ev-charging-station-feasibility-checklist` | EV Charging Feasibility: 9 Go/No-Go Checks (2026) | `EV Charging Site Feasibility: 9 Checks on One Page`（50） | 原已不错但 0 点击，"一页判定"更具体 |

## 执行步骤（每页）
```bash
cd 06-site/anari-new-site
# 1) 替换 <title> 与 <meta name="description">（同时改 og:title / twitter:title）
# 2) 门禁
npm run build && node --test tests/site.test.js && node validate.js && node scripts/check-facts.js
# 3) 发布（每次 2 页，SCOPE 限 site/）
SCOPE="site/" bash scripts/tools/publish.sh --msg-file /tmp/msg.txt site/
bash scripts/tools/deploy-sync-check.sh
```
完整 old→new 字符串在 `knowledge/cohorts/2026-12.json` 的 `pages[].patch` 里（可直接对拷）。

## 执行后的验收（12-15）
```bash
python3 scripts/knowledge/execution_audit.py     # 是否产生执行证据
python3 scripts/knowledge/cohort_verify.py       # 这 5 页的 CTR 是否达标
python3 scripts/knowledge/verify.py --baseline knowledge/baselines/2026-12-01.json
```

## 回滚条件
- 单页位次恶化 >3 位 → 恢复旧标题
- 14 天队列 CTR 仍为 0 → 记录 `failed`，不再套用同一公式
