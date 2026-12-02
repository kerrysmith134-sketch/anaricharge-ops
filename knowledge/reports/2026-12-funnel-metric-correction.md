# 更正：`submit_failure` 不是「放弃率」，上一轮我把它读重了（2026-12-02）

## 上一轮的结论（部分不成立）
我写过：「6 次 submit_failure、1 个用户，说明 `project_type` 校验拦住真实客户」。
**这个推断有一半是错的。** 查了代码之后：

## 一、`submit_failure` 的触发条件被我用错了
`site/assets/js/h/inline/inquiry-2.<hash>.js`：
```js
form.addEventListener("invalid", function (e) {
  dlPush({ event: "submit_failure", ..., field: t.name });
}, true);
```
**只要浏览器触发 `invalid` 事件就上报一次**——包括我们自己代码**已经处理并挽回**的情况。

而 `inquiry-steps.js` 里恰好有挽回逻辑：
```js
submitBtn.addEventListener("click", function (ev) {
  if (current === "2") {
    var bad = firstInvalidInStep1();
    if (bad) { ev.preventDefault(); show(1, true); ensureStep1Notice(); bad.focus(); }
  }
});
```
→ 用户被切回第一步、看到提示、填好后继续提交。
**这种"被拦住但被挽回"的体验，同样计入 submit_failure。**

所以：`submit_failure` = **校验拦截次数**，不是**放弃次数**。
拿它当"流失率"会系统性高估问题。

## 二、D1 的事件表只有 172 行，且从 11-26 才开始
```
site_events: first 2026-11-26T16:43  last 2026-12-02T07:49  n=172
submit_failure 在 D1 只有 2 行，GA4 同期报 6 次
```
**两个数不一样**：D1 事件落库晚于 GA4 埋点（11-26 才开始），且可能丢事件。
→ **不能用 D1 `site_events` 做事件计数类 KPI**（它只能做"有没有、大概什么时间"的佐证）。

## 三、修正后的三条判断
| 上一轮说法 | 修正 |
|---|---|
| 6 次失败说明校验拦住真人 | **最多 2 次有 D1 佐证**（11-28 TZ 用户），其余 4 次来自 GA4 且可能含挽回案例 |
| 该用户失败 2 次才成功 | **成立**（D1 轨迹：08:46:32、08:47:52 两次 invalid，08:49:54 提交成功） |
| 需要修表单校验 | **结论仍成立但理由不同**：不是"大量流失"，而是"跨步骤校验的提示不够明确"（他重填了 2 分钟） |

## 四、正确的度量口径（写进方法论）
| 指标 | 定义 | 数据源 |
|---|---|---|
| 校验拦截率 | invalid 次数 / form_start | GA4（D1 不全） |
| **真实放弃率** | 有 form_start 但 30 分钟内无 submit_attempt 的会话占比 | GA4 会话级（需 session 维度，目前拿不到） |
| 提交成功率 | form_submit / submit_attempt | GA4 |
| 询盘数 | D1 `submissions` 行数 | **只认 D1** |

**结论：我们现在测不了"放弃率"** —— 需要会话级事件序列，而当前埋点只有事件计数。
在拿到会话级数据前，不许把 submit_failure 说成流失。

## 五、这条更正的价值
它避免了两个错误决策：
1. 以为表单有严重 bug → 花时间大改表单（实际多数被挽回）
2. 以为询盘漏斗很差 → 拿它当 skill 无效的证据（实际样本只有 3 个用户）

## 六、遗留问题（记录，不假装解决）
- 事件计数口径：D1 与 GA4 不同步（D1 少），以 GA4 为准并标注来源
- 会话级序列：需要给 track.js 加 session id 才能算真实放弃率 —— **属于站点代码改动，冻结期内不做**
