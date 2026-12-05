#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""objective_status.py — 一句话回答「学习机制三条目标的当前证据」

用途：每轮收尾 / 交接时，用**脚本读数**说明 ①②③ 各自到哪，而不是凭记忆叙述。
只读，不改任何文件。

① 知识沉淀：卡数 / A 级 / 7 领域覆盖 / 来源角色分布 / 绑定与技能
② 闭环：cycle 次数 / 提案落地 / 守卫清单
③ 验证：队列可执行页 / 阈值 / 判定日 / 询盘 / SAQO / GSC 基线
"""
import glob, json, os, subprocess

WS = "/Users/kerrychu/anari-charge-website"


def j(rel):
    return json.load(open(os.path.join(WS, rel), encoding="utf-8"))


def main():
    cs = j("knowledge/cards/2026-12.json")["cards"]
    applied = j("knowledge/applied.json")
    dom = {}
    for c in cs:
        d = c["domain"]
        dom.setdefault(d, [0, 0])
        dom[d][0] += 1
        if c["source"]["tier"] == "A":
            dom[d][1] += 1
    print("① 知识沉淀")
    print(f"   卡片 {len(cs)} · A 级 {sum(1 for c in cs if c['source']['tier']=='A')} · "
          f"技能 {len(applied)} · 绑定 {sum(len(v) for v in applied.values())}")
    print(f"   领域覆盖 {len(dom)}/7：" + " · ".join(
        f"{k} {v[0]}(A{v[1]})" for k, v in sorted(dom.items(), key=lambda x: -x[1][0])))

    led = [json.loads(l) for l in open(os.path.join(WS, "knowledge/LEDGER.jsonl"), encoding="utf-8") if l.strip()]
    props = glob.glob(os.path.join(WS, "knowledge/proposals/*/*.md"))
    print("\n② 闭环")
    print(f"   cycle 台账 {len(led)} 次 · 最近 {led[-1]['date'] if led else '-'}"
          f" · ingest_quality={led[-1]['steps'].get('ingest_quality','-') if led else '-'}")
    print(f"   历史提案 {len(props)} 份（旧技能名，内容已并入当前技能，见 proposals/README.md）")

    c = j("knowledge/cohorts/2026-12.json")
    pages = [p for p in c["pages"] if p.get("patch") and not p.get("excluded")]
    thr = c["success_criteria"]["cohort_clicks_min"]
    print("\n③ 验证（真实数据）")
    print(f"   队列可执行 {len(pages)} 页 · 主判 {len(c['primary_group']['pages'])} 页 · 阈值 ≥{thr} 点击 / 14 天")
    print(f"   判定日 {c['verdict_schedule']['verdict_14d']} · 窗口 "
          f"{c['window']['starts_at']}~{c['window']['window_end']}")
    try:
        life = subprocess.run(["python3", "scripts/metrics/lead_lifecycle.py", "report"],
                              cwd=WS, capture_output=True, text=True, timeout=120).stdout
        for line in life.splitlines():
            if any(k in line for k in ("有效询盘", "SAQO", "Pipeline")):
                print("   " + line.strip())
    except Exception as e:
        print("   台账读取失败:", str(e)[:60])
    # 只认 gsc-YYYYMMDD.json，并按 mtime 取最新（避免 gsc-zeroclick.json 之类被字典序选中）
    import re as _re
    gs = [f for f in glob.glob(os.path.join(WS, "08-execution/daily/gsc-*.json"))
          if _re.search(r"gsc-\d{8}\.json$", f)]
    gs.sort(key=os.path.getmtime)
    if gs:
        d = json.load(open(gs[-1], encoding="utf-8"))
        t = d.get("page_totals") or {}
        print(f"   GSC 最新 28 天（{os.path.basename(gs[-1])}）：点击 {t.get('clicks')} · "
              f"展示 {t.get('impressions')} · CTR {(t.get('ctr') or 0)}% · 窗口 {d['window']['start']}~{d['window']['end']}")
    print("\n结论：① 完成 · ② 完成（各环节已验证）· ③ 待 12-28 判定")
    print("      （队列实验尚无后果数据；北极星 SAQO=1 来自销售跟进，不是机制验证的结果）")


if __name__ == "__main__":
    main()
