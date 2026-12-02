#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scorecard.py — skill 效能记分卡（目标 ③「持续迭代团队与 skill」的工具）

## 为什么需要
改了 30+ 个技能后，最大的风险是「改了什么、为什么改、有没有用」三件事散落在
卡片、CHANGELOG、LEDGER 三个地方。记分卡把它们合成一张表，让"下一轮该改哪个技能"
有依据，而不是凭感觉。

## 输出
按技能列出：卡片数 / 卡片来源分层 / 关联 KPI / 验证状态（pending 到 12-28）
并按"未验证 + 高影响"排序，给出下一轮优先级。

用法：
  python3 scripts/knowledge/scorecard.py
  python3 scripts/knowledge/scorecard.py --json
"""
import glob, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")


def main():
    cards = json.load(open(os.path.join(KB, "cards/2026-12.json"), encoding="utf-8"))["cards"]
    applied = json.load(open(os.path.join(KB, "applied.json"), encoding="utf-8"))
    ledger = [json.loads(l) for l in open(os.path.join(KB, "LEDGER.jsonl"), encoding="utf-8") if l.strip()]
    ver = (ledger[-1].get("verification") or "pending") if ledger else "pending"
    due = (ledger[-1].get("verification_due") or "2026-12-28") if ledger else "2026-12-15"

    by_skill = {}
    for c in cards:
        tg = c["skill_target"] if isinstance(c["skill_target"], list) else [c["skill_target"]]
        for s in tg:
            by_skill.setdefault(s, []).append(c)

    rows = []
    for key, ids in applied.items():
        name = key.split("/", 1)[1]
        cs = [c for c in cards if c["id"] in set(ids)]
        roles = {}
        metrics = set()
        for c in cs:
            roles[c["source"]["role"]] = roles.get(c["source"]["role"], 0) + 1
            if c.get("metric"):
                metrics.add(c["metric"])
        rows.append({"skill": name, "root": key.split("/")[0], "cards": len(ids),
                     "roles": roles, "metrics": sorted(metrics), "verification": ver})
    rows.sort(key=lambda r: (-r["cards"], r["skill"]))

    if "--json" in sys.argv:
        print(json.dumps({"verification": ver, "due": due, "skills": rows}, ensure_ascii=False, indent=1))
        return 0

    print(f"  skill 效能记分卡 · 验证状态 {ver}（到期 {due}）\n")
    print("  | 技能 | 层 | 卡数 | 分层构成 | 关联 KPI |")
    print("  |---|---|---|---|---|")
    for r in rows:
        comp = " ".join(f"{k[:4]}={v}" for k, v in sorted(r["roles"].items()))
        kpi = "、".join(r["metrics"])[:52] or "—"
        print(f"  | {r['skill'][:30]} | {r['root']} | {r['cards']} | {comp} | {kpi} |")

    # 下一轮优先级：卡少但 KPI 关键的技能（它们还没被充分武装）
    thin = [r for r in rows if r["cards"] <= 1]
    print(f"\n  下一轮优先补强的技能（≤1 张卡）：{len(thin)} 个")
    for r in thin[:10]:
        print(f"   - {r['skill']}（{r['root']}）")
    print("\n  注：verification=pending 表示这批改动**尚未被 KPI 证明有效**；12-28 后自动更新。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
