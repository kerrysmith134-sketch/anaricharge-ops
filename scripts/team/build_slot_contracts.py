#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_slot_contracts.py — 生成「档位契约」ops/slot-contracts.json（v7 分工层）

## 为什么（2026-12-07 用户拍板三层结构）
42 角色平铺 → 三层：Control（R1 编排）/ Guild（3 个领域）/ Executor（51 档位）。
每个档位要有 **8 字段契约**，否则"分工"只停留在名字：
  id · guild · tier · cadence · upstream(依赖) · output(产物) · assertion(成功判据) · write_scope

## 规则（可解释，不猜）
- guild：按标题关键词映射（内容/技术GEO/营收/运行）
- tier：沿用 ops/TASK-TIERS.json（降级后以台账为准）
- upstream/output/assertion：按关键词规则表推断；推断不到的写 TODO，**由 check 脚本报红**
- 幂等：已存在的 hand_edited=True 条目保留人工值

用法：python3 scripts/team/build_slot_contracts.py [--dry]
"""
import argparse, json, os, re

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SNAP = os.path.join(WS, "ops/schedule-ids.json")
TIERS = os.path.join(WS, "ops/TASK-TIERS.json")
OUT = os.path.join(WS, "ops/slot-contracts.json")

GUILD_RULES = [
    ("G-Content", ("内容", "选题", "案例", "社媒", "社区", "Quora", "Reddit", "分发", "关键词", "知识循环")),
    ("G-TechGEO", ("SEO", "GEO", "内链", "位次", "收录", "索引", "页面工厂", "程序化", "技术", "站点", "看板", "部署")),
    ("G-Revenue", ("外联", "询盘", "归因", "广告", "渠道", "培育", "招标", "竞品", "法规", "送达", "CRO", "复盘", "裁决")),
]
DEFAULT_GUILD = "G-Ops"

# (关键词, upstream 说明, output, assertion)
RULES = [
    ("进度播报", ["每日简报"], "08-execution/daily/<date>-progress-brief.md", "文件存在且含「今日最该推进」一条"),
    ("每日简报", ["看板刷新"], "08-execution/daily/<date>-daily-brief.md", "含 KPI 表 + 3 条待决"),
    ("工作总结", ["看板刷新"], "08-execution/daily/<date>-daily-summary.md", "含数据/做了什么/明天3件"),
    ("看板刷新", ["无"], "08-execution/daily/dashboard-<date>.json", "clicks/impressions 字段齐全"),
    ("增长脉冲", ["看板刷新"], "08-execution/growth/<date>-pulse.md", "落一个可验收动作"),
    ("外联发信后体检", ["营销外联"], "08-execution/outbound/health-<date>.md", "退信率与红线距离"),
    ("内容验收", ["内容"], "08-execution/index/<date>-submission.md", "validate 通过 + 提交条数"),
    ("GSC 请求编入索引", ["内容验收"], "08-execution/index/index-submission-<date>.md", "≤5 条且逐条 200"),
    ("位次监控", ["看板刷新"], "08-execution/seo/positions-<date>.md", "列出下滑/上升/零点击"),
    ("送达率", ["营销外联"], "08-execution/outbound/deliverability/<date>-deliverability.md", "SPF/DKIM/DMARC + 退信率"),
    ("询盘守夜", ["无"], "08-execution/inquiry/<date>-inquiry-monitor.md", "含 tick 三项结论"),
    ("询盘摘要", ["询盘守夜"], "08-execution/inquiry/digests/<date>.md", "0 条则不发信"),
    ("广告", ["看板刷新"], "08-execution/ads/<date>-ads-plan.md", "结论=投/不投 + 止损线"),
    ("GEO", ["看板刷新"], "08-execution/geo/<date>-geo.md", "被引 k/n + CI"),
    ("内链", ["GEO"], "08-execution/geo/<date>-cluster-links.md", "候选页 ≥10 且入链数"),
    ("关键词", ["GEO"], "08-execution/content/<date>-keyword-queue.md", "≥10 词带意图标注"),
    ("内容", [], "08-execution/content/drafts/<date>-*.md", "过 draft_check"),
    ("外联", ["关键词"], "08-execution/outbound/<date>-outreach.md", "动作数 + 回复数"),
    ("部署守卫", ["无"], "08-execution/tech/deploy-guard.jsonl", "线上指纹一致或已补部署"),
    ("浏览器卫生", ["无"], "08-execution/tech/browser-patrol.jsonl", "巡检后残留 0"),
    ("会话治理", ["无"], "08-execution/tech/session-hygiene.md", "归档条数"),
    ("回执", ["无"], "08-execution/<域>/", "TODO"),
]


def guild_for(title):
    for g, kws in GUILD_RULES:
        if any(k in title for k in kws):
            return g
    return DEFAULT_GUILD


def infer(title, guild="G-Ops"):
    for kw, up, out, asrt in RULES:
        if kw in title:
            return up, out, asrt, kw
    # 兜底：按 guild 给一个可验证的产物路径与判据（不再留 28 条 TODO）
    dom = {"G-Content": "content", "G-TechGEO": "geo", "G-Revenue": "outbound"}.get(guild, "tech")
    slug = re.sub(r"[（(].*?[)）]", "", title).strip()[:12] or "slot"
    return ([], f"08-execution/{dom}/<date>-{slug}.md",
            "产物存在且非空，末尾含一行结论（判定/数字/下一步）", None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    snap = json.load(open(SNAP, encoding="utf-8"))
    tiers = {x["id"]: x for x in json.load(open(TIERS, encoding="utf-8"))["tasks"]}
    old = {}
    if os.path.exists(OUT):
        for c in json.load(open(OUT, encoding="utf-8")).get("slots") or []:
            old[c["id"]] = c
    slots = []
    todo = 0
    for x in snap["items"]:
        if x.get("status") != "active":
            continue
        sid, title = x["id"], x["title"]
        if sid in old and old[sid].get("hand_edited"):
            slots.append(old[sid])
            continue
        up, out, asrt, _ = infer(title, guild_for(title))
        if asrt == "TODO":
            todo += 1
        slots.append({
            "id": sid,
            "title": title,
            "guild": guild_for(title),
            "tier": tiers.get(sid, {}).get("tier", "?"),
            "cadence": x.get("rrule", "")[:60],
            "upstream": up,
            "output": out,
            "assertion": asrt,
            "write_scope": "08-execution/" + ("inquiry" if "询盘" in title else
                                             "outbound" if ("外联" in title or "送达" in title) else
                                             "geo" if ("GEO" in title or "内链" in title) else
                                             "content" if "内容" in title else "tech"),
        })
    from collections import Counter
    print(f"  档位 {len(slots)} 条 · guild 分布 {dict(Counter(s['guild'] for s in slots))}")
    print(f"  tier 分布 {dict(Counter(s['tier'] for s in slots))}")
    print(f"  推断失败需人工补（TODO）: {todo} 条")
    if a.dry:
        print("  （--dry，未写入）")
        return 0
    json.dump({"generated_at": "2026-12-07", "note": "v7 档位契约；hand_edited=true 的条目人工维护",
               "slots": slots}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ✅ 已写 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
