#!/usr/bin/env python3
"""workflow_run.py — 借 overads 模型的最小实现：声明式 recurring workflow + 审批队列。

设计对应关系：
  overads「describe a job once → runs on schedule」→ ops/workflows.json（声明式）
  overads「waits for your yes」→ ops/approval-queue/*.json（drafts only，绝不直接外发）
  overads「guards」→ 每个 workflow 的 guards 字段 + 本脚本只执行只读步骤

用法：
  python3 scripts/ops/workflow_run.py list
  python3 scripts/ops/workflow_run.py run-due            # 跑今天到期的 workflow，产出进审批队列
  python3 scripts/ops/workflow_run.py queue              # 看审批队列
  python3 scripts/ops/workflow_run.py approve <id>       # 人工放行（只标记，不代发；执行仍需用户/子代理）
  python3 scripts/ops/workflow_run.py reject <id> --reason "..."

铁律：本脚本永不外发（不发帖/不发信/不改线上），只读+写本地队列。
"""
import argparse
import json
import os
import subprocess
import sys
import datetime as dt

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WF = os.path.join(WS, "ops", "workflows.json")
QDIR = os.path.join(WS, "ops", "approval-queue")
DOW = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def load():
    return json.load(open(WF, encoding="utf-8"))


def due(wf, today):
    cad = [c.strip() for c in (wf.get("cadence") or "").split(",")]
    return "daily" in cad or DOW[today.weekday()] in cad


def workflow_status(results, approval):
    """A workflow is done only when every step succeeded."""
    if any(not result.get("ok") for result in results):
        return "failed"
    return "pending_approval" if approval == "requires_user" else "auto_done"


def run_step(step):
    cmd = step.get("run", "")
    if not cmd:
        return {"ok": False, "error": "empty step"}
    try:
        r = subprocess.run(cmd, shell=True, cwd=WS, capture_output=True, text=True, timeout=600)
        return {"ok": r.returncode == 0, "code": r.returncode,
                "tail": (r.stdout or r.stderr or "").strip().splitlines()[-3:]}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:200]}


def cmd_list(wf):
    print("工作流清单：")
    for w in wf["workflows"]:
        print("  %-22s cadence=%-12s approval=%-22s %s" % (w["id"], w.get("cadence"), w.get("approval"), w.get("name")))


def cmd_run_due(wf):
    today = dt.date.today()
    os.makedirs(QDIR, exist_ok=True)
    ran = []
    for w in wf["workflows"]:
        if not due(w, today):
            continue
        results = [run_step(s) for s in w.get("steps", [])]
        ok = all(r.get("ok") for r in results) if results else True
        item = {"id": "%s-%s" % (w["id"], today.isoformat()), "workflow": w["id"], "name": w.get("name"),
                "created": today.isoformat(), "status": workflow_status(results, w.get("approval")),
                "approval": w.get("approval"), "steps": results,
                "produces": resolve_produces(w.get("produces"), today), "guards": w.get("guards", [])}
        path = os.path.join(QDIR, item["id"] + ".json")
        json.dump(item, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ran.append((item["id"], ok, item["status"]))
    if not ran:
        print("今天没有到期的工作流。")
        return
    print("今日到期工作流：")
    for i, ok, st in ran:
        print("  %-34s steps_ok=%s → %s" % (i, ok, st))
    print("\n审批队列：python3 scripts/ops/workflow_run.py queue")


def cmd_queue(_wf):
    if not os.path.isdir(QDIR):
        print("队列为空。")
        return
    items = []
    for f in sorted(os.listdir(QDIR)):
        if not f.endswith(".json"):
            continue
        d = json.load(open(os.path.join(QDIR, f), encoding="utf-8"))
        if d.get("status") == "pending_approval":
            items.append(d)
    failed = []
    for f in sorted(os.listdir(QDIR)):
        if not f.endswith(".json"):
            continue
        d = json.load(open(os.path.join(QDIR, f), encoding="utf-8"))
        if d.get("status") == "failed":
            failed.append(d)
    if not items:
        print("待审批：0")
        print("失败工作流：%d" % len(failed))
        for d in failed:
            print("  %s | %s | steps=%s" % (d.get("id"), d.get("name"), d.get("steps")))
        return
    print("待审批 %d 项：" % len(items))
    for d in items:
        print("  %s | %s | produces=%s" % (d["id"], d["name"], (d.get("produces") or {}).get("file")))
    print("失败工作流：%d" % len(failed))
    for d in failed:
        print("  %s | %s | steps=%s" % (d.get("id"), d.get("name"), d.get("steps")))


def resolve_produces(prod, today):
    """把 produces.file 里的 <date> / 通配替换成真实路径（approve 时守卫要用）。"""
    if not prod:
        return prod
    f = (prod.get("file") or "").replace("<date>", today.isoformat())
    prod = dict(prod); prod["file"] = f
    return prod


def signals():
    """触发式 workflow 的信号源：board-history 最新快照 + 最新 north-star json。"""
    sig = {}
    try:
        lines = [l for l in open(os.path.join(WS, "ops", "board-history.jsonl"), encoding="utf-8") if l.strip()]
        if lines:
            sig.update(json.loads(lines[-1]))
    except Exception:
        pass
    try:
        import glob
        ns = sorted(glob.glob(os.path.join(WS, "08-execution/dashboard/north-star-*.json")))[-1]
        d = json.load(open(ns, encoding="utf-8"))
        sec = d.get("sections") or {}
        sig["indexed_pct"] = (sec.get("indexing") or {}).get("indexed_pct")
        sig["inquiries"] = (sec.get("inquiries_d1") or {}).get("total")
        sig["referring_domains"] = (sec.get("referring_domains") or {}).get("domains")
    except Exception:
        pass
    try:
        import subprocess as sp
        out = sp.run([sys.executable, os.path.join(WS, "scripts/metrics/outreach_actions.py")],
                     capture_output=True, text=True, timeout=120).stdout
        import re as _re
        m = _re.search(r"总(?:计|数)[^\d]*(\d+)", out)
        if m:
            sig["outreach_actions"] = int(m.group(1))
    except Exception:
        pass
    return sig


def eval_trigger(expr, sig):
    """支持形如 'outreach_actions < 40' / 'indexed_pct < 92' 的单条件；返回 True/False/None(不可判)。"""
    import re as _re
    m = _re.match(r"\s*([a-z_]+)\s*(<=|>=|<|>|==)\s*([\d\.]+)\s*$", expr or "")
    if not m:
        return None
    k, op, v = m.group(1), m.group(2), float(m.group(3))
    cur = sig.get(k)
    if cur is None:
        return None
    cur = float(cur)
    return {"<": cur < v, "<=": cur <= v, ">": cur > v, ">=": cur >= v, "==": cur == v}[op]


def _guard_file(relpath):
    """草稿守卫：approve 前跑 draft_guard，违规即拒绝放行。"""
    if not relpath or not os.path.exists(os.path.join(WS, relpath)):
        return True, "no_file"
    import subprocess as sp
    r = sp.run([sys.executable, os.path.join(WS, "scripts/outbound/draft_guard.py"), relpath],
               capture_output=True, text=True, timeout=120)
    return r.returncode == 0, (r.stdout or "")[-600:]


def cmd_run_triggered(wf):
    sig = signals()
    print("信号：", {k: sig.get(k) for k in ("outreach_actions", "indexed_pct", "inquiries", "referring_domains")})
    today = dt.date.today()
    os.makedirs(QDIR, exist_ok=True)
    ran = []
    for w in wf["workflows"]:
        tr = w.get("trigger")
        if not tr or tr == "always":
            continue
        ok = eval_trigger(tr, sig)
        if not ok:
            print("  %-24s trigger=%-28s → %s" % (w["id"], tr, "false" if ok is False else "不可判/跳过"))
            continue
        results = [run_step(step) for step in w.get("steps", [])]
        item = {"id": "%s-%s" % (w["id"], today.isoformat()), "workflow": w["id"], "name": w.get("name"),
                "created": today.isoformat(), "trigger": tr, "trigger_value": sig.get(tr.split()[0]),
                "status": "pending_approval" if w.get("approval") == "requires_user" else "auto_done",
                "approval": w.get("approval"), "steps": results,
                "produces": resolve_produces(w.get("produces"), today), "guards": w.get("guards", [])}
        json.dump(item, open(os.path.join(QDIR, item["id"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ran.append((item["id"], item["status"]))
    print("触发式跑了 %d 个：%s" % (len(ran), ran))


def _set(id_, status, reason=""):
    path = os.path.join(QDIR, id_ + ".json")
    if not os.path.exists(path):
        raise SystemExit("没有这个队列项：%s" % id_)
    d = json.load(open(path, encoding="utf-8"))
    d["status"] = status
    d["decided_at"] = dt.datetime.now().isoformat(timespec="seconds")
    if reason:
        d["reason"] = reason
    json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%s → %s" % (id_, status))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "run-due", "run", "run-triggered", "queue", "approve", "reject"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--reason", default="")
    a = ap.parse_args()
    wf = load()
    if a.cmd == "list":
        cmd_list(wf)
    elif a.cmd == "run-due":
        cmd_run_due(wf)
    elif a.cmd == "run-triggered":
        cmd_run_triggered(wf)
    elif a.cmd == "run":
        w = next((x for x in wf["workflows"] if x["id"] == a.arg), None)
        if not w:
            raise SystemExit("未知工作流：%s" % a.arg)
        today = dt.date.today()
        os.makedirs(QDIR, exist_ok=True)
        results = [run_step(s) for s in w.get("steps", [])]
        status = workflow_status(results, w.get("approval"))
        item = {"id": "%s-%s" % (w["id"], today.isoformat()), "workflow": w["id"], "name": w.get("name"),
                "created": today.isoformat(), "status": status,
                "approval": w.get("approval"), "steps": results, "produces": resolve_produces(w.get("produces"), today), "guards": w.get("guards", [])}
        json.dump(item, open(os.path.join(QDIR, item["id"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("已运行 %s → %s（队列项 %s）" % (w["id"], item["status"], item["id"]))
    elif a.cmd == "queue":
        cmd_queue(wf)
    elif a.cmd == "approve":
        path = os.path.join(QDIR, a.arg + ".json")
        if not os.path.exists(path):
            raise SystemExit("没有这个队列项：%s" % a.arg)
        d = json.load(open(path, encoding="utf-8"))
        prod = (d.get("produces") or {}).get("file") or ""
        ok, out = _guard_file(prod)
        if not ok:
            d["status"] = "blocked_guard"
            d["guard_output"] = out
            json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("❌ 草稿守卫未通过 → blocked_guard（不执行）")
            print(out)
            raise SystemExit(1)
        _set(a.arg, "approved")
    else:
        _set(a.arg, "rejected", a.reason)


if __name__ == "__main__":
    main()
