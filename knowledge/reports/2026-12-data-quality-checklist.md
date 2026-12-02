# 数据口径体检清单（2026-12-02 一天内踩到的 6 个坑）

> 报任何 KPI 或做 PASS/FAIL 判定之前跑一次：
> `python3 scripts/knowledge/kpi_preflight.py`（已进 selftest，13/13）

| # | 坑 | 实测幅度 | 后果 | 正确做法 |
|---|---|---|---|---|
| 1 | **品牌词污染**：搜 `anariev.com` 的人落到我们站 | 可见曝光 14.9%（572/3841），/about 达 98% | 把品牌错配当"标题机会"（曾估 /about +8.8 点击） | 选页前按查询词剔除品牌占比 ≥40% 的页 |
| 2 | **GA4 raw 含 Tag Assistant 自测** | form_start 20 → 净 6（14 次是测试） | 漏斗结论全错（曾报"6 次失败"实际 0） | 只用净口径（`ga4_query.py conversion`） |
| 3 | **GA4 询盘漏计** | D1 2 条 vs GA4 净 `generate_lead` 1 条 | 若拿 GA4 报询盘会少报一半 | 询盘只认 D1 `submissions` |
| 4 | **回溯定稿**：同区间隔天重拉会变 | 基线与今日快照窗口右移 1 天：62→64 点击、8795→9201 展示 | 拿不同时点的数对比会得出假涨跌 | 报数必写「区间 + 拉取时点（PT）+ dataState」 |
| 5 | **GSC 维度不同总量不同** | 空维度 60/7,844 vs 页面维度 62/8,795（+163 展示/周） | 混用会让 CTR 从 0.70% 变 0.76% | KPI 固定页面维度，不跨维度比较 |
| 6 | **相关观察当独立样本** | GEO 61 个查询-次，有效样本≈7 | 算出虚假精度（±1%） | 有效样本 = 采样次数；n<10 用二值判断 |

## 为什么要有这份清单
这 6 个坑**全部是我今天自己踩的**，而且每一个都曾产出过看似合理的错误结论。
写成清单 + 脚本，是为了让 12-15 的判定不会再踩同一批坑。

## 12-15 判定前的固定顺序
```bash
python3 scripts/knowledge/kpi_preflight.py        # 1) 口径体检
python3 scripts/knowledge/cohort_verdict.py --gsc <新拉数据>   # 2) 机械判定
python3 scripts/knowledge/execution_audit.py      # 3) 确认执行过
```
报告中必须写明：区间、拉取时点（PT）、dataState、维度。
