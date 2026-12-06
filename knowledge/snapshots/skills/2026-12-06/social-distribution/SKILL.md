---
name: social-distribution
description: "把已写好的内容用最低成本分发到 LinkedIn / Quora / Reddit / YouTube Shorts / X / 行业社群，保证每篇内容 ≥5 个曝光触点且不惹人烦、不封号。触发词: 社媒, LinkedIn, Quora, Reddit, 分发, 内容复用, 短视频, Shorts, 社区, social, 一稿多用, 社群运营。"
---

# Social Distribution — 一稿五触点，不刷量也不被封

## 为什么这个 skill 存在

内容生产（W6：周二～周六 09:23，每天 1 篇长尾）已是稳定产能，但「发完就结束」意味着每次生产只换来 1 次曝光。这个 skill 把一篇 1200 词博客拆成 5–6 个触点，用**改写**而不是**复制粘贴**，并给每个平台一条硬边界——让分发变成可复跑的动作，而不是每天现场想「今天发什么」。

## 0. 铁律（违反任一条立即停手）

1. 事实口径只有一套：**22 国 100+ 客户**。禁止「30+ 国」，禁止把路线图国家写成已交付。
2. **不点名竞品**，不做排名，不做对比表。
3. **不做付费刷量**：不买赞、不买粉、不进互赞群、不用 engagement pod、不批量互关。
4. 同一段文字不改就发第二个平台 = spam，判罚比不发更重。
5. 外链先 `curl -sI` 确认 200，且链对语言：EN `/`、RU `/ru/`、ES `/es/`。
6. 图片只用真实装机照（`06-site/anari-new-site/site/assets/img/cases/`）与自有数据卡；不用图库、不用竞品现场图、不用未授权客户 logo。
7. 台账先建后发：`08-execution/community/publish-log.json` 没记录的动作不算做过，也无法复盘。

## 1. 一稿多用：1200 词博客 → 4 个形态

统一输入：已上线博客 URL + 3 个可核实事实（带数字）+ 1 张现场图 + 1 个结论。缺任一项就不分发。

### 1.1 LinkedIn 帖（主渠道，唯一走外链的形态）

四段固定结构，总长 800–1,200 字符：

- **钩子 1 行**：≤140 字符（feed 折叠线），写具体场景/数字，不写 "We are pleased to announce"。
- **3 个事实**：每行 1 个，必须带数字（kW / 台数 / 工期 / 温度 / 故障小时）。
- **1 个问题**：让懂行的人有话答（"Would you size 120 kW or 180 kW for a 12-bay depot?"），不写 "DM me"。
- **外链规则**：正文**不放链接**（平台降权外链）→ 发布后 5 分钟内自己第一条评论放链接，一句话说明它是什么，不复述正文。

```
A 12-bay bus depot in Czechia runs 12 × 120 kW DC, not one big cabinet.
· 1,440 kW site capacity on a single grid connection
· 12 units commissioned in 6 weeks
· The 240 kW flagship was bought once; 180 kW became the standard
How do you decide centralised vs distributed on a depot this size?
```

### 1.2 Quora 答（150–250 词，直接答案先行）

- 第一句就给答案，不铺垫（折叠只显示前两行）。
- 3–5 条可执行拆解（每条一行、动词开头）；数字只用站内已核验口径，不写 "best/top"，不点名竞品。
- 回链只在配额内（每周 ≤3 条），链到**直接回答该问题的页面**，不链首页。
- 结尾原样披露：`I work with an EV charging and BESS manufacturer.` 不写「但我不推销」这种辩解。

### 1.3 Reddit 帖 / 评（纯经验，不带链接）

- 第一人称讲**一个具体现场**：什么场景、选了什么、踩了什么坑、后来怎么改。
- 不出现品牌名与域名，不写官网腔（"our solution provides"）；只答不问——不发求建议帖、投票、调研。
- 数字照给，但给的是「我们那套」的经验值，不是产品规格表。

### 1.4 30 秒短视频脚本（Shorts / Reels，3 个镜头）

| 镜头 | 时间 | 画面 | 字幕 / 口播 |
|---|---|---|---|
| 1 钩子 | 0–3s | 现场照推近到铭牌或充电枪 | 一句反常识问句（"Why 12 × 120 kW instead of one 720 kW?"） |
| 2 事实 | 3–15s | 2–3 张现场照 / 数据卡快切 | 每个事实一句，配大写数字 |
| 3 收尾 | 15–30s | 整排桩全景或人物 | 一句结论 + "Full case in the comments" |

- 9:16，字幕**烧进画面**（静音可看），首帧不放 logo；链接只放评论，不放视频；不用版权音乐，用平台曲库。

### 1.5 X（可选，280 字符）

只取一个论点 + 一个数字 + 一张图。不把全文搬成 thread，不 @ 记者求转发。

## 2. 平台纪律（硬约束）

### LinkedIn（`/company/anari-energy/`，2,210 关注者，管理员号发）

- **每天 ≤1 帖**，每周 ≤5 帖（当前基线 3 帖/周：周一案例、周二新文、周四衍生）。
- 外链**只放第一条评论**；正文、图片、首评之外不再重复链接。
- **不 @ 陌生人**；@ 客户/伙伴必须拿到**书面同意**并存档，一条帖最多 @1 个；标签 ≤3 个（#EVCharging #BESS #DepotCharging），不用 #follow #like。
- 不删除重发同一帖（编辑会重推、删了再发判重复内容），错字用编辑修；评论 24h 内回，超 48h 不再顶。

### Quora

- **每周带链接 ≤3 条**；纯干货答每天 1–2 条。
- 优先抢 `unanswered`：`python3 scripts/browser/ops.py quora-search "<keyword>" --limit 15`，URL 含 `/unanswered/` 即首答红利。
- **必须披露身份**（制造商员工），每条都披露，不做「中立用户」伪装。
- 同一问题不重复答，不同问题不复制同一段（判 spam）；疑似限流时带链接回答间隔 ≥24h。
- 发布走脚本，默认 dry-run：`quora-answer "<Q_URL>" --text <draft.md>`；人看过再 `--confirm` 落笔、`--submit` 提交，两步都要确认。

### Reddit（养号期，先过门槛再谈分发）

- **养号门槛：账号 ≥30 天、≥50 karma**。工作区 W11 现行更严（karma <100 只备稿）→ **取更严者**。
- **只答不问**；不发提问帖、不发投票、不发自我推广帖。
- **前 10 帖/评不带链接**；带链接前先读该 sub 规则与 self-promo 比例（≤1:9）。
- **绝不交叉发同一链接**到多个 subreddit（cross-post spam 是最快的封号路径）；每周 ≤2 条原创内容，分散到不同 sub，不碰地域/政治/价格战话题。
- 不用脚本发布：手动，且发前先读该 sub 置顶规则。

### YouTube Shorts / X（可选，写清「什么时候值得做」）

- **做 Shorts 的三个条件（全满足）**：① 该文有 ≥3 张真实现场照或 1 段现场视频；② 主题「看得见」（安装、场地、故障、结构对比）；③ 有 1 个现成数字结论。否则不做——没有现场画面的 30 秒只会消耗信任。
- 频率：每两周 ≤1 条，与案例帖同周，不单独排期。
- **做 X 的条件**：有可截图的单一数字结论，且该话题有媒体在追（补贴、并网排队），否则跳过；两者都不买播放、不买转发、不搞 giveaway 涨粉。

## 3. 一周排期（与 W6 内容生产日对齐）

时区 **Asia/Shanghai (CST)**。周表是**基线动作**（保底）；Quora 纯干货答可每日补，但带链接配额不变；LinkedIn 每周 ≤5 帖的余量优先给案例。

| 日 | 内容生产 | 平台 | 时间 (CST) | 动作 | 门禁 |
|---|---|---|---|---|---|
| 周一 | 无新文（W2 编排） | LinkedIn | 16:00 | 案例图卡帖（9 个案例页任选 1 个：钩子+3 事实+问题） | G1 |
| 周一 | — | Quora | 15:41 | 日更 1 答（抢 unanswered，不带链接） | — |
| 周二 | ✅ 新文 09:23 | LinkedIn | 16:00 | 新文图文帖 + 首评外链（EU 08:00 窗口） | G1 + G2 |
| 周二 | ✅ | Quora | 15:41 | 同题 1 答（150–250 词） | G2* |
| 周三 | ✅ 新文 09:23 | X | 21:30 | 1 条数字结论 + 现场图（满足 §2 条件才发） | G1 |
| 周三 | ✅ | YouTube Shorts | 22:00 | 30 秒 3 镜头（每两周 1 条，链接放评论） | G1 + G3 |
| 周四 | ✅ 新文 09:23 | LinkedIn | 16:00 | 二次曝光：把周二帖最高赞评论扩成独立短帖（不带链接） | G1 |
| 周四 | ✅ | Reddit | 22:00 | 应答/评论 1–2 条（不带链接；养号期只读+评） | — |
| 周五 | ✅ 新文 09:23 | 行业社群 | 17:00 | WhatsApp / Telegram 群分享 1 次（先确认群规允许） | G1 + G4 |
| 周五 | ✅ | Quora | 15:41 | 本周第 3 条带链接答（之后只发干货） | G1 + G2 |
| 周六 | ✅ 新文 09:23 | Reddit | 22:00 | 原创经验帖 1 条（达标后，不带链接） | G1 + G5 |
| 周日 | 无 | — | — | 不发新内容；回评论、清台账、算周度量 | — |

`*` G2 仅在该条**带链接**时触发；不带链接的答只走 G1（首次）。
**分发 SLA**：新文上线后 **6 小时内**完成第一个触点（LinkedIn 16:00），**48 小时内**补齐 ≥5 个触点；超 SLA 不补发（过期内容不如不发）。
**每周上限**：LinkedIn ≤5 帖、Quora 带链接 ≤3 条、Reddit ≤2 条、Shorts ≤1 条、社群 ≤2 次；**一篇的 5 触点** = 周二 LinkedIn + 周二 Quora + 周三 X + 周三 Shorts + 周四 LinkedIn 衍生短帖 + 周五 社群。

## 4. 素材复用清单

| 素材 | 内容 | 最适合 | 不宜 |
|---|---|---|---|
| 现场装机照（9 个案例页、真实照片） | 以色列高温、捷克公交场站、埃塞 180kW 等 | LinkedIn 图卡、Shorts 镜 1、案例页复用 | Reddit（易被当广告，改为文字描述场景） |
| 装机数据（台数 / kW / 工期 / 温度） | 17 台 3,040 kW、12 × 120 kW、6 周交付 | LinkedIn 3 事实、Quora 拆解、Shorts 数字卡、X | Reddit 硬规格表 |
| 规格表（功率段、枪线、防护等级） | Fora/Vulco/Pales/Castor 等 | Quora 技术题、LinkedIn 轮播图 | Shorts（信息太密）；Reddit 只在被追问时逐条答 |
| 博客正文 1200 词 | 已上线文章 | LinkedIn 首评链接、Quora 回链页、X 单点提取 | 任何平台整段复制 |
| 三语页面 | EN / RU / ES | EN 主发；ES 投西语 Quora 题与西语社群；RU 同理 | 无对应受众的群（发了也白发） |
| LinkedIn 方形数据卡 | 柬埔寨 17 台、捷克 12 台等 | LinkedIn 重发（换角度，不换图重复发） | 直接进网站图网格（横竖比不符） |

## 5. 不可逆动作门禁（必须人工确认）

agent **不得自行执行**下列动作；需当轮人工确认，或已有该动作的书面授权（记入 `publish-log.json` 的 `authorized_by`）。

| 门禁 | 动作 | 为什么不可逆 |
|---|---|---|
| G1 | 任何平台**首次发帖**（账号首次或该格式首次） | 首帖定账号画像，发错只能删号重养 |
| G2 | 任何**带链接**的帖/答（LinkedIn 首评、Quora 回链、评论链接） | 链接被判 spam，域名被拉黑，删不掉 |
| G3 | 发布 **Shorts / 任何视频**（公开即被索引、可被下载） | 画面/字幕错误无法回收 |
| G4 | 在**行业社群**发言或分享（含转发） | 违反群规会被移出，且难再进 |
| G5 | **Reddit 首次发帖**或首次带链接（含养号达标确认） | 触发 sub 规则即封，按账号记 |
| G6 | **@ 任何品牌方/客户/媒体/记者** | 对外代表公司，错 @ 是公关事故 |
| G7 | 删除或重发已发布内容、编辑已发帖 | 编辑会重推、重复内容判罚 |
| G8 | 任何 DM / 私信外联（InMail、Reddit chat、X DM） | 属外联线，走 R4，不在本 skill 范围 |

授权形式：用户在该轮明确说「这条可以发」= 单次授权；批量授权必须写进台账，注明平台 + 条数 + 有效期。**沉默不是授权。**

## 6. 失败处理

### 6.1 先判断，别急着改

| 现象 | 判断 | 先做什么 |
|---|---|---|
| LinkedIn 触达 < 平常 20%、帖子页面不可见 | 降权/限流 | 停发 72h，查外链/敏感词/@ 数量 |
| Quora 答案 collapsed、被合并、提示 review | 判 spam 或重复 | 删链接改干货重答（同题只改一次） |
| Reddit 帖 `[removed]` 或收到 mod mail | 触发 sub 规则 | 读规则原文，不回怼，该 sub 停 30 天 |
| 无痕访问自己 profile 看不到内容 | shadowban | 停止一切动作，按 6.3 处理 |
| X 搜不到自己的推文 | search ban | 停 7 天，只发不带链接的图 |

### 6.2 恢复流程（四步，别加量）

1. **停 48–72h**：不加发、不换号、不删帖（删了丢证据）。
2. **查通知**：站内信、邮箱、mod mail、policy 提示——原文读完再动。
3. **换形态**：去链接、换角度、换素材，发**新内容**（不是同一篇）；2–3 条纯价值帖把权重养回来。
4. **记台账**：`status: restricted` + `hypothesis` + `recovery_action` + `review_at`（+14 天复查）。

### 6.3 Reddit 被封的正确做法

- **不堆申诉话术**：一次简短事实陈述即可——"I'm with a manufacturer, I read the self-promo rule as 9:1, I'll keep to answers only." 然后等。
- **换号即违规**：ban evasion 会连 IP/设备一起封，新号 30 天养号全部作废。不注册新号、不用小号顶帖、不借同事号。
- 接受损失：该 sub 永久退出，精力转回 Quora 与行业社群；已发的经验帖不删（删了更像跑路），但停止互动。

## 7. 度量与 UTM

### 7.1 每个平台记录什么（周维度）

| 平台 | 曝光 | 点击 | 会话 | 询盘 |
|---|---|---|---|---|
| LinkedIn | impressions / members reached | 首评链接 clicks | GA4 `linkedin/social` | form_submit + generate_lead |
| Quora | answer views / upvotes | 回链 clicks | GA4 `quora/community` | 同上 |
| Reddit | post views / upvote ratio | 养号期≈0 | GA4 `reddit/community` | 只记 session |
| YouTube Shorts | views / 平均观看 | 评论链接 clicks | GA4 `youtube/video` | 只记 session |
| X | impressions | link clicks | GA4 `x/social` | 只记 session |
| 行业社群 | 群内回复数 | UTM 点击 | GA4 `whatsapp-group/community` | 直接问询（人工记） |

口径：**会话与询盘以 GA4 `G-MT63H5Q8EV` + D1 `submissions.attr_first.utm_source` 为准**；平台后台自报曝光只作过程指标。
站点真实询盘仍为 0（Brevo 仅 1 个测试联系人）——**任何「询盘」必须能被 D1 记录点出来**，否则只是猜测。

### 7.2 UTM 规范（五参数，与站内归因一致）

```
https://www.anaricharge.com/<path>?utm_source=<platform>&utm_medium=<medium>&utm_campaign=<slug>-<yyyymm>&utm_content=<format>-<seq>&utm_term=<lang>
```

| 参数 | 取值 | 例 |
|---|---|---|
| `utm_source` | `linkedin` / `quora` / `reddit` / `youtube` / `x` / `whatsapp-group` | `quora` |
| `utm_medium` | `social`（LinkedIn/X）/ `community`（Quora/Reddit/群）/ `video`（Shorts） | `community` |
| `utm_campaign` | `<文章 slug>-<yyyymm>` | `bus-depot-charging-202611` |
| `utm_content` | `<形态>-<序号>` | `li-post-01` / `quora-answer-02` / `shorts-01` |
| `utm_term` | 语言或人群（可选） | `en` / `es` / `eu-cpo` |

- 所有社媒外链**必须带 UTM**（Reddit 养号期不带链接，故无）。
- **不用短链服务**（bit.ly 之类在 Quora/Reddit 直接判 spam），用完整 URL。
- 一条内容一个 `utm_content`，同一链接跨平台只换 `utm_source`；上线前 `curl -sI` 验 200 并确认语言版本。

## 自检清单

1. 口径是「22 国 100+ 客户」，全文无「30+ 国」，无点名竞品。
2. 这篇拆出了 ≥5 个触点，且没有任何一段文字被原样复制到第二个平台。
3. LinkedIn 正文无外链、链接在首评、今天 ≤1 帖、没有 @ 陌生人。
4. Quora 本周带链接 ≤3 条、优先答 unanswered、每条都有身份披露句。
5. Reddit 已过门槛（≥30 天 / ≥50 karma，取更严）、本次不带链接、没交叉发同一链接、没发提问帖。
6. 所有外链 200 且语言正确，都带 UTM 五参数，没用短链。
7. 本次没有未经确认就跑 G1–G8 的动作，`publish-log.json` 已记录。
8. 周度量已算：曝光/点击/会话/询盘，且会话与询盘能从 GA4 + D1 复现。

<!-- 提案：social-distribution · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：audience_first_research -->

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **platform_audience_scale**：社媒 KPI 不以「发帖数」或「Reddit/Quora 作答数」计；按平台受众规模与 B2B 意图分配，并把「平台外触达」与「站内点击」分开记
- **platform_properties_in_search**：把公司 LinkedIn/YouTube 账号接入 Search Console 的 platform properties，社媒 KPI 增加「在 Search 中的表现」一项
- **citation_share_goes_to_platforms**：GEO 三线并行：①自家**窄页**（对应具体查询）；②**平台存在感**（目录/评测/行业社群中能被引用的条目，按 R2 不点名竞品、按渠道规则不刷屏）；③被引用后**监测引用份额**（自家域名 v
- 其余：**scaling_vs_posting_more** / **audience_first_research** / **mining_audience_conversations** / **social_consistency_over_volume** / **social_repurpose_one_asset** / **stepps_shareability** / **social_b2b_linkedin_primary** / **social_trust_before_conversion**

## 方法论索引（2026-12）
- **方法论全文**：`knowledge/methods/social-b2b.md`
