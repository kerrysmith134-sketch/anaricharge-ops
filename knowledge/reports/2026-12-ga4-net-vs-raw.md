# 更正：GA4 的 20 次 form_start 里有 14 次是我们自己的测试

## 一、怎么发现的
想给 Novekta 那条「AI 搜索带来 6/6 SAL」找佐证，去查 GA4 会话来源，
结果 `ga4_query.py conversion` 直接给出了 raw / 诊断 / 净三列：

```
event               raw   诊断   净   诊断来源
form_start           20     14     6   tagassistant.google.com
submit_attempt        7      5     2   tagassistant.google.com
submit_failure        6      6     0   tagassistant.google.com
form_submit           3      1     2   tagassistant.google.com
generate_lead         6      5     1   tagassistant.google.com
```

## 二、这意味着我之前报的漏斗是错的
| 我之前说（round 40/41）| 真实（净口径）|
|---|---|
| form_start 20 · 4 用户 | **form_start 6** |
| submit_failure 6 次（还分析了半天）| **submit_failure 0** |
| form_start→submit 15% | **2/6 = 33%**（净）|
| 「6 次失败来自 1 个 TZ 用户」 | 失败事件在净口径下**为 0**；D1 那 2 条 `project_type` 可能是我们自己的测试 |

**我把 Tag Assistant 预览会话当成了真实用户行为。**
而且系统里早就有这个过滤器（"Exclude Tag Assistant preview traffic · Active"），
但它**不追溯历史**，所以查询必须自己剔除——`ga4_query.py conversion` 一直是这么做的，
是我没用这条命令，直接看了 `events` 的 raw 计数。

## 三、修正后的询盘漏斗（净口径，30 天）
```
form_start 6 → submit_attempt 2 → form_submit 2 → generate_lead 1
```
配合 D1：2 条 submissions（其中 Novekta 6/6 已 SAL）。

**样本极小**（6 次表单开始），任何转化率结论都不成立。

## 四、这条已写进 `invalidated.json`（第 7 条）
- **被推翻的信念**：GA4 事件计数可直接当业务漏斗
- **正确做法**：只用「净」口径（剔除 tagassistant 等诊断来源）；漏斗看 `ga4_query.py conversion`，不看 `events` 的 raw 行

## 五、为什么这个错值得记录
它让两个结论同时失真：
1. 「表单有 6 次失败」→ 实际 0 次，白分析了半天
2. 「转化率 15%，很差」→ 实际净口径 33%，且样本只有 6

**而且我昨天刚为此写了一份「submit_failure 不是放弃率」的更正**——
现在发现那个更正的前提（6 次失败）本身也是测试流量。

## 六、还留下的问题
- D1 `site_events` 里 11-28 那 2 条 TZ 的 `project_type` 失败：净口径应为 0，
  但 D1 记录了 → **D1 不区分测试流量**，需要确认是否我们自己的测试
- GA4 净口径下 `generate_lead` 只有 1，但 D1 有 2 条 submissions → 差 1 条，链路仍有 1 条丢失（或一条是测试）
