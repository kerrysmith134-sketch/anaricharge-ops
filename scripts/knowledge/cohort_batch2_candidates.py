#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_batch2_candidates.py — 第二批队列候选筛选（规则写死在代码里）

## 规则来源
`knowledge/preregistration-2026-12-15.md` 五之四（2026-12-04 细化）：
1. 位次 4–15 · 28 天展示 ≥50 · 非品牌 · 不在第一批
2. **排除** top 查询为「问句型」（点击被 AI 概览吸走，改 title 测不出）
3. **排除** top 查询为「他方品牌/机构名」（用户找的是那个机构）

## 用法
  python3 scripts/knowledge/cohort_batch2_candidates.py            # 用最新 GSC 文件
  python3 scripts/knowledge/cohort_batch2_candidates.py --top 8
退出码：0；候选 <10 时打印「按预注册，候选 <10 则本批作废」
"""
import argparse, glob, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
sys.path.insert(0, os.path.join(WS, "scripts"))
import gsc_pull as gp  # noqa: E402

QSTART = ("how ", "what ", "why ", "when ", "which ", "who ", "is ", "are ", "does ", "can ")


# 我们的业务词汇：一条查询若**完全不含**这些词，很可能是在找某个具体机构/品牌
DOMAIN_WORDS = ("ev", "charg", "kw", "dc", "battery", "station", "cost", "price",
                "install", "power", "grid", "cpо", "cpo", "charger", "wallbox", "bess")


def kind(q):
    ql = q.lower()
    if "anari" in ql or "anariev" in ql or "安纳瑞" in ql:
        return "brand"
    if ql.startswith(QSTART) or ql.endswith("?") or re.search(r"\b(cost|price|vs|review|best)\b", ql):
        return "intent"
    if not any(w in ql for w in DOMAIN_WORDS):
        # 2026-12-05：`spklu dayagreen`、`sera saudi` 这类是他方运营商/监管机构名，
        # 用户找的是那个机构，改我们 title 无用 → 归为 suspect，需人工确认后再定。
        return "suspect"
    return "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--min-imp", type=int, default=50)
    ap.add_argument("--out", default="08-execution/dashboard/batch2-candidates.json")
    a = ap.parse_args()

    c = json.load(open(os.path.join(WS, "knowledge/cohorts/2026-12.json"), encoding="utf-8"))
    b1 = {p["url"] for p in c["pages"]}
    fs = [f for f in glob.glob(os.path.join(WS, "08-execution/daily/gsc-*.json"))
          if os.path.basename(f)[4:12].isdigit()]
    if not fs:
        print("  ❌ 找不到 GSC 文件"); return 1
    latest = max(fs, key=os.path.getmtime)
    d = json.load(open(latest, encoding="utf-8"))
    win = d.get("window") or {}
    print(f"  数据：{os.path.basename(latest)} · 窗口 {win.get('start')}~{win.get('end')}")

    # 规则 1：位次/展示/非品牌/不在第一批
    base = []
    for r in d.get("pages") or []:
        u = (r.get("page") or "").replace("https://www.anaricharge.com", "").replace("http://anaricharge.com", "")
        imp, pos, clk = r.get("impressions") or 0, r.get("position") or 99, r.get("clicks") or 0
        if u in b1 or imp < a.min_imp or not (4 <= pos <= 15):
            continue
        base.append({"url": u, "impressions": imp, "clicks": clk, "position": round(pos, 1)})
    print(f"  规则1（位次4-15 · 展示≥{a.min_imp} · 非第一批）：{len(base)} 个")

    # 拉 page+query 判 top 类型
    pages = [x["url"] for x in base]
    rows = gp.gsc(["page", "query"], win.get("start"), win.get("end"), row_limit=5000) if pages else []
    by = {}
    for r in rows:
        u = r["keys"][0].replace("https://www.anaricharge.com", "").replace("http://anaricharge.com", "")
        if u in pages:
    # 2026-12-06 修：这里曾存 (展示, 查询) 元组，导致 position 缺失被默认成 99 →
    # 所有页面都被判「无近位查询」（假结论）。必须存 position。
            by.setdefault(u, []).append({"impressions": r.get("impressions") or 0, "query": r["keys"][1], "position": r.get("position") or 99, "clicks": r.get("clicks") or 0})

    kept, dropped = [], []
    for x in base:
        allq = by.get(x["url"], [])
        # 兼容：by 里可能是 {"query","impressions","position","clicks"} 或旧格式元组
        norm = []
        for z in allq:
            if isinstance(z, dict):
                norm.append(z)
            else:
                norm.append({"impressions": z[0], "query": z[1], "position": 99, "clicks": 0})
        qs = sorted(norm, key=lambda z: -z["impressions"])[:3]
        if not qs:
            dropped.append((x, "无查询数据")); continue
        # 2026-12-06 新增规则 4：页面均位会被长尾拉高 → 必须有「位次≤20 且展示≥3」的查询才算有机会
        # ⚠️ 规则 4 只做「标注」不硬排除：2026-12-06 实测同一次拉取里 position 可能缺失，
        # 硬排除会把 21 个候选全部误杀（0 个通过）。**宁可在输出里标风险，不要造一道假闸。**
        near = [z for z in norm if (z["position"] or 99) <= 20 and z["impressions"] >= 3]
        # 规则 5：位次≤3 却 0 点击 → 疑似零点击吸收（标注，不硬排除）
        absorbed = [z for z in norm if (z["position"] or 99) <= 3 and z["impressions"] >= 5 and z["clicks"] == 0]
        k = kind(qs[0]["query"])
        if k == "brand":
            dropped.append((x, f"品牌/机构名：{qs[0]['query'][:40]}")); continue
        if k == "intent":
            dropped.append((x, f"问句型：{qs[0]['query'][:40]}")); continue
        if k == "suspect":
            dropped.append((x, f"疑似他方品牌/机构名：{qs[0]['query'][:40]}")); continue
        kept.append({**x, "top_query": qs[0]["query"], "q_kind": k,
                     "near_queries": len(near), "absorbed": len(absorbed)})
    kept.sort(key=lambda y: (-y["impressions"]))
    print(f"  规则2/3 排除后：保留 {len(kept)} · 排除 {len(dropped)}")
    for x in kept[:a.top]:
        print(f"   ✅ {x['impressions']:>4} 展示 · {x['clicks']} 点击 · pos {x['position']:>5} · "
              f"近位 {x['near_queries']} · 吸收 {x['absorbed']} · "
              f"{x['url'][:38]:<38} | {x['top_query'][:28]}")
    if dropped:
        print("  排除示例：")
        for x, why in dropped[:4]:
            print(f"   ✗ {x['url'][:44]:<44} {why}")
    os.makedirs(os.path.dirname(os.path.join(WS, a.out)), exist_ok=True)
    json.dump({"generated_at": win, "kept": kept, "dropped": [{"url": x["url"], "why": w} for x, w in dropped]},
              open(os.path.join(WS, a.out), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if len(kept) < 10:
        print(f"  ⚠️ 候选 {len(kept)} 个 <10 → 按预注册，本批作废，等下一批")
    print(f"\n  明细 → {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
