---
name: cro-inquiry
description: "把 anaricharge.com 的流量变成能签单的询盘：七步诊断询盘链路断点（前端校验→提交接口→第三方响应→D1→Brevo→邮件→成功页埋点）、表单与落地页 CRO 清单、低流量 A/B 纪律、四层漏斗度量。触发词: 转化率, CRO, 询盘, 表单, 漏斗, 落地页, A/B, lead form, conversion, 询盘链路。"
---

# CRO — 让询盘链路先通，再谈转化率

> 单台数万到数十万美元，买家是 CPO / 总包 / 车队 / 分销商，决策周期数月。
> 本 skill 只做两件事：**证明链路通**（七步法，每步有判据），**提高每步通过率**（表单 / 落地页 / A/B）。
> 不做的事：改设计风格、加动效、上弹窗、做多变量。低流量站的 CRO 是外科手术，不是装修。

## 0. 算术与铁律

- **目标倒推**：月 50 条询盘 ÷ 1–2% 转化 = 2,500–5,000 访问。所以转化率每 +0.1 个百分点，等于月 +2–5 条询盘——**这是本站唯一还在可控区间里的杠杆**。
- 当前 28 天 27 次点击 ≈ 预期 0.3–0.5 条询盘。**「零询盘」在统计上说明不了链路坏**；同理「9 次 generate_lead（含测试）」也说明不了链路好。只有 D1 行数与回跳次数能判。
- 中间通过率参考（B2B 工业品，低流量）**⚠️ 无外部一手来源，属经验参考值**：访问→`form_start` 8–15%；`form_start`→`submit_attempt` 40–60%；`submit_attempt`→D1 落库 ≥98%；D1→销售可接手商机 30–50%。
  - 用法：只用来判断量级，**不能当达标线**；本站自己的数字以 D1 实测为准
  - **本站 D1 实测（2026-12-03 查，窗口 11-26~12-02）**：`page_view` 187 · `form_start` 1 · `submit_attempt` 1 · `generate_lead` 1 · `submit_failure` 2 → **各层样本 1，远不足以算通过率**
  - 复核命令：`python3 scripts/knowledge/funnel_baseline.py`（入口 <20 会拒绝算比率）
- **铁律**：① 公司口径只有 `22 countries` / `100+ customers`，禁「30+ 国」；② 不点名竞品；③ 转化率唯一真实口径 = D1 `submissions.status='sent'`；④ 公司域内不做不可逆动作（见 §7）；⑤ 数字改动后跑 `node scripts/check-facts.js`。

## 1. 链路诊断七步法（核心）

链路事实：`site/inquiry.html` 表单 `action=https://api.web3forms.com/submit`（access_key 在 234 行）→ Web3Forms 收件并 302 回跳 `/{,ru/,es/}inquiry?sent=1` → 成功页读 `anari_inquiry_sent` 门 → `generate_lead` + `sendBeacon https://api.anaricharge.com/nurture` → Worker（`workers/leads-worker.js`）写 D1 `submissions` → Brevo List 3。**回跳在 D1 之前发生**，所以「用户看到成功页」不等于「询盘落库」。

**① 前端校验**
- 期望：4 个 `required`（name / email / project_type / message）拦住空提交，`invalid` 事件推 `submit_failure{reason:"client_validation",field}`，页面不跳转。
- **2026-12 更正**：`submit_failure` 在 `invalid` 触发时就上报，**包含被我们代码挽回的案例**（切回第一步+提示+聚焦）→ 它只是「校验拦截次数」，**不是放弃率**。真实放弃率需要会话级序列，当前埋点做不到。
- 测：DevTools Console `document.querySelector('form.calc').checkValidity()`；清空 name 点提交，看是否停留本页 + `dataLayer` 多一条 `submit_failure`；手机端确认 `type=email` 键盘出 `@`、`autocomplete` 命中姓名/邮箱。
- 断了：点提交无任何反应（某段 IIFE 提前 `return` 或 JS 报错）；或直接整页刷新到 Web3Forms 错误页（无 JS 拦截）；或 `submit_failure` 的 `field` 长期集中在 `message`（说明该字段是主要摩擦点；**2026-12 起注意：这计的是被拦次数，不等于流失**）。
- 修：`checkValidity()` 为 false 却不提示 = 必改；`invalid` 监听必须 `capture:true`（原生事件不冒泡）；文案改为字段级（`reportValidity` 默认气泡在中文/俄语下常被裁切）。

**② 表单提交接口**
- 期望：POST 到 Web3Forms 返回 `HTTP 200` + `{"success":true}`，且响应是 302 到 `?sent=1`。
- 测（**会产生真实邮件，先走 §7 授权**）：
  ```bash
  curl -sS -i -X POST https://api.web3forms.com/submit \
    -H 'Origin: https://www.anaricharge.com' \
    -F access_key="$W3F_KEY" -F subject="CRO diag $(date +%F)" \
    -F name=diag -F email="diag+$(date +%s)@anarienergy.com" -F message="link test" | head -20
  ```
- 断了：`success:false` + `"message"` 提示 key 无效 / 表单被禁用 / 额度用尽；`429`；`403` 被 Cloudflare 挑战；`200` 但响应体是 HTML 错误页。
- 修：额度与收件箱在 Web3Forms 后台对账（免费额度以后台 Usage 为准，别背数字）；`access_key` 绑定的收件箱必须仍存在；`redirect` 必须是绝对 URL 且带 `?sent=1`；别在同一表单混两套后端。

**③ 第三方服务响应（回执 + 邮件投递）**
- 期望：Web3Forms 后台 Submissions 有一条；`sales@anarienergy.com` 收到 `New project inquiry — anaricharge.com`，SPF/DKIM/DMARC pass。
- 测：后台列表对时间戳；收件箱「显示原始邮件」看 `Authentication-Results`；同时看垃圾箱与转发规则；`wrangler tail anari-leads` 观察 Worker 是否收到配套 beacon。
- 断了：后台有记录但收件箱无 = 进垃圾箱 / 共享箱被忽略 / 转发规则指向废弃地址；SPF fail = 发信域被第三方代发。
- 修：加第二收件人 + 白名单；**把邮件降级为「通知」，D1 才是主档**（本链路的根因之一就是邮件被当成唯一真相）。

**④ 落库 D1**
- 期望：`submissions` 新增一行，`status ∈ pending_brevo|sent|stored|suppressed|dead`，`submission_id` 与 GA4 参数同值。
- 测：
  ```bash
  cd 06-site/anari-new-site
  wrangler d1 execute anari-leads --remote --command \
    "SELECT status,COUNT(*) n,MAX(created_at) last FROM submissions GROUP BY status"
  wrangler d1 execute anari-leads --remote --command \
    "SELECT submission_id,email,status,consent,last_error,created_at FROM submissions ORDER BY created_at DESC LIMIT 20"
  ```
- 断了：**D1 零行而 `generate_lead` 有数 = 结构性断点**。当前实现里 beacon 只在 `consent=1`（勾选营销订阅）时才发，默认不勾选 → 真实询盘从不落库；其次 `sendBeacon` 返回 `true` 但请求被 CSP `connect-src` 或 `text/plain` Blob 处理丢弃；再次 Origin 不在白名单 → 403，`no-cors` 让前端完全看不到。
- 修：**落库与营销同意解耦**——提交成功即写 D1（`consent=0` 存 `status='stored'`），营销序列才看 consent；验证：`SELECT COUNT(*) FROM submissions WHERE consent=0` 长期为 0 即证明缺口在代码不在流量。

**⑤ Brevo 同步**
- 期望：联系人进入 List 3（Inquiry Nurture），`ANARI_*` 归因属性齐全；重试 3 次后失败才 `status='dead'`。
- 测：
  ```bash
  curl -sS -o /dev/null -w '%{http_code}\n' "https://api.brevo.com/v3/contacts/<email>" -H "api-key: $BREVO_API_KEY"
  curl -sS "https://api.brevo.com/v3/contacts/lists/3/contacts?limit=50" -H "api-key: $BREVO_API_KEY"
  ```
- 断了：`status='dead'` + `last_error='brevo 401'`（key 过期/被撤，或受限 key 无 Contacts 写权限）；429；`suppressed`（抑制名单命中，合法但要看是谁加进去的）。
- 修：死信重放 `UPDATE submissions SET status='pending_brevo',retry_count=0 WHERE submission_id='...'`；key 在到期前 30 天轮换；Brevo 只做营销，销售真源是 D1。

**⑥ 邮件通知（到人）**
- 期望：新询盘 1 个工作日内有销售看到，且**不依赖个人是否刷收件箱**。
- 测：看是否有每日扫描 D1 新行的任务；`curl api.anaricharge.com/health` 返回 **403 属正常**（Origin 白名单），别当故障。
- 断了：D1 有新行但无人知晓（最危险的一种：链路通了，生意漏了）；邮件进垃圾箱；共享箱无 owner。
- 修：双通道告警（邮件 + WhatsApp/群机器人）；每日 09:00 拉一次 `status IN ('sent','stored')` 且 `created_at > 昨天` 的行；给每条询盘明确 owner 与 SLA。

**⑦ 成功页回跳与埋点**
- 期望：302 落到 `/{lang}/inquiry?sent=1`，HTML 200，出感谢横幅并隐藏表单，`dataLayer` 有 `generate_lead`（带 `submission_id` / `attr_*` / `page_language`）。
- 测：
  ```bash
  curl -sSI "https://www.anaricharge.com/inquiry?sent=1" | grep -Ei 'HTTP/|cf-cache-status|cache-control|location'
  ```
  浏览器手测：同标签正常提交一次，看横幅 + GTM Preview 的 `generate_lead` 参数；再刷新，确认**不重复计数**（`anari_inquiry_sent` 已销毁）。
- 断了：回跳落到 404 或首页（`redirect` 丢 query）；无横幅（`?sent` 被改写或表单选择器失配）；`generate_lead` 有 event 无参数（GTM 未建 `dlv` 变量）；RU/ES 页 `page_language` 串成 `en`（复制页漏改）。
- 修：`redirect` 用绝对 URL；`?sent=1` 页必须 `noindex` 或 canonical 指向 `/inquiry`，**否则搜索结果里出现「已发送、表单已隐藏」的页面，转化直接归零**；GTM 按 `ops/gtm-event-setup.md` 建 3 个触发器。

## 2. 断裂模式清单（按「先查这个」排序）

| 模式 | 症状 | 验证 | 修复 |
|---|---|---|---|
| **consent 门误设** | `generate_lead` 有数、D1 零行 | `SELECT COUNT(*) FROM submissions WHERE consent=0` 恒为 0 | 提交即落库（`stored`），营销外发才看 consent |
| **第三方表单额度用尽** | 表单直接报错、无回跳，`form_submit` 有而 `generate_lead` 掉 | Web3Forms 后台 Usage + 一次 `curl` 提交看 `success` | 付费或迁移到自家 `/nurture` 主链路；提前 80% 告警 |
| **`?sent=1` 被缓存/被索引** | 老访客或无提交者看到感谢横幅、表单隐藏 | `curl -sSI` 看 `cf-cache-status`/`cache-control`；`site:_inurl sent=1` | 关键页 `Cache-Control: no-store`；`noindex`；`?sent` 由 JS 读、HTML 不预渲染 |
| **sessionStorage 幂等门误拦** | 真提交但 `generate_lead` 不记；或刷新重复计 | 提交后看 `sessionStorage.anari_inquiry_sent` 是否残留/提前被删 | 门只写在 `submit` 事件里、只在成功页销毁；异常时用 `submission_id` 对账而非事件数 |
| **Origin 白名单配置错** | D1 零行，浏览器无任何报错（`no-cors` 不透明） | `curl -i -X OPTIONS https://api.anaricharge.com/nurture -H 'Origin: https://anaricharge.com'` | 白名单同时含 `www.` 与裸域；预发布域单独加；`no-cors` 必须服务端验证 |
| **CSP 拦 beacon / 表单** | 控制台 `Refused to connect`，业务侧无感 | DevTools Console + `site/_headers` 的 `connect-src` / `form-action` | 新后端域名必须同时进 `connect-src` 与 `form-action`；CSP 已 enforce，不会静默降级 |
| **CORS 预检失败** | OPTIONS 403，POST 也 403 | 同上 `curl OPTIONS` | 反射 Origin 而非 `*`；`Vary: Origin` |
| **Worker 超时 / 500** | 前端成功页正常，D1 无行 | `wrangler tail anari-leads` 看异常；查 D1 绑定与 `DB` 变量 | 持久化放最前（先写 D1 再外发）；Brevo 重试 3 次进死信 |
| **D1 写入失败静默** | 无 5xx、无死信，就是没行 | `SELECT COUNT(*)` 与 `audit_log` 对账（应有 `submission_stored`） | 写库失败必须返回 5xx 并告警；`audit_log` 是唯一不看代码的旁证 |
| **Brevo API key 过期** | `status='dead'`，`last_error` 含 401 | `curl /v3/contacts/<email>` 看 401/403 | 受限 key 需含 Contacts 写权限；到期前 30 天轮换；死信重放 |

> 判定顺序：先 D1（有没有行）→ 再回跳（有没有 `generate_lead`）→ 再第三方（Web3Forms 后台有没有记录）。三者组合能唯一定位断点，别从改文案开始。

## 3. 表单 CRO 清单

- **字段数**：可见 ≤6、必填 ≤4。当前 8 个控件 / 4 必填已达标——**不要再砍 email 或 name**；`company`、`country` 标「选填」并给示例 placeholder（现已有 `e.g. Germany, UAE, Brazil`），别删：它决定路由到哪个区域团队。
- **类型与键盘**：`type=email|tel`、`inputmode`、`enterkeyhint="send"`；`autocomplete` 必须给 `name/email/organization/country-name`（移动端自动填充能把完成率拉高一个档）。
- **错误提示**：禁浏览器默认气泡。字段级文案 + `aria-describedby`，用 `:user-invalid` 而不是 `:invalid`（后者一进页面就红）。
- **进度感**：单页 ≤2 屏。低流量站**不做分段表单**——每加一步就少一批样本，无法判定。
- **信任信号位置**：首屏 1 屏内，且紧贴表单上方。可用素材：`100+ customers`、`22 countries`、4 个地区办公室、`24h` 工程响应、`/cases/` 9 个案例页（含真实装机照）、CE/TÜV 认证。数字必须来自 `ops/fact-library.json`，改后跑 `check-facts.js`。
- **双通道**：WhatsApp（+86 188 6620 5186）与 `sales@anarienergy.com` 放在提交按钮正下方 + 移动端 sticky 条；文案给「不想填表也能问」的出口，不设门槛。
- **提交后**：成功横幅保留联系方式与「1 个工作日内回复」；**不要**把整页换成感谢页（丢二次转化）。
- **反 spam**：honeypot（`botcheck`）+ 时间戳足够。**不上 reCAPTCHA/Turnstile**：低流量站为省几条垃圾询盘牺牲真询盘，不划算。

## 4. 落地页结构模板（六段，按顺序）

1. **首屏**：一句价值主张（谁、给谁、什么结果）+ 数字证据（22 国 / 100+ 客户 / 24h）+ **单一 CTA**（去询盘），不要两个同等权重按钮。判据：关闭图片后仍能看懂你在卖什么。
2. **为什么是我们**：3 条**可核对**事实（自有产线 / 交付国别 / 认证 / 响应时效），每条不超过 2 行。禁「行业领先」「一站式解决方案」这类不可核对句。
3. **案例**：2–3 个与来路意图同类的案例（`/cases/` 现有 9 个：Jordan 160kW、Romania highway、Czechia bus depot、Cambodia 240kW、cold/hot climate、off-grid PV+ESS、AC wallbox、emerging markets），每个给「国家 + 功率 + 结果数字 + 现场照」。
4. **产品选择引导**：按场景而非按型号分流（公共快充 / 车队场站 / 目的地 AC / BESS+PV / 分销），3–5 个出口，点进去落到对应产品页。避免让买家自己读 9 条产品线。
5. **FAQ**：4–6 条，与 JSON-LD **逐字同源**（`validate.js` 会拦）；必须回答「多少钱 / 多久交付 / 售后谁管 / 能不能本地认证」。
6. **二次 CTA**：同一条 CTA 复述 + 备用通道（WhatsApp / 邮箱 / ROI 计算器），给「还没准备好」的人一个不离开的台阶。

## 5. A/B 测试纪律

- **样本门槛先算再开**：两组比较、检测 20% 相对提升（2.0%→2.4%）、α=0.05、power=0.8 → 每组约 **2.1 万次转化机会**。月访问 2,500–5,000 的站**做不了并行 A/B**。结论：在先做「先后对照（before/after）+ 中间指标」，别开多变量。
- **可测的主指标**：`form_start`→`submit_attempt`（比询盘多 10 倍样本）。询盘数只做方向参考，不做显著性判定。
- **判定**：每个变体至少 50 次事件才看方向、200 次才下结论；双比例 z 检验 `|z| > 1.96` 才算显著；否则写「无结论」，不要挑好看的窗口。
- **最短运行**：2 个完整周（覆盖工作日/周末差异），且中途不改页面——改一次等于重开。
- **一次只改一个**：标题 / CTA 文案 / 字段数 / 信任信号位置，四者分开测。改结构要整页换，否则归因不清。
- **不测**：按钮颜色、圆角、阴影、微动效。投入产出比为零，且低流量下永远测不出显著。

## 6. 度量：四层漏斗与唯一口径

| 层 | 事件 | 触发点 | 说明什么 |
|---|---|---|---|
| 触达 | `form_start` | 首次 `focusin` 表单任一字段，每页一次 | 表单本身有没有吸引力（标题/信任信号/字段数） |
| 尝试 | `submit_attempt` | `submit` 事件（已过原生校验） | 真实提交意图，**比询盘多一个量级，是 A/B 主指标** |
| 失败 | `submit_failure` | `invalid`（capture） | **仅客户端拦截**；服务端失败发生在站外回跳，浏览器不可观测。**含被挽回案例**→不可当放弃率 |
| 成功 | `generate_lead` | `?sent=1` + `anari_inquiry_sent` 门 | 回跳成功，含归因 6 参数与 `submission_id` |

- **口径铁律**：转化率的唯一真实分子 = D1 `submissions.status='sent'`（含 `suppressed`/`stored` 需单列，不算成交）。GA4 数字用于诊断**哪一层**掉的，不用于报 KPI。
- `form_submit` 是 GA4 增强测量自动产生的事件，**不是**代码里的 `submit_attempt`；两者不可混用（前者会包含未通过校验的尝试）。
- 周报只报三个比值：`form_start/会话`、`submit_attempt/form_start`、`D1 行数/submit_attempt`。三者任一骤降即为链路告警。
- **反例**：用 Brevo 联系人数当询盘数——`consent=0` 的询盘不进 Brevo，会系统性低估；用 `generate_lead` 当询盘数——含测试与重复回跳。

## 7. 不可逆动作门禁

- **一次真实 E2E 提交 = 真实邮件 + D1 一行 + 可能的 Brevo 联系人与欢迎序列**。发信、建联系人、删数据、改线上配置**必须逐次获得用户授权**，写明：测试邮箱、`consent=0`、时间窗。
- **绝不用真实客户邮箱测试**；**绝不用 `consent=1` 测试**（会触发 nurture 序列，发出去不可撤回）。
- 测试后必须清理三处，缺一处就是数据污染：
  ```bash
  wrangler d1 execute anari-leads --remote --command \
    "DELETE FROM submissions WHERE submission_id='<ID>'"
  curl -sS -X DELETE "https://api.brevo.com/v3/contacts/<test-email>" -H "api-key: $BREVO_API_KEY" -i
  ```
  `audit_log` **保留不删**（审计价值高于整洁）；`suppressions` 只在真的退订/投诉时写。
- 清理后用 `SELECT` 复核为零行，并在执行记录里留「测试时间 / 邮箱 / 已清理」三要素。

## 自检清单

1. `wrangler d1 execute anari-leads --remote --command "SELECT status,COUNT(*) FROM submissions GROUP BY status"` 结果与 GA4 `generate_lead` 同量级；差一个量级即链路未通，**先修链路再改文案**。
2. 三语 `/inquiry`、`/ru/inquiry`、`/es/inquiry` 的 `action`、`access_key`、`redirect`、`page_language` 四处逐一对齐，无复制残留。
3. `?sent=1` 页 `noindex`（或 canonical 指向 `/inquiry`），且 `curl -sSI` 不返回长缓存头。
4. 表单必填 ≤4、可见控件 ≤6、每个输入有 `autocomplete`、错误提示是字段级而非浏览器气泡。
5. 首屏 1 屏内有「22 国 / 100+ 客户 / 24h 响应」三者至少其二，且数字与 `ops/fact-library.json` 一致（改过就跑 `check-facts.js`）。
6. 本次结论只用了 D1 与四层漏斗，没有拿 Brevo 联系人数或 `form_submit` 当询盘口径。
7. 任何 E2E 测试都有授权记录，测试数据已按 §7 三处清理并复核为 0。
8. 若做了 A/B：只改一个变量、跑满 2 周、给出 z 值或明确写「无结论」。

<!-- 提案：cro-inquiry · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：people_first_content -->

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **consent_denied_gives_cookieless_pings_not_zero**：① 本站 consent 拒绝率高 → **GA4 不能当 KPI**（我们实测 form_submit=0），KPI 以 D1 为准；② 想恢复 GA4 可用性：先上 CMP 且保证同意率，再等建模
- **form_fields_over_steps**：询盘表单先减字段到 4 项（邮箱/国家/需求类型/一句话需求），而不是做分步向导
- **keyword_stuffing**：内容门禁增加”关键词密度与重复检查“：同一主词在一页出现次数超过合理问答需要即报警
- 其余：**people_first_content** / **query_intent_commercial_split** / **submit_failure_before_cro** / **no_false_success_on_form_pages** / **d1_pageview_includes_self** / **inquiry_consent_zero_blocks_marketing** / **cta_param_must_match_form_options** / **krug_cognitive_load** / **storybrand_two_cta** / **visual_hierarchy_three_levers** / **objection_mapping_content**

## 方法论索引（2026-12）
- **方法论全文**：`knowledge/methods/inquiry-form-cro.md`
