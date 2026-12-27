#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""execution_audit.py — 「技能有没有被执行」的证据统计（验证结果的前置条件）

## 为什么这个比 KPI 更先要看
12-28 的验证若只看 GSC 点击，会出现两种完全不同的解释：
  A. 技能升级无效
  B. 技能升级了，但**根本没人按新方法做事**
两者都表现为"点击没涨"，但结论与下一步动作完全相反。

而且技能影响的是"我们怎么做内容/投放/外链"，这些动作到 GSC 点击通常有 1–3 个月滞后，
14 天窗口本来就偏短。所以验证必须同时回答：**这 14 天里，按新方法做了多少件事？**

## 判定口径
统计基线日之后的执行证据：
- 产物里引用了具体卡片 id（如 `ai_summary_click_collapse`）的条数
- 产物里引用了方法论文件（`knowledge/methods/*.md`）的条数
- run_log 里与本次技能相关的任务条数（按 agent/关键词）

用法：
  python3 scripts/knowledge/execution_audit.py
  python3 scripts/knowledge/execution_audit.py --json
"""
import glob, json, os, re, sys

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from workspace_config import resolve_workspace  # noqa: E402

WS = str(resolve_workspace())
KB = os.path.join(WS, "knowledge")
RUN_LOG = os.path.join(WS, "08-execution/run-log.jsonl")


def baseline_date():
    d = sorted(os.listdir(os.path.join(KB, "baselines")))
    return d[0].replace(".json", "") if d else "2026-12-01"


def cohort_evidence():
    """站点层面的执行证据：队列补丁是否已落到站点文件里（比"有没有写报告"更硬）"""
    import glob as _g
    cohort_files = _g.glob(os.path.join(KB, "cohorts/*.json"))
    done, total = [], 0
    site = os.path.join(WS, "06-site/anari-new-site/site")
    for cf in cohort_files:
        try:
            c = json.load(open(cf, encoding="utf-8"))
        except Exception:
            continue
        for page in c.get("pages", []):
            # 2026-12-04：排除页不计入「应执行」，否则分母永远是 14
            if page.get("excluded"):
                continue
            patch = page.get("patch") or {}
            if not patch:
                continue
            total += 1
            f = os.path.join(site, patch.get("file", ""))
            if not os.path.exists(f):
                continue
            body = open(f, encoding="utf-8", errors="ignore").read()
            nt = patch.get("new_title", "")
            if nt and nt.replace("&amp;", "&") in body.replace("&amp;", "&"):
                done.append(page.get("url"))
    return {"cohort_pages": total, "executed_pages": done}


def main():
    bdate = baseline_date()
    cards = {c["id"] for c in json.load(open(os.path.join(KB, "cards/2026-12.json"), encoding="utf-8"))["cards"]}
    methods = [os.path.relpath(p, WS) for p in glob.glob(os.path.join(KB, "methods/*.md"))
               if not p.endswith("_LAYERS.md")]

    card_hits, method_hits, files = [], [], []
    # 排除知识机制自身的产物（那是"写机制"，不是"按机制做事"）
    EXCLUDE = ("08-execution/knowledge/", "knowledge/reports/", "knowledge/proposals/")
    for root, _, fs in os.walk(os.path.join(WS, "08-execution")):
        for f in fs:
            if not (f.endswith(".md") or f.endswith(".json")):
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, WS)
            if any(rel.startswith(x) for x in EXCLUDE):
                continue
            try:
                t = open(p, encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            ids = [c for c in cards if c in t]
            ms = [m for m in methods if m in t]   # 完整相对路径匹配
            if ids or ms:
                files.append(os.path.relpath(p, WS))
                card_hits += ids
                method_hits += ms

    run_log_status = "present" if os.path.isfile(RUN_LOG) else "missing"
    runs = 0 if run_log_status == "present" else None
    if run_log_status == "present":
        with open(RUN_LOG, encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if (r.get("at") or "")[:10] >= bdate:
                    task = str(r.get("task") or "")
                    if "知识循环" in task or "knowledge" in task.lower():
                        continue          # 机制自建不算业务执行
                    runs += 1

    ce = cohort_evidence()
    rec = {"baseline_date": bdate,
           "cohort_executed": len(ce["executed_pages"]), "cohort_total": ce["cohort_pages"],
           "executed_files": len(files),
           "card_id_references": len(set(card_hits)), "method_references": len(set(method_hits)),
           "run_log_status": run_log_status,
           "run_log_since_baseline": runs,
           "verdict_hint": ("队列已执行" if len(ce["executed_pages"]) >= ce["cohort_pages"] > 0
                            else "队列未执行" if not ce["executed_pages"]
                            else f"队列部分执行({len(ce['executed_pages'])}/{ce['cohort_pages']})"),
           "other_evidence": (len(set(card_hits)) + len(set(method_hits)) + (runs or 0)) > 0}
    if "--json" in sys.argv:
        print(json.dumps(rec, ensure_ascii=False, indent=1))
        return 0
    print(f"  执行证据（基线 {bdate} 之后）")
    print(f"  引用具体卡片的产物：{len(files)} 个文件 · 涉及 {len(set(card_hits))} 张卡")
    print(f"  引用方法论的产物：{len(set(method_hits))} 个方法论 / {len(set(files))} 个文件")
    print(f"  队列补丁已落地：{len(ce['executed_pages'])}/{ce['cohort_pages']} 页")
    if run_log_status == "present":
        print(f"  run log 新增条数：{runs}")
    else:
        print("  run log：UNKNOWN（文件缺失，不按 0 条处理）")
    print(f"  判读：{rec['verdict_hint']}")
    if rec["verdict_hint"] == "队列未执行":
        print("  ⚠️ 队列补丁 0 页落地 → **12-28 不出 PASS/FAIL**；先查 12-13 是否真跑过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
