# 2026-12-28 第一批实验只读判定操作手册

**适用范围：** 2026-12-13 至 2026-12-26 的 14 天第一批实验窗口。  
**当前边界：** R16 网站冻结期延长至 2027-01-05。本手册只允许读取 GSC、检查既有执行证据、核验污染并生成判定报告；不允许修改网站、推送网站提交、发布或部署。

## 0. 工作区

判定脚本默认从自身代码位置解析 Ops 仓库根目录，不再依赖某位开发者的 macOS home path。

如果实验数据工作区与 Ops checkout 根目录不同，在 shell 中设置绝对路径：

```bash
export ANARI_WEBSITE_WORKSPACE="/absolute/path/to/anari-workspace"
```

相对路径会被拒绝。该目录必须包含：
- `knowledge/cohorts/2026-12.json`
- `knowledge/baselines/`
- `08-execution/`
- `06-site/anari-new-site/site/`（本地完整、干净的 `kerrysmith134-sketch/anaricharge-website` Git checkout）

污染检查会核对 origin 仓库、完整 Git 历史和干净工作树；缺任一项都会返回 UNKNOWN，不会报告“0 个污染提交”。

## 0.1 生成八周网站增长趋势基线

在 Ops PR #31 的 workspace-portable 代码进入工作区后，先运行：

```bash
python3 scripts/metrics/growth_trend.py --weeks 8 --json
```

输出：
- `08-execution/tech/trend/growth-trend.md`
- `08-execution/tech/trend/growth-trend.json`
- `ops/page-age.json`（页面年龄缓存）

该流程拉取完整周 GSC 快照并读取站点 Git 变更、实验 hold 与 R16 freeze；它不修改网站内容。它会写入上述 Ops 本地诊断产物。若 OAuth、工作区或任一数据窗口校验失败，必须保留失败状态，不得手工补造数据。报告重点检查展示损失、点击损失、平均排名、页面/查询覆盖、页面年龄和窗口内站点变更；不要只看全站 CTR。

## 1. 拉取只读 GSC 数据

在判定日 2026-12-28 拉取预注册的精确窗口：

```bash
python3 scripts/gsc_pull.py \
  --start 2026-12-13 \
  --end 2026-12-26 \
  --data-state all \
  --out 08-execution/gsc-20261228-14d.json
```

必须使用默认普通搜索 overall/web 数据。不要用 `scope=generativeAi` 替代实验数据；生成式 AI 是独立子集，overall 已包含生成式 AI，二者不能相加。

拉取后先核对：
- `auth == "ok"`
- 没有 `gsc_error`
- property 为 `sc-domain:anaricharge.com`
- window 必须精确等于 `2026-12-13` 至 `2026-12-26`，不能更宽或更窄
- `method.data_state == "all"`
- `method.property_tz == "America/Los_Angeles"`
- 若存在 `first_incomplete_date`，它必须晚于 2026-12-26

T+2 必须按 GSC property timezone `America/Los_Angeles` 计算，不按中国时间或自动化默认时区计算。对 2026-12-26 结束的窗口，最早日期门槛是 **2026-12-28 00:00 America/Los_Angeles**；这对应 **2026-12-28 08:00 Africa/Johannesburg / 16:00 中国时间**。因此，12-28 中国时间上午执行仍是洛杉矶 12-27，必须判为 T+1 并拒绝正式判定。即使到达午夜门槛，也必须检查 `first_incomplete_date`：若其仍为 2026-12-26 或更早，继续等待；不得因日期达到 T+2 就跳过 API 完整性元数据。

当前 main 版 GSC puller 尚未暴露 `first_incomplete_date`；缺少该字段不能解释为“已确认没有未定稿数据”。PR #32 为此增加了元数据捕获，仍需独立审查/合并。若使用旧版 puller，必须记录该字段 unavailable，不能伪造值。

## 2. 生成只读判定报告

```bash
python3 scripts/knowledge/verdict_report.py \
  --gsc 08-execution/gsc-20261228-14d.json \
  --out knowledge/reports/2026-12-28-verdict.md
```

默认不接受污染。如果污染检查发现窗口内 title/meta/og:title/h1 变更，必须人工审查具体提交和页面；只有确认其不影响实验后，才允许显式增加 `--acknowledge-contamination`。不能为了得到 PASS 而忽略污染。

## 3. 预注册判定口径

- 队列定义 7 个主判页面；排除 `/products/fora` 后，6 个页面可参与主判。
- 至少 5 个主判页必须在 GSC 数据中有可用行，否则只能写“数据不足”，不得输出 PASS/FAIL。
- 主判点击 **≥6**：达到点击门槛；仍须通过位次恶化、执行证据和污染检查。
- 主判点击 **5**：`INSUFFICIENT`，不是 FAIL。
- 主判点击 **≤4**：`FAIL`，但本次实验统计力约 55%；FAIL 表示“本次未测出效果”，不等于证明标题公式无效。
- 任一主判页位次恶化超过 **3 位**：暂停 PASS/FAIL，延长观察并解释异常。
- 11/11 队列补丁执行证据必须可核验；执行审计失败、输出无法解析或分母为 0 时，不得判定。
- 污染检查退出码：0=已核验干净；1=发现污染，须人工审查；2=无法验证，必须停止。
- run log 文件缺失是 UNKNOWN，不得记作 0 条执行。

## 4. 保存证据

保留原始 GSC JSON、自动生成的报告、执行审计和污染检查输出。报告必须区分：
- 观察事实
- 预注册规则计算出的分类
- 需要人工判断的原因解释

不得把 GSC 点击等同于询盘；不得把通知发送等同于销售首响；不得编造 CRM/D1 商业结果。

## 5. 明确禁止

在 R16 冻结期内，不运行 `execute_cohort.sh --apply`，不修改任何网站页面、title、meta、h1、模板或 sitemap，不 push 网站仓库，不执行 build/deploy/publish。若需要后续改动，须等冻结结束并重新获得明确授权。
