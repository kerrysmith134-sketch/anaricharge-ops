#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cycle.py — 月度学习循环编排（第七步：闭环与台账）

一次循环 = 摄取 → 校验 → 提案 →（人工批准后）应用 → 14 天后验证

本脚本负责：
 1) 跑 ingest（可指定领域）
 2) 校验当月卡片库
 3) 生成提案（不应用）
 4) 写 LEDGER.jsonl 一行，记录本轮事实（抓了几篇/几张卡/几个提案）
 5) 打印本次循环的"待人工动作"

用法：
  python3 scripts/knowledge/cycle.py --month 2026-12 --domains seo_geo,link_building
  python3 scripts/knowledge/cycle.py --verify        # 14 天验证读取（列出待验证项）
"""
import argparse, datetime as dt, json, os, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
LEDGER = os.path.join(KB, "LEDGER.jsonl")


def run(args, limit=900):
    try:
        r = subprocess.run(args, cwd=WS, capture_output=True, text=True, timeout=limit)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 99, str(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default=dt.date.today().strftime("%Y-%m"))
    ap.add_argument("--domains", default="")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()

    if a.verify:
        if not os.path.exists(LEDGER):
            print("  无 LEDGER，尚未跑过循环"); return 0
        rows = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
        # 2026-12-06 修：applied_skills 实际写在 steps 里（顶层多为空 → 一直显示 0）；
        # 且「没应用任何 skill」的循环没有可验证对象，不应计入待验证。
        def _applied(r):
            return r.get("applied_skills") or (r.get("steps") or {}).get("applied_skills", 0) or 0

        pend_all = [r for r in rows if r.get("verification") == "pending"]
        pend = [r for r in pend_all if _applied(r) > 0]
        skipped = len(pend_all) - len(pend)
        print(f"  循环 {len(rows)} 次 · 待验证 {len(pend)} 次"
              + (f"（另有 {skipped} 次未应用 skill，无需验证）" if skipped else ""))
        for r in pend:
            # 2026-12-02 修：技能"验证"要等站点实验出结果（队列判定日），
            # 不能按"应用日+14 天"（原 12-15 就提示到期），而判定在 12-28。
            due = (dt.date.fromisoformat(r["date"]) + dt.timedelta(days=14)).isoformat()
            try:
                _c = json.load(open(os.path.join(KB, "cohorts/2026-12.json"), encoding="utf-8"))
                _v = (_c.get("verdict_schedule") or {}).get("verdict_14d")
                if _v and _v > due:
                    due = _v
            except Exception:
                pass
            print(f"   {r['date']} · 应用 {_applied(r)} 个 skill · 验证到期 {due}")
        return 0

    rec = {"date": dt.date.today().isoformat(), "month": a.month, "steps": {}}
    # 先拍 KPI 基线：没有基线，14 天后的"改善"无法证明
    code_b, out_b = run(["python3", "scripts/knowledge/baseline.py"], limit=600)
    rec["steps"]["baseline_ok"] = (code_b == 0)
    print(f"  基线快照：{'已存' if code_b == 0 else '失败'}（knowledge/baselines/）")
    domains = [d for d in a.domains.split(",") if d] or ["seo_geo"]
    total_ok = 0
    for d in domains:
        code, out = run(["python3", "scripts/knowledge/ingest.py", "--domain", d])
        ok = [l for l in out.splitlines() if l.strip().startswith("ok ")]
        total_ok += len(ok)
        print(f"  ingest[{d}] 入库 {len(ok)} 篇（exit {code}）")
    rec["steps"]["ingest_pages"] = total_ok
    # 2026-12-04：把本轮摄取域写进台账。原台账没有 domains 字段，
    # 而月度轮换规则要求「用 LEDGER 里上次的 domains 判断下月做哪个」——字段不存在则该规则无法执行。
    rec["domains"] = domains
    # 2026-12-03：摄取质量守卫——抓回来的多是索引页时，蒸馏一无所获，
    # 旧流程会为凑卡硬造卡（本周清掉的 24 张来源错标卡即此来源）。
    try:
        _q = json.loads(run(["python3", "scripts/knowledge/distill_queue.py", "--json"])[1])
        _pend = len(_q.get("pending") or [])
        _all = _q.get("total") or 0
        if _all and _pend == 0:
            print(f"  ⚠️ 摄取质量差：{_all} 个来源 md，**可蒸馏待办 0**（多半全是索引页）"
                  f" → 本轮不应写卡；先把 sources.json 里的首页 URL 换成具体文章")
            rec["steps"]["ingest_quality"] = "poor(no-distillable)"
        else:
            rec["steps"]["ingest_quality"] = f"ok(distillable={_pend})"
    except Exception as _e:
        rec["steps"]["ingest_quality"] = f"unknown({str(_e)[:40]})"

    cards_path = os.path.join(KB, "cards", f"{a.month}.json")
    os.environ["CARDS_ENFORCE_LAYERS"] = "1"   # 完整卡库校验时强制分层规则
    code, out = run(["python3", "scripts/knowledge/cards.py", "validate", cards_path, "--merged-layers"])
    rec["steps"]["cards_valid"] = (code == 0)
    rec["steps"]["cards"] = len(json.load(open(cards_path, encoding="utf-8")).get("cards", [])) if os.path.exists(cards_path) else 0
    print(f"  cards 校验：{'通过' if code == 0 else '失败'}（{rec['steps']['cards']} 张）")

    # 以卡片库为准重建技能索引（幂等），避免格式变化导致台账漂移
    code_rb, out_rb = run(["python3", "scripts/knowledge/rebuild_sections.py"])
    rec["steps"]["rebuild"] = (code_rb == 0)
    print(f"  技能索引重建：{'完成' if code_rb == 0 else '失败'}")

    code, out = run(["python3", "scripts/knowledge/propose.py", "--month", a.month])
    rec["steps"]["proposals"] = len([l for l in out.splitlines() if "✅ 提案" in l])
    print(f"  提案生成：{rec['steps']['proposals']} 个（未应用）")

    # 知识时效审计：>24 个月（foundational >60）的卡需要复核才能继续指导动作
    code_fr, out_fr = run(["python3", "scripts/knowledge/freshness.py"])
    rec["steps"]["freshness_ok"] = (code_fr == 0)
    _line = [l for l in out_fr.splitlines() if ("年龄" in l and "复核" not in l)]
    print(f"  时效审计：{_line[0].strip() if _line else '完成'}")

    # 故障注入自检：确认护栏真能抓到坏输入
    code_st, out_st = run(["python3", "scripts/knowledge/selftest.py"])
    rec["steps"]["selftest_ok"] = (code_st == 0)
    print(f"  护栏自检：{'通过' if code_st == 0 else '失败'}")

    # 旧信念冲突扫描：技能里是否还在教已被推翻的做法
    code_cf, out_cf = run(["python3", "scripts/knowledge/conflict_scan.py"])
    rec["steps"]["conflict_ok"] = (code_cf == 0)
    print(f"  旧信念冲突扫描：{'通过' if code_cf == 0 else '有冲突'}")

    # 收尾审计：七项一致性（卡片/域/方法论/技能/双写/台账/书本）
    code_au, out_au = run(["python3", "scripts/knowledge/audit.py"])
    rec["steps"]["audit_ok"] = (code_au == 0)
    print(f"  收尾审计：{'通过' if code_au == 0 else '失败'}")
    if code_au != 0:
        print(out_au[-800:])

    rec["verification"] = "pending"
    rec["next_actions"] = [
        "人工审阅 knowledge/proposals/<日期>/ 下的提案",
        "批准后：python3 scripts/knowledge/propose.py --apply knowledge/proposals/<日期>",
        "14 天后：python3 scripts/knowledge/cycle.py --verify + growth_trend.py 对比",
        f"无改善 → 删除 SKILL.md 中“{a.month} 知识更新”章节回滚",
    ]
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"\n  ✅ 已记台账 {os.path.relpath(LEDGER, WS)}")
    print("  待人工动作：审提案 → --apply → 14 天后验证")
    return 0


if __name__ == "__main__":
    sys.exit(main())
