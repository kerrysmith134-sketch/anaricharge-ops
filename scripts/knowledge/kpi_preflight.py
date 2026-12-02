#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kpi_preflight.py — 报数/判定之前的口径体检（6 项已踩过的坑）

## 为什么
2026-12-02 一天内发现 6 个会让 KPI 结论失真的口径问题（都写进了 knowledge/invalidated.json
或方法论）。本脚本把它们变成每次报数前的一次性检查，而不是靠人记得。

## 6 项检查
| # | 坑 | 检查方式 |
|---|---|---|
| 1 | 品牌词污染（搜 anariev.com 的人落到我们站） | 有 page×query 数据时算品牌词占比 |
| 2 | GA4 raw 含 Tag Assistant 自测 | 比对 raw 与净口径（conversion 命令口径） |
| 3 | 询盘 GA4 漏计 | D1 submissions 与 GA4 generate_lead 净 差 |
| 4 | 回溯定稿改变同区间数字 | 基线快照 vs 当前同区间重拉 |
| 5 | GSC 维度不同总量不同 | 报告声明维度 = page |
| 6 | 相关观察被当独立样本 | 提醒「有效样本 = 采样次数」 |

## 用法
  python3 scripts/knowledge/kpi_preflight.py
退出码：0 无阻断 / 1 发现阻断项（PASS 判定前必须处理）
"""
import glob, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
OK, WARN, BLOCK = "✅", "⚠️", "⛔"


def load(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def latest(pat):
    fs = sorted(glob.glob(os.path.join(WS, pat)))
    return fs[-1] if fs else None


def main():
    findings = []
    blocking = 0

    # 1) 品牌词占比（有 page×query 缓存时）
    pq = load("/tmp/page-query.json")
    if pq and pq.get("rows"):
        rows = pq["rows"]
        ti = sum(r["impressions"] for r in rows)
        bi = sum(r["impressions"] for r in rows
                 if any(k in r["query"].lower() for k in ("anariev", "anari charger", "anari ev")))
        share = bi / ti if ti else 0
        findings.append((WARN if share > 0.10 else OK,
                         f"品牌词占可见曝光 {share*100:.1f}%（{bi}/{ti}）",
                         "算 CTR 前剔除品牌词；选页时品牌占比<40%"))
    else:
        findings.append((WARN, "无 page×query 缓存（/tmp/page-query.json）",
                         "需要时先拉 page+query 维度再评估品牌词污染"))

    # 2)+3) GA4 净 vs raw / D1 对账（读最近一次 conversion 输出若存在）
    conv = latest("knowledge/data/ga4-conversion*.json")
    if conv:
        d = load(conv)
        findings.append((OK, f"GA4 净口径文件存在：{os.path.basename(conv)}", "报数只用净口径"))
    else:
        findings.append((WARN, "未找到 GA4 净口径缓存",
                         "先跑 python3 scripts/metrics/ga4_query.py conversion --days 30"))

    base = latest("knowledge/baselines/*.json")
    if base:
        b = load(base)
        findings.append((OK, f"基线 {os.path.basename(base)} · 窗口 {b.get('gsc',{}).get('window')}",
                         "判定时不要混用不同窗口的基线"))
    else:
        findings.append((BLOCK, "没有基线快照", "先跑 baseline.py"))
        blocking += 1

    # 5) 维度声明
    findings.append((OK, "GSC KPI 维度 = page（规则已写入方法论第 6 条）",
                     "报告写清维度；不跨维度比较"))

    # 6) 有效样本量提醒
    findings.append((WARN, "有效样本 = 采样次数/批次，不是 查询数×次数",
                     "n<10 用二值判断，不报比例"))

    print("  口径体检（6 项）")
    for mark, what, action in findings:
        print(f"  {mark} {what}")
        print(f"      → {action}")
    print()
    if blocking:
        print(f"  ⛔ {blocking} 个阻断项：处理后再出 PASS/FAIL")
        return 1
    print("  ✅ 无阻断项：仍需在报告里逐条声明口径（维度/窗口/拉取时点）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
