# 怎么扩展这套机制（给下一个会话/人）

> 本文件是**操作手册**，不是状态。状态看 [`STATUS.md`](STATUS.md)；时间看 [`TIMELINE.md`](TIMELINE.md)。
> 里面每一条都是 2026-12 这一个月踩坑后写下的。

## 一、加一张知识卡
1. 从**原文**取证（`knowledge/raw/` 或定向抓的具体文章页，不是索引页）
2. 写入 `knowledge/cards/<YYYY-MM>.json`，字段齐全：
   `id / domain / claim / conditions / falsifier / source(tier,publisher,url,published,role,accessed) / action / metric / skill_target / risk / durability / review_due`
3. **falsifier 写不出 → 这张卡作废**（不许"正确但不可证伪"）
4. 跑三道：
   ```bash
   python3 scripts/knowledge/cards.py validate knowledge/cards/<月>.json --layers
   python3 scripts/knowledge/rebuild_sections.py     # 渲染进 21 个技能
   python3 scripts/knowledge/audit.py
   ```
5. 同步计数：`doc_counts_check.py` 会告你哪份文档数字过期

## 二、加一条规则（文档规则 → 代码）
1. `knowledge/rules.json` 加条目：`id / rule / doc / impl_file / impl_marker / status`
2. **`impl_marker` 必须在代码里真实存在**（`rules_coverage_check.py --strict` 会核对）
3. 实现后：`python3 scripts/knowledge/rules_coverage_check.py --strict`

## 三、加一道守卫（只在异常时触发的检查）
**这类代码最容易被写坏而无人发现**（2026-12 连续出现三道"假闸"）。
1. 写实现
2. **同时写反例测试**：放进 `cohort_gate_selftest.py` 或 `guards_selftest.py`，
   断言"异常输入下它会拒绝"
3. 进周检（`weekly_checks.sh` 的 `run "..."`）

## 三之二、新规则/新检查上线前：**用已知数据反证**（2026-12-06 两条血的教训）
| 案例 | 我以为 | 实际 |
|---|---|---|
| 第二批加「必须有位次≤20的查询」 | 13 个候选全无机会 | 我自己存的是元组、没 position → 默认 99 → **近位恒 0**；修后有 4 个近位查询 |
| 周检项数写进文档 | 文档数字过期 | `--quick` 跳过的检查不计数 → 33/34 抖动 → **核对永远失败** |

**做法**：任何新规则/新计数器上线前，先拿**一个已知应该通过/应该命中的样本**跑一遍：
- 规则说"这页没机会"时，先用你确信有机会的页验证它不会误杀
- 检查器报红时，先造一个已知坏的输入，确认它真的会报红
- 计数类：分两种模式各跑一次，看数字是否一致

### 三之三、任何"将要发布到线上"的文本，都要过事实门禁（2026-12-06 两次事故）
| 事故 | 后果 |
|---|---|
| 12-13 队列补丁的 title/meta/h1 含「18 AI agents」| **该说法 2026-11-07 已被判不可用**，若不改会把违规说法发上线 |
| 第二批草案首版 meta 只有 123–139 字符 | 低于站点 140–160 要求，validate 可能拦 |

**规则**：
1. 队列补丁 / 草案 / 外联正文，**发布前都要过**：`cohort_patch_check.py` 或 `draft_check.py`（含禁忌说法黑名单）
2. 新增禁忌说法时，**同时加到两个检查器的黑名单**（现在共享 `RISKY_PHRASES` 语义）
3. 数字类主张一律问一句：「这个数字站内/事实库里有出处吗？」结构性数字（12 条条款、7 个数字）可以，公司事实数字必须查库

## 三之四、每次改动都要进归因台账（③ 的最后一环）
```bash
python3 scripts/knowledge/attribution_ledger.py add --skill <技能> --action "<做了什么>" \
    --expect clicks_14d --baseline "<基线>" --experiment <id>
python3 scripts/knowledge/attribution_ledger.py update --experiment <id> --result pass|fail|inconclusive --evidence "<判定依据>"
python3 scripts/knowledge/attribution_ledger.py list
```
台账：`knowledge/attribution/ledger.jsonl`。**没有台账，月度复盘只能说"做了很多"，说不出"哪次真的有效"。**

### 三之五、改卡片 claim 前，先查依赖（2026-12-06 教训）
我把「AI 偏常见档」撤回成「零展示更难被引」后，**决策 #17（建 150 kW 页）的依据失效**却没人提醒——
是人工回头补的。

```bash
python3 scripts/knowledge/card_dependents.py --card <card_id>
```
列出引用该卡的所有文件（决策 / 预注册 / 报告 / 技能）。**逐个检查口径是否还成立，再改卡。**

**顺序**：查依赖 → 改卡 → 同步改下游（决策/预注册/实验）→ 跑 audit 与周检。
**技能名以目录为准，别凭 domain 猜**（2026-12-06 两次踩坑）：
`link_building` / `keyword-strategy` 都不是技能名，实际是 `internal-linking`、`search-keywords`。
```bash
ls .agents/skills            # 唯一权威清单（21 个）
```
`cards.py validate` 会拒绝不存在的 skill_target——**看到这条报错不要绕过，改技能名或改 domain。**

## 四、开一个实验
1. **预注册**：`knowledge/preregistration-*.md`，必须含
   假设 / 干预 / 对照 / 主指标 / 判据（PASS/部分/FAIL）/ 边界 / 前置条件 / 止损
2. 若指标依赖外部引擎（Perplexity 等）：**先拿基线**，并记录无效/限流样本的识别方式
3. 判读前**先排除混淆**（如"内链 vs 档位常见度"），把混淆写进预注册
4. 结论写回 `rule_verification.py`（confirmed / refuted / inconclusive / tested）

### 四之一、外部引擎类实验的额外规矩（2026-12-06 加）
1. **先测能力**：能不能跑通（抓取是否拿到真实答案）→ 再决定实验
2. **先测稳定性**：同一查询连测 3–4 次，看结论是否一致；不一致就说明是概率性指标
3. **门槛 ≥8 次**：任何"会被/不会被引用"的判断，样本 <8 都只算线索
4. **限流要能识别**：正文 ~70 字、卡"进行中 55 秒" = 限流，记 `rate_limited`（不是 0）
5. **报数格式**：写「被引 k/n」，不写二元；n 和日期一起写

## 五、改文档时的硬规矩
1. **用 `scripts/knowledge/safe_edit.py`**（替换后回读校验）——裸 `str.replace` 会静默不生效
2. 改了数字 → 跑 `doc_counts_check.py`
3. 改了日期/排期 → 跑 `stale_dates_check.py --strict`（防"已过期仍写成待办"）
4. 文档里同时写"已完成"和"待办"是本项目最危险的状态

## 五之二、技能文本没有 git 历史 → 用快照
`.agents/` 被 `.gitignore` 排除，21+ 个 `SKILL.md` 只在磁盘上。改坏了无法回滚，也看不到"上个月长什么样"。
```bash
python3 scripts/knowledge/snapshot_skills.py          # 快照进 knowledge/snapshots/skills/<日期>/
python3 scripts/knowledge/snapshot_skills.py --check  # 与最近快照比对（哪些技能变了）
```
月度循环自动提醒（`monthly_due.py`）。**改了技能文本后当天跑一次快照。**

## 六、每次收尾
```bash
bash scripts/knowledge/weekly_checks.sh --quick     # 33 项
python3 scripts/knowledge/monthly_due.py            # 月度易忘事项
git add -A knowledge scripts/knowledge && git commit && git push
```
**允许「未测」，不允许「没记」**：没数据写 `unavailable`，不要留空或填 0。

## 七、不要做的事
- 不替并行团队改他们的文件（R12/R14）；不 `git revert` 一个已成功推送的提交
- 不在冻结期/队列观察窗内改页面
- 不用 `web_search` 代替 Perplexity 判定 GEO（同日实测：同一查询两层结论相反）
- 不把"渲染失败"记成"未被引"（低置信 → 排除分母 → 人工补测）

## 八、环境坑（2026-12 实测，5 次误判来源）
| 坑 | 表现 | 处理 |
|---|---|---|
| **node 不在 PATH**（nvm 安装）| validate/check-facts/入链/插件冒烟/两态自测全报红，但直接跑是好的 | 脚本里显式找 `~/.nvm/versions/node/*/bin`；`selftest.sh` 已补兜底 |
| **WebBridge 守护进程启动要写 `~/.kimi-webbridge/logs`** | `start` 报 operation not permitted | 需 full-access 重启；`wb.py health` 会显示 running=false |
| **Perplexity 限流** | main 只 ~70 字、卡「进行中 55 秒」| 记 `rate_limited`，冷却 30–60 分钟后一次只探一条 |
| **并行团队占用 site/** | 周检「站点仓库干净」红；12-13 0.5 步会拦 | 等其提交，不替他们 commit |
| **浏览器桥把活动标签解析成 DSH 页面** | 抓到「新建会话/队友」文本 | READ_JS 收紧到 `<main>` + 界面标记检测 |
| **navigate 超时（page load timeout）** | 批次中断、报 extension_error；非限流也非抓取 bug | 采样脚本已捕获并重试（退避 20s）；连试 3 次仍失败记 `browser_error`，稍后重跑 |
| **并发跑两个浏览器采样任务** | 后启动的报 `session "X" has no tab`（互相抢标签）| **采样必须串行**；脚本层无法互斥，靠纪律 |

**通用原则：报红先分辨「真失败 / 环境缺失 / 依赖被限流」，再动手。**

## 六、找一张卡（采用度的第一步）
```bash
python3 scripts/knowledge/card_search.py 关键词 [--domain seo_geo] [--limit 5]
```
命中后把 `id` 写进产物 `cards: <id>` 与 run_log `--cards <id>`；采用度看 `scripts/knowledge/skill_adoption.py --write`。
