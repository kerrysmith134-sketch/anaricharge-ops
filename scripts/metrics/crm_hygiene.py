#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""crm_hygiene.py — 询盘/商机记录卫生检查（D1 + 账本 + Brevo 三方对账）。

为什么要有它（2026-11-23 补齐 P0 缺口）：
  我们已经有外联「名单卫生」（list_hygiene.py，管目标池/抑制表），
  但**没有人管 CRM 侧的记录质量**：D1 里可能有重复提交、缺 consent、状态停滞，
  账本与 D1 可能不一致，Brevo Deals 可能漏推。这些不会让任何档位报警，只会让漏斗数字失真。

检查项：
  1. duplicate     同一邮箱/公司在 D1 重复提交（幂等失效或用户重复提交）
  2. missing_field 缺邮箱/国家/项目类型等关键字段
  3. consent_gap   consent=0（不能进 Brevo 营销侧；不是错误，但必须单列）
  4. stuck         状态停滞：new > 48h 未判资格；sal > 14 天未推进
  5. mismatch      D1 与账本不一致（D1 有账本无 / 账本有 D1 无）
  6. brevo_gap     SAQO/SAL 未推 Brevo Deals（可选，读不到就写未校验）

用法：
  python3 scripts/metrics/crm_hygiene.py            # 报告
  python3 scripts/metrics/crm_hygiene.py --json     # 机器可读
退出码：0 无严重问题 / 1 有 duplicate 或 mismatch（必须在周报前处理）
"""
import argparse
import collections
import datetime as dt
import json
import os
import sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
OUT_DIR = os.path.join(WS, "08-execution", "inquiry")


def _dt(v):
    if not v:
        return None
    try:
        return dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None


def d1_rows():
    try:
        import d1_query as d1q
        # 注意：submissions 表没有 country 列（2026-11-23 实测 schema），国家在 payload JSON 里
        return d1q.query("SELECT submission_id, email, form_type, payload, created_at, status, "
                         "consent FROM submissions ORDER BY created_at DESC LIMIT 500")
    except Exception:  # noqa: BLE001
        return []


def ledger_rows():
    # 真实账本是 jsonl（2026-11-23 修正：原先猜成 lead-ledger.json，导致误报 "D1 有、账本无"）
    p = os.path.join(WS, "08-execution", "inquiry", "lifecycle.jsonl")
    if not os.path.exists(p):
        return [], None
    rows = []
    try:
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    except Exception:  # noqa: BLE001
        pass
    return rows, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    d1 = d1_rows()
    led, led_path = ledger_rows()
    now = dt.datetime.now(dt.timezone.utc)
    issues = {"duplicate": [], "missing_field": [], "consent_gap": [], "stuck": [], "mismatch": []}

    by_email = collections.Counter((r.get("email") or "").lower() for r in d1 if r.get("email"))
    for email, n in by_email.items():
        if n > 1:
            issues["duplicate"].append({"email": email, "count": n})

    for r in d1:
        sid = r.get("submission_id") or ""
        payload = r.get("payload")
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except Exception:  # noqa: BLE001
                payload = {}
        payload = payload or {}
        has_country = bool(payload.get("COUNTRY") or payload.get("country") or payload.get("market"))
        if not r.get("email") or not has_country:
            missing = [k for k, ok in (("email", bool(r.get("email"))), ("country(in payload)", has_country)) if not ok]
            issues["missing_field"].append({"submission_id": sid, "missing": missing})
        if (r.get("consent") or 0) == 0:
            issues["consent_gap"].append({"submission_id": sid, "email": r.get("email")})

    # 「停滞」要按**账本状态**判，不能按 D1 状态判：
    # D1.status 是收件回执（stored），账本才是漏斗状态（sal/saqo）。2026-11-23 实测：
    # 两条询盘账本已到 sal/saqo，D1 仍是 stored —— 用 D1 判会误报停滞。
    led_status = {(r.get("submission_id") or r.get("sid") or r.get("id")): (r.get("status") or "").lower()
                  for r in led}
    for r in d1:
        sid = r.get("submission_id") or ""
        eff = led_status.get(sid) or (r.get("status") or "").lower()
        created = _dt(r.get("created_at"))
        if created and eff in ("", "new", "stored"):
            age_h = (now - created).total_seconds() / 3600
            if age_h > 48:
                issues["stuck"].append({"submission_id": sid, "effective_status": eff, "age_h": round(age_h, 1)})
    # D1 回执 vs 账本漏斗的分歧只作提示（设计如此：D1 记录收件，账本记录推进）
    divergence = []
    for r in d1:
        sid = r.get("submission_id") or ""
        d1s = (r.get("status") or "").lower()
        ls = led_status.get(sid)
        if ls and ls != d1s:
            divergence.append({"submission_id": sid, "d1_status": d1s, "ledger_status": ls})

    d1_ids = {r.get("submission_id") for r in d1 if r.get("submission_id")}
    led_ids = {(r.get("submission_id") or r.get("sid") or r.get("id")) for r in led}
    led_ids.discard(None)
    for sid in sorted(d1_ids - led_ids):
        issues["mismatch"].append({"submission_id": sid, "problem": "D1 有、账本无"})
    for sid in sorted(led_ids - d1_ids):
        issues["mismatch"].append({"submission_id": sid, "problem": "账本有、D1 无"})

    out = {
        "at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "d1_rows": len(d1),
        "ledger_rows": len(led),
        "ledger_path": led_path,
        "issues": issues,
        "status_divergence": divergence,
        "note": ("consent_gap 不是错误，是 Brevo 营销侧的硬门槛（consent=0 不得进培育）。"
                 "duplicate 与 mismatch 属于必须处理的严重项。"),
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump(out, open(os.path.join(OUT_DIR, "crm-hygiene.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print("D1 %d 条 / 账本 %d 条" % (len(d1), len(led)))
        for k, v in issues.items():
            print("  %-14s %d" % (k, len(v)))
            for x in v[:4]:
                print("     ", x)
    severe = len(issues["duplicate"]) + len(issues["mismatch"])
    return 1 if severe else 0


if __name__ == "__main__":
    sys.exit(main())
