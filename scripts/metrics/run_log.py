#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_log.py — Agent 运行日志（Growth OS GROW-011）

计划要求：每次 Agent 执行至少留下 run_id / Agent / 任务目标 / 输入快照 /
使用工具 / 产出物 URI / 依据来源 / 风险与待确认项 / QA 结果 / 审批人 /
发布 URL / 7-14-30 天结果指标。

现实问题：12 个定时任务各自写各自的执行记录，**格式不统一、无法横向比较**，
"这个 Agent 上周到底做了什么、有没有用" 只能靠翻文件。

本脚本给一个统一的追加式日志（JSONL），并提供 CLI 让任意脚本/任务写一条。
不假装已经全自动接线——**接线是逐步的**，先让"写一条 run"这件事变便宜。

用法：
  python3 scripts/metrics/run_log.py append --agent R3-content --task "写 cost guide" \
      --output 08-execution/content/xxx.md --qa pass --note "过了事实门禁"
  python3 scripts/metrics/run_log.py list --days 7
  python3 scripts/metrics/run_log.py summary            # 按 Agent 聚合近 30 天
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import uuid

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG = os.path.join(WS, "08-execution", "run-log.jsonl")


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _auto_slot(agent):
    """没有显式 --slot 时，用 ops/slot-agent-map.json 反查排期 id（2026-12-09）。

    排期标题与 run log 的 agent 名没有稳定映射，靠标题猜会误报（实测 18 条误报）。
    映射表由排期提示词里的 --agent X 自动提取；未命中的返回空串（不猜）。
    """
    try:
        import json as _j, os as _os
        here = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
        fp = _os.path.join(here, "ops", "slot-agent-map.json")
        if not _os.path.exists(fp):
            return ""
        return (_j.load(open(fp, encoding="utf-8")).get("map") or {}).get(agent, "") or ""
    except Exception:  # noqa: BLE001
        return ""



def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_skill_file_evidence(names, root=None):
    """Hash exact runtime SKILL.md files; never substitute historical snapshots."""
    root = os.path.realpath(root or os.environ.get(
        "ANARI_SKILLS_ROOT", os.path.join(WS, ".agents", "skills")))
    evidence = []
    for name in sorted(set(x.strip() for x in names.split(",") if x.strip())):
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,100}", name):
            evidence.append({"name": name, "path": ".agents/skills/<invalid>/SKILL.md",
                             "file_status": "invalid_path", "sha256": None,
                             "usage_attestation": "caller_declared"})
            continue
        relative = os.path.join(name, "SKILL.md")
        path = os.path.realpath(os.path.join(root, relative))
        if os.path.commonpath([root, path]) != root or not os.path.isfile(path):
            evidence.append({"name": name, "path": ".agents/skills/" + relative.replace(os.sep, "/"),
                             "file_status": "not_verified", "sha256": None,
                             "usage_attestation": "caller_declared"})
            continue
        evidence.append({"name": name, "path": ".agents/skills/" + relative.replace(os.sep, "/"),
                         "file_status": "verified", "sha256": _sha256_file(path),
                         "usage_attestation": "caller_declared"})
    return evidence


def resolve_method_file_evidence(paths, root=None):
    """Hash only files beneath knowledge/methods; reject absolute/traversal paths."""
    root = os.path.realpath(root or os.path.join(WS, "knowledge", "methods"))
    evidence = []
    for raw in sorted(set(x.strip() for x in paths.split(",") if x.strip())):
        rel = raw.replace("\\", "/")
        prefix = "knowledge/methods/"
        if rel.startswith(prefix):
            rel = rel[len(prefix):]
        parts = rel.split("/")
        if rel.startswith("/") or any(part in ("", ".", "..") for part in parts) or not rel.endswith(".md"):
            evidence.append({"path": raw, "file_status": "invalid_path", "sha256": None,
                             "usage_attestation": "caller_declared"})
            continue
        path = os.path.realpath(os.path.join(root, *parts))
        if os.path.commonpath([root, path]) != root or not os.path.isfile(path):
            evidence.append({"path": prefix + rel, "file_status": "not_verified", "sha256": None,
                             "usage_attestation": "caller_declared"})
            continue
        evidence.append({"path": prefix + rel, "file_status": "verified",
                         "sha256": _sha256_file(path), "usage_attestation": "caller_declared"})
    return evidence


def append(a):
    rec = {
        "run_id": a.run_id or uuid.uuid4().hex[:12],
        "at": now(),
        "agent": a.agent,
        "task": a.task,
        "inputs": a.inputs or "",
        "outputs": a.output or "",
        "sources": a.sources or "",
        "risks": a.risks or "",
        "qa": a.qa,
        "approved_by": a.approved_by or "",
        "published_url": a.published or "",
        "review_due": a.review_due or "",
        "note": a.note or "",
        "slot_id": getattr(a, "slot", "") or _auto_slot(a.agent),
        # 2026-12-15：学习机制采用度 —— 本次工作引用了哪些 knowledge 卡片 id
        "cards_cited": [x.strip() for x in (getattr(a, "cards", "") or "").split(",") if x.strip()],
        "skill_file_evidence": resolve_skill_file_evidence(getattr(a, "skills", "") or ""),
        "method_file_evidence": resolve_method_file_evidence(getattr(a, "methods", "") or ""),
    }
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"logged {rec['run_id']} · {rec['agent']} · qa={rec['qa']} → {LOG}")


def load():
    if not os.path.exists(LOG):
        return []
    out = []
    with open(LOG, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


def cmd_list(a):
    cutoff = (dt.datetime.now().astimezone() - dt.timedelta(days=a.days)).isoformat()
    rows = [r for r in load() if r.get("at", "") >= cutoff]
    if not rows:
        print(f"近 {a.days} 天没有 run 记录。")
        return 0
    print(f"{'at':<20} {'agent':<18} {'qa':<6} task")
    for r in rows[-a.limit:]:
        print(f"{r['at'][:19]:<20} {r['agent'][:18]:<18} {r.get('qa',''):<6} {r.get('task','')[:56]}")
    print(f"\n共 {len(rows)} 条")
    return 0


def cmd_summary(a):
    cutoff = (dt.datetime.now().astimezone() - dt.timedelta(days=a.days)).isoformat()
    rows = [r for r in load() if r.get("at", "") >= cutoff]
    if not rows:
        print(f"近 {a.days} 天没有 run 记录 → Agent 产出无法横向比较。")
        return 0
    agg = {}
    for r in rows:
        k = r["agent"]
        d = agg.setdefault(k, {"runs": 0, "pass": 0, "fail": 0, "skipped": 0, "unknown": 0, "outputs": 0})
        d["runs"] += 1
        qa = r.get("qa")
        # "skipped" is an intentional non-execution state, not a QA failure.
        # Missing or unrecognised legacy values remain unknown rather than being
        # silently counted as failures.
        bucket = qa if qa in ("pass", "fail", "skipped", "unknown") else "unknown"
        d[bucket] += 1
        if r.get("outputs"):
            d["outputs"] += 1
    print(f"{'agent':<20} {'runs':>5} {'pass':>5} {'fail':>5} {'skipped':>7} {'unknown':>8} {'有产出':>7}")
    for k, v in sorted(agg.items(), key=lambda kv: -kv[1]["runs"]):
        print(f"{k[:20]:<20} {v['runs']:>5} {v['pass']:>5} {v['fail']:>5} {v['skipped']:>7} {v['unknown']:>8} {v['outputs']:>7}")
    print("\nunknown = QA 缺失/无法识别，或从产物反推但没有 QA 结果；不假装知道")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("append")
    p.add_argument("--agent", required=True)
    p.add_argument("--task", required=True)
    p.add_argument("--inputs", default="")
    p.add_argument("--output", default="")
    p.add_argument("--sources", default="")
    p.add_argument("--risks", default="")
    p.add_argument("--qa", default="pass", choices=["pass", "fail", "skipped"])
    p.add_argument("--approved-by", default="")
    p.add_argument("--published", default="")
    p.add_argument("--review-due", default="")
    p.add_argument("--note", default="")
    p.add_argument("--run-id", default="")
    # 2026-12-09：记录排期 id，解决「排期标题 ↔ run log 无映射」导致沉默/健康判定不可靠的问题
    p.add_argument("--slot", default="")
    p.add_argument("--cards", default="", help="本次用到的 knowledge 卡片 id（逗号分隔）")
    p.add_argument("--skills", default="", help="本次声明使用的 runtime skill 名称（逗号分隔；读取 .agents/skills/*/SKILL.md 并记录 SHA-256）")
    p.add_argument("--methods", default="", help="本次声明使用的 knowledge/methods/*.md 文件名（逗号分隔；记录 SHA-256）")
    p = sub.add_parser("list"); p.add_argument("--days", type=int, default=7); p.add_argument("--limit", type=int, default=40)
    p = sub.add_parser("summary"); p.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    return {"append": append, "list": cmd_list, "summary": cmd_summary}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
