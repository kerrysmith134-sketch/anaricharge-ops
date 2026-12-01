# 更正记录 · 2026-12-01：`submit_failure` 不是链路故障

## 我此前的错误结论
在 2026-11 月度归因报告与 CRO 方法论里，我写了：
> 「`submit_failure` 6 次 vs `form_submit` 3 次 —— 失败是成功的 2 倍，属链路问题，需优先排查。」

## 实际数据（D1 `site_events` 明细）
```sql
SELECT * FROM site_events WHERE name='submit_failure';
→ id 86: path=/inquiry lang=en country=TZ detail="project_type" 2026-11-28T08:46:32
→ id 90: path=/inquiry lang=en country=TZ detail="project_type" 2026-11-28T08:47:52
```
两条的 `detail` 都是 **`project_type`** → 这是**前端内联校验拦截**（用户没选项目类型，`track.js` 的
`check(input)` 返回错误、`preventDefault` + focus 到该字段），属于**防护正常工作**，不是服务端拒绝。

同窗口的完整序列：
```
08:46:32 submit_failure(detail=project_type)   ← 漏选项目类型，被拦
08:47:52 submit_failure(detail=project_type)   ← 再次被拦
08:49:52 submit_attempt                        ← 第三次通过校验，发起提交
08:49:54 page_view /inquiry + generate_lead     ← 跳到成功页
```

## 真正的异常只有一处
第三次提交出现了成功页（`generate_lead`），但 D1 `submissions` 里**没有对应行**。
这属于「成功页 vs D1 不一致」——与 11-12 修复的 Turnstile token 缺失问题同源（当时 403 → 退化到 Web3Forms）。
近 3 周无同类新增，故不是持续故障。

## 更正后的判断
| 项 | 原判 | 更正 |
|---|---|---|
| submit_failure 性质 | 链路故障 | **前端校验拦截**（detail=project_type） |
| CRO 优先级 | 先修链路 | 先降前端校验摩擦（给默认值/更早提示） |
| 链路健康 | 漏水 | 近 3 周无服务端失败；历史 1 例已修 |

## 已同步修正的文件
- `knowledge/cards/2026-12.json` → `submit_failure_before_cro` 主张与 falsifier
- `knowledge/methods/inquiry-form-cro.md` → L3 段与结论
- `08-execution/metrics/monthly/2026-11-attribution.md` → 第 2 节与建议 2

## 教训（写进规则）
**事件名 ≠ 原因**。`submit_failure` 这个名字暗示服务端失败，但实际是前端校验事件。
以后任何"失败率"类判断，必须先看事件 `detail` / 参数，再下结论；不看参数就下结论等于编数据。
