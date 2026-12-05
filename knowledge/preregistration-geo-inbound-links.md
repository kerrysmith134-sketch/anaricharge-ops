# 预注册：GEO「内链权重」实验（v4，2026-12-05；执行不早于 2026-12-13）

> 与 v3（新建 50kW 窄页）并行，但**优先级更高**：本实验只改一个变量（内链），能判定 v3 的混淆项。

## 依据（2026-12-05，全站入链分布实测）
| 页面 | 入链 | 全站排名 | 是否被 AI 引用 |
|---|---|---|---|
| `/blog/transformer-upgrade-ev-charging` | **29** | 71/702 | ✅ |
| `/cost/120-kw-dc-fast-charging-station` | **23** | 79/702 | ✅ ×2 |
| `/blog/ev-charging-grid-connection-cost` | **23** | 79/702 | ✅ |
| 全站中位数 | **2** | — | — |
| 前 10% 阈值 | 29 | — | — |

**三个被引页全部位于入链前 11%。** → 「内链权重」是与「窄匹配」并列的强候选解释，
且在**全部被引样本上都成立**（而窄匹配只在部分上直观成立）。

## 假设
把 `/cost/90-kw-dc-fast-charging-station` 的站内入链从 **6 → ≥25**（对齐被引页量级），
能让它在对应查询（`90 kW DC fast charger cost` 等）上**被 Perplexity 列入来源**。

## 干预集 / 对照集（单变量：只加内链，不改页面内容）
| 组 | 页面 | 当前入链 | 目标 |
|---|---|---|---|
| **干预** | `/cost/90-kw-dc-fast-charging-station` | 6 | **≥25**（从 /cost/ hub、/products/pales、国别市场页、blog 成本页等加 19+ 条）|
| 对照 A | `/cost/60-kw-dc-fast-charging-station` | 14 | 不动 |
| 对照 B | `/cost/240-kw-dc-fast-charging-station` | 15 | 不动 |

**为什么选 90kW**：入链 6（低于对照组），页面已存在（不新建内容 → 排除内容变量）。

## 测量（主）
用 `geo_ai_layer.py --extra`（协议已完成，额外复测）跑 3 条探测查询：
- 干预：`90 kW DC fast charger cost`
- 对照 A：`60 kW DC fast charger cost`
- 对照 B：`240 kW DC fast charger cost`

时点：**加链前 1 次（基线）、加链后 +14 天、+28 天各 1 次**。

## 判据
- **PASS**：+28 天内干预查询 ≥1 次把 `/cost/90-kw` 列入来源，**且**两条对照查询始终 0
- **部分**：干预被引但对照也被引（引擎整体波动）
- **FAIL**：干预 0 次 → 内链权重假设不成立（或 19 条不够），转 v3 的窄匹配假设
- **不作**：不因 FAIL 而盲目加到 50 条（先评估 v3 结果）

## 边界
- 单引擎（Perplexity）、探测查询是**我们自选**的（可能与真实用户措辞不同）
- 内链增加会同时改变爬取路径与页面权威，**无法完全分离**爬取 vs 权重
- 加链会动站内多个页面 → 必须在**解冻后**且**不碰第一批 11 页**；每页只加 1 条，改动面 ≥19 页，需逐页通过门禁
- 90kW 页本身内容未变 → 若被引，内容不是原因（这正是单变量的价值）

## 前置条件
1. 今天 ≥ 2026-12-13 且队列执行已完成
2. 基线一轮 Perplexity 探测（3 条查询）已记录
3. 站点仓库干净（0.5 步闸）
4. 加链后 `npm run build` + 三道门禁 + publish + 线上核对

## 止损
加链 ≤2 小时（19 页各 1 条）；28 天 0 被引 → 写「内链权重假设未成立」，转 v3（新建窄页）。

## 基线探测结果（2026-12-05 21:31，--query 三条）
| 探测查询 | 结果 | 说明 |
|---|---|---|
| `90 kW DC fast charger cost` | **低置信**（1,181 字 / 0 来源）| 渲染不全，未知 ≠ 0，需补测 |
| `60 kW DC fast charger cost` | **低置信**（1,181 字 / 0 来源）| 同上 |
| `240 kW DC fast charger cost` | **✅ 已被引**（3,317 字 / 3 来源）| 我们页面进入来源 |

### 基线带来的两个修正
1. **240 kW 不能再当对照组**（基线已被引）→ 改为**阳性对照**（说明"已有被引"的能力存在）
2. **60 kW / 90 kW 的基线是"未知"不是"0"** → 必须先补测到有效基线，否则前后对比无意义
3. 240 kW 页入链只有 **15**（非前 11%），却已在本查询上被引 →
   **「必须 25+ 内链」的说法被削弱**，窄匹配的解释相对加强

### 修正后的设计
| 组 | 页面 | 入链 | 角色 |
|---|---|---|---|
| 干预 | `/cost/90-kw` | 6 → ≥25 | 检验「加内链能否让原本不被引的窄页被引」|
| 对照 | `/cost/60-kw` | 14 | 不加链（同样窄页）|
| 阳性对照 | `/cost/240-kw` | 15 | 基线已引，用于判断引擎可用性 |

**前提**：60/90 两条探测必须先拿到**有效基线（非低置信）**；若连续两次仍低置信，本实验推迟。

## 追加：抓到「应用界面」的无效样本（2026-12-05 21:54）
连续两条 60/90 kW 探测都返回 **1,181 字 / 0 来源**，正文竟是 DSH 自己的界面
（「创建新队友 / 项目 / 会话」）→ **抓到的是应用页，不是 Perplexity**。
已在 `geo_ai_layer.py` 加两道防线：
1. 读 `document.title`/`location.href`，不含 perplexity 时重试导航一次（读不到就不阻断，避免误杀）
2. 正文含应用界面标记（创建新队友/没有可显示的队友/为您工作的持久型智能体）→ **判无效、返回空**

→ 这类结果现在是「无效抓取」，**不再是低置信 1,181 字**。基线仍需在浏览器空闲时补测。

## 基线状态：**未取得有效基线**（2026-12-05 21:5x 实测）
连续 4 次尝试（60/90 kW）都抓到 **DSH 应用界面**（1,181 字，含「创建新队友/项目/会话」）→
判定为**无效抓取**。已加两道防线（新标签页 + title/url 校验 + 正文标记检测），
现在会打印「⚠️ 抓到的是应用界面 → 本条记为无效」并返回空，**不会把 1,181 字当答案**。

**结论：本实验暂不启动。** 需满足以下任一条件才补基线：
1. 用户在 Chrome 里手动打开 Perplexity 并保持在前台，再跑 `geo_ai_layer --query ...`
2. 或等浏览器桥不再把「当前活动标签」解析为 DSH 页面时（环境问题，非脚本逻辑问题）

**在此之前不得加内链**——没有有效基线的前后对比毫无意义。

## 2026-12-06 修订：干预页改为 `/cost/30-kw`（90 kW 基线已被引）
### 为什么换页
- 抓取修复后实测：`90 kW DC fast charger cost` → **基线已被引**（2,230 字 / 5 来源）→ 无提升空间
- `30 kW DC fast charger cost` → **基线未引**（2,081 字 / 7 来源，我们不在来源里）→ 可用
- 30 kW 页入链仅 **5**（其它窄页 5–13）→ 加链空间最大

### 干预内容（只加内链，不改页面正文）
从下列**已链到其它 cost 页、但未链 30 kW** 的页各加 1 条（共 ≥20 条，使入链 5 → ≥25）：
`/blog/60kw-vs-120kw-dc-fast-charger-comparison-2026`、
`/blog/dc-fast-charger-specifications-20kw-to-960kw`、
`/cost/120-kw-…`、`/cost/20-kw-…`、`/cost/40-kw-…`、`/cost/90-kw-…`、
`/markets/bangladesh`、`/markets/india`、`/markets/indonesia`、`/markets/iraq`、
`/products/aquila`、`/products/pales`、
`/blog/50kw-dc-charger-installation-cost`、`/blog/120kw-vs-180kw-vs-240kw-dc-fast-charger`、
`/blog/800v-ultra-fast-ev-charging-architecture-guide`、`/blog/apartment-condo-ev-charging-roi`、
`/blog/bess-peak-valley-arbitrage`、`/blog/bess-grid-connection-acceptance`、
`/blog/bess-fire-safety-permitting`、`/blog/bess-operations-maintenance`

**锚文本**：含 "30 kW DC fast charger cost" 或 "30 kW charging station cost"，**不要统一「learn more」**。

### 对照
- 对照 A：`/cost/40-kw`（入链 7，基线**未知**→ 先探）
- 对照 B：`/cost/200-kw`（入链 5，基线**未知**→ 先探）
- 阳性对照：`/cost/90-kw`（基线已引，用于判断引擎当天是否可用）

### 基线探测工具（2026-12-06 新增）
```bash
python3 scripts/knowledge/geo_baseline_probe.py     # 批量探 → knowledge/experiments/geo-baseline.json
```
每条最多 3 次尝试；未知记 `unknown`（不当 0）。

## 基线探测现状（2026-12-06 00:0x）：**被限流卡住**
| 查询 | 最新结果 |
|---|---|
| 30 kW | unknown（3 次尝试均 chars=0）|
| 40 kW | unknown |
| 60 kW | unknown（71 字）|
| 200 kW | ask 超时 |
| **90 kW** | **cited**（早先单条跑，2,230 字/5 来源）|

**判断**：本会话对 Perplexity 已连续查询 10+ 次，**大概率被限流**（单条早先能成功，批量后连续 0 字）。
**处理**：停止探测；`geo_baseline_probe.py` 已加 `--delay`（默认 30s）与「每条新会话」。
下次在**间隔 ≥几小时**后（或换网络）重跑：
```bash
python3 scripts/knowledge/geo_baseline_probe.py --delay 45
```
**在拿到 30/40/200 kW 的有效基线前，不执行加内链**（否则前后对比无意义）。

## 限流的精确签名（2026-12-06 00:1x 实测）
Perplexity 页面 `main` 只有 **69 字**，内容为「答案 … 进行中 **55秒** 来源」，且计时**停在 55 秒不再增长**
→ 生成永远不会完成。**这是限流/拒绝服务，不是抓取 bug。**
（对比：正常成功时 main 有 2,000+ 字且出现来源列表。）

**判定规则（已写进 probe）**：尝试后正文 <200 字 → 记 `rate_limited`，**不记 unknown、更不记 not_cited**。

**恢复条件**：等待数小时，或在 Chrome 里手动确认 Perplexity 能正常出答案后再跑：
```bash
python3 scripts/knowledge/geo_baseline_probe.py --only 30-kw --delay 30
```

## 基线结果（2026-12-06 凌晨，限流间歇跑成）
| 页面 | 查询 | 基线 | 证据 |
|---|---|---|---|
| **`/cost/30-kw`（干预）** | `30 kW DC fast charger cost` | **not_cited** | 2,234 字 / 9 来源，来源中无我们 |
| `/cost/90-kw`（阳性对照）| `90 kW DC fast charger cost` | **cited** | 2,230 字 / 5 来源，含我们 |
| `/cost/40-kw`（对照）| `40 kW DC fast charger cost` | **rate_limited**（待补）| 生成卡 72 字 |
| `/cost/60-kw` / `200-kw` | — | unknown（待补）| — |

**结论：干预页（30 kW）基线确认为「未被引」，阳性对照（90 kW）确认「被引」→ 引擎当天可用。**
→ **可以开始干预**（等 12-13 后站点解冻；加 20 条内链，见 `internal-links-preview.md`）。
→ 对照 40 kW 基线仍缺，补测前其判定只能写「未测」。

## 限流的实际节奏（重要经验）
- 一次成功查询后，**紧接着的查询几乎必被限流**（生成卡在 55 秒）
- 冷却 **≥30–60 分钟**才能再成功一次
- 因此基线要**一次只探一条**，间隔半小时；批量跑必然全 unknown

## 干预补丁已生成并验证（2026-12-06 凌晨，**在 worktree 里，未碰生产**）
- 补丁：`knowledge/experiments/internal-links-30kw.patch`（294 行，20 个文件）
- 生成方式：`git worktree add /tmp/anari-links main` → 脚本插入 → 导出 diff → 删除 worktree
- **入链：5 → 25**（达到 ≥25 目标）
- 插入方式：17 条进 `Related reading` 的 `<ul>`，3 条进正文段落
- 门禁（在 worktree 里跑）：**validate.js 335 页 0 error** · **check-facts PASS（65 一致 / 2 未覆盖 / 0 不一致）**

### 应用方法（12-13 队列执行完成后）
```bash
cd 06-site/anari-new-site && git pull --ff-only
git apply ../../knowledge/experiments/internal-links-30kw.patch
"$NODE" validate.js && "$NODE" scripts/check-facts.js
SCOPE="site/" bash scripts/tools/publish.sh --msg-file /tmp/msg.txt site/
bash scripts/tools/deploy-sync-check.sh
```
（`$NODE` 用 `ls ~/.nvm/versions/node/*/bin/node | tail -1`）

### 注意
- 补丁基于 `2916ad14`；若 12-13 后站点 HEAD 变了，`git apply` 可能需 `--3way`
- **12-13 当天不要应用**（会与队列执行抢同一批文件）；按预注册要求排在队列完成之后

## 基线扩展（2026-12-06 00:1x，又跑成两条）
| 页面 | 入链 | 查询 | 基线 | 证据 |
|---|---|---|---|---|
| `/cost/30-kw`（干预）| 5 | 30 kW cost | **not_cited** | 2,234 字 / 9 来源 |
| `/cost/60-kw` | 14 | 60 kW cost | **cited** | 1,946 字 / 5 来源（含我们 1）|
| `/cost/90-kw` | 6 | 90 kW cost | **cited** | 2,230 字 / 5 来源 |
| `/cost/40-kw` | 7 | 40 kW cost | 限流待补 | 生成卡 72 字 |
| `/cost/200-kw` | 5 | 200 kW cost | 超时待补 | ask timeout |
| `/cost/360-kw` | 12 | 360 kW cost | 限流待补 | 73 字 |

### 一个反例：内链假说被削弱
- `/cost/90-kw` 只有 **6 条入链**，却**已被引**
- `/cost/30-kw` 有 5 条，**未被引**
- `/cost/60-kw` 14 条，已被引

→ **入链数不能解释 90 kW 被引**（它和 30 kW 几乎同样少）。
更可能的解释：**AI 回答更常引用「常见功率段」**（60/90/120 是主流商用档；30 kW 偏小众）。

### 对 v4 的影响
treatment=30 kW 仍然合适（基线未被引），但**判读要小心**：
若加 20 条内链后仍不被引 → 更可能是"30 kW 这个档位本身不被 AI 引用"，而不是"内链无效"。
→ 届时按 falsifier 的措辞写，并**再选一个主流档位**（如 240 kW，若基线未引）做第二例。

## 基线状态表（自动生成，随时可刷新）
```bash
python3 scripts/knowledge/geo_baseline_probe.py --only 240-kw   # 单条探（注意限流，一次一条）
# 汇总表：knowledge/experiments/geo-baseline-status.md（每次更新 JSON 后手工/脚本重生成）
```
当前已知：**30 kW 未被引 · 60 kW 被引 · 90 kW 被引**；40/200/240/360 仍未知（限流/超时）。

**判读提醒（重要）**：若 30 kW 加 20 条内链后仍不被引，**不能直接说「内链无效」**——
因为 60/90 kW 用更少入链就被引了，说明「功率段常见度」可能是更强变量。
届时按预注册写：「未观测到内链效应（与档位常见度混淆）」。

## 基线再更新（2026-12-06 00:30）：240 kW 也被引 → 「档位常见度」假说进一步增强
| 页面 | 入链 | 基线 |
|---|---|---|
| `/cost/30-kw` | 5 | **未被引**（2,234 字/9 来源）|
| `/cost/60-kw` | 14 | 被引 |
| `/cost/90-kw` | 6 | 被引 |
| `/cost/240-kw` | 15 | **被引**（2,107 字/7 来源，ours=1）|
| 40 / 200 / 360 kW | 7/5/12 | 限流/超时（未知）|

**规律：60/90/120/240（主流商用档）全被引；30 kW（小众档）未被引。90 kW 只用 6 条入链也被引。**

### 对本实验的结论（写死，避免自欺）
1. **内链假说无法被这份数据支持**：被引与否跟入链数不成单调关系（90kW 6 条被引，30kW 5 条不被引）
2. 更可能的解释是**查询/档位的市场常见度**（AI 回答更愿意引用它"见过很多"的档位）
3. **因此本实验降级为「单点可行性检验」**：给 30 kW 加 20 条内链后若被引，
   只能说"内链可能弥补档位劣势"（单例，不可推及）；若仍不被引，**不写「内链无效」**，
   写「未观测到内链效应；档位常见度是更强解释」

### 是否还执行干预？
**执行**（补丁已就绪、成本仅一次 apply + 门禁），但**预期下调**：
主要价值变成"排除内链作为该页不被引的原因"，而不是"证明内链能带来引用"。
