#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lead_lifecycle.py — 询盘生命周期账本（北极星 SAQO 的落地件）

## 为什么需要（对应 Growth OS 计划 GROW-005）
计划把北极星从「询盘数」升级为 **SAQO（Sales-Accepted Qualified Project
Opportunity，销售接受的合格项目机会）及其 pipeline value**。
而我们现在的度量只到「D1 收到一条询盘」——没有 MQL / SAL / SAQO 任何一层，
也看不到丢失原因。于是：
  - 询盘数 = 0 时看不出是「没人来」还是「来了没被当机会」；
  - 销售拒绝的样本无法反哺内容与 ICP 判断。

**当前 CRM 架构（2026-12-14）**：D1 submissions 是询盘事实源；本地生命周期账本负责可审计的 MQL/SAL/SAQO 状态；Brevo CRM Deals 是销售工作台，由 brevo_crm.py 同步 MQL 及以上记录。HubSpot 已于 2026-11-08 决策中明确否决，不得再按旧文档规划迁移。Brevo CRM 联系人与营销订阅分离：创建 CRM contact 不传 listIds；营销培育必须单独遵守 consent。D1 的 `turnstile_failed` 只代表未通过/未完成反机器人校验的待人工复核提交，不能自动算作有效销售询盘或推入 Brevo；它会保留在账本中，但必须先执行 `review --decision approve|reject`。

## SAQO 六条件（按 Growth OS 计划收紧；用户 2026-11-08 确认"要有效询盘"）
进 `saqo` 必须**六项全部为真**，缺一项只能是 `sal`（销售接受）或留在 `mql`：
  1. `real_contact`  真实可联系的企业/项目联系人（非垃圾、非求职、非学生作业）
  2. `icp`           属 ICP：CPO / EPC / 车队 / 能源地产等资产方
  3. `market`        国家属已服务或明确接受的目标市场
  4. `need`          有可识别的项目类型、场景或设备/系统需求
  5. `trigger`       有真实采购/投资/工程触发点，或已表达明确下一步
  6. `accepted`      销售接受并愿意跟进（有人负责、有下一步时间点）
**不因为是"看起来像机会"就放行** —— 放宽标准等于制造漂亮假数字。

## 口径
- **D1 `submissions` 是采集事实源，不等于每一行都已验证为有效询盘**；`turnstile_failed` 必须先人工复核。营销同意 `consent` 与销售资格、CRM contact 创建彼此独立。
- 每条账本记录有独立的 `intake_review`：`pending` / `approved` / `rejected` / `not_required`。旧账本缺少该字段时按 `not_required` 兼容。
- 状态机：`new → mql → sal → saqo → won | lost`，`disqualified` 表示确认不是机会。未完成 intake review 的记录不得推进销售阶段或同步为 Brevo Deal。
  只允许向前或在同层内改判；`lost`/`disqualified` 必须写原因。
- **pipeline_value** 只在 `saqo` 及以后有意义（未加权金额）。
- 每条变更写 `events`，带时间、操作人、理由——这是"可解释"的最低要求。

## 用法
  python3 scripts/metrics/lead_lifecycle.py sync            # 拉 D1，补齐账本里没有的询盘
  python3 scripts/metrics/lead_lifecycle.py list [--all]    # 列表（默认只看未结案）
  python3 scripts/metrics/lead_lifecycle.py review <sid> --decision approve --by kerry --reason "人工确认客户提交"
  python3 scripts/metrics/lead_lifecycle.py set <sid> mql --by kerry --note "有明确项目"
  python3 scripts/metrics/lead_lifecycle.py set <sid> saqo --value 180000 --by kerry
  python3 scripts/metrics/lead_lifecycle.py set <sid> lost --reason "只买配件"
  python3 scripts/metrics/lead_lifecycle.py report [--days 30]
"""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import sys
import tempfile
from contextlib import contextmanager

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(HERE))
LEDGER = os.path.join(WS, "08-execution", "inquiry", "lifecycle.jsonl")

STATES = ["new", "mql", "sal", "saqo", "won", "lost", "disqualified"]
ADVANCE = {"new", "mql", "sal", "saqo", "won"}   # 只这些会推进"历史最高阶段"
QUAL_KEYS = ["real_contact", "icp", "market", "need", "trigger", "accepted"]
KNOWN_D1_SOURCE_STATUSES = {
    "stored", "pending_brevo", "sent", "dead", "suppressed",
    "email_fallback", "turnstile_failed",
}
ATTRIBUTION_FIELDS = ("attr_first", "attr_last", "content_path")
ORDER = {s: i for i, s in enumerate(STATES)}


def is_intake_eligible(rec):
    """Return whether a D1 capture has cleared intake review for sales processing.

    Missing intake_review is the legacy-compatible state for records created
    before this field existed. Unknown explicit values fail closed.
    """
    state = rec.get("intake_review")
    return state is None or state in ("not_required", "approved")
# 受控回退：只能退一级，且必须写原因（2026-11-23 新增）。
# 起因：ad436b61 被标 saqo，但六条件缺 trigger/accepted；状态机只有前进与结案，
# 没有回退路径 → 只能靠手改 jsonl，既不审计也不可复用。这里给出唯一合法回退口。
BACK = {"mql": "new", "sal": "mql", "saqo": "sal"}

FORWARD = {"new": {"mql", "disqualified"},
           "mql": {"sal", "lost", "disqualified"},
           "sal": {"saqo", "lost"},
           "saqo": {"won", "lost"},
           "won": set(), "lost": set(), "disqualified": set()}


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def load():
    """Read the ledger strictly; malformed or duplicate records must never be discarded."""
    if not os.path.exists(LEDGER):
        return {}
    out = {}
    with open(LEDGER, encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"lifecycle ledger is invalid at line {line_no}: {exc}; refusing to overwrite"
                ) from exc
            if not isinstance(rec, dict):
                raise ValueError(f"lifecycle ledger line {line_no} must be a JSON object")
            sid = rec.get("submission_id")
            if not isinstance(sid, str) or not sid.strip():
                raise ValueError(f"lifecycle ledger line {line_no} has no valid submission_id")
            if sid in out:
                raise ValueError(
                    f"lifecycle ledger contains duplicate submission_id={sid!r} at line {line_no}"
                )
            out[sid] = rec
    return out


def save(recs):
    """Atomically replace the JSONL ledger so a crash cannot leave a partial file."""
    directory = os.path.dirname(LEDGER)
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".lifecycle-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            for r in sorted(recs.values(), key=lambda x: x.get("created_at") or ""):
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, LEDGER)
        # Persist the directory entry as well as file contents. Without this,
        # a power loss after rename can still lose the replacement on filesystems
        # that require a directory fsync for rename durability.
        dir_fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except Exception:
        try:
            os.unlink(tmp_path)
        except FileNotFoundError:
            pass
        raise


@contextmanager
def edit_ledger():
    """Serialize read-modify-write transactions across concurrent local operators/agents."""
    directory = os.path.dirname(LEDGER)
    os.makedirs(directory, exist_ok=True)
    lock_path = LEDGER + ".lock"
    with open(lock_path, "a", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            recs = load()
            yield recs, lambda: save(recs)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)



def d1_submissions(page_size=500, max_pages=1000):
    """Read every D1 submission page or fail without returning a partial snapshot.

    Stable ascending (created_at, submission_id) ordering prevents new inbound
    submissions at the end of the dataset from shifting already-read offset pages.
    """
    if not isinstance(page_size, int) or page_size < 1:
        raise ValueError("D1 page_size must be a positive integer")
    if not isinstance(max_pages, int) or max_pages < 1:
        raise ValueError("D1 max_pages must be a positive integer")

    sys.path.insert(0, HERE)
    import d1_query  # noqa: WPS433
    # 真实 schema（PRAGMA table_info 核过）：没有 id / country / project_type 列，
    # 国家与项目类型在 payload JSON 里。别再猜列名 —— 猜错会表现为 D1 报错+清空账本。
    base_sql = (
        "SELECT submission_id, email, form_type, payload, consent, status, "
        "retry_count, created_at, attr_first, attr_last, content_path "
        "FROM submissions ORDER BY created_at ASC, submission_id ASC"
    )
    all_rows = []
    offset = 0

    for page_no in range(max_pages):
        sql = f"{base_sql} LIMIT {page_size} OFFSET {offset}"
        page = None
        for via in ("wrangler", "auto"):      # token 常 403（账号权限），wrangler OAuth 可用
            try:
                rows = d1_query.query(sql, via=via)
                if rows is not None:
                    page = rows          # [] 是"成功但没有询盘"，不是失败
                    break
            except SystemExit as e:
                print(f"  via={via} 失败：{str(e)[:120]}")
            except Exception as e:
                print(f"  via={via} 异常：{type(e).__name__}: {str(e)[:120]}")

        if page is None:
            print(f"D1 submissions 第 {page_no + 1} 页读取失败；拒绝返回部分快照。")
            return None
        if not isinstance(page, list) or len(page) > page_size:
            print(f"D1 submissions 第 {page_no + 1} 页格式或数量异常；拒绝返回部分快照。")
            return None

        all_rows.extend(page)
        if len(page) < page_size:
            return all_rows
        offset += len(page)

    print(f"D1 submissions 达到分页安全上限 {max_pages}；拒绝返回不完整快照。")
    return None



def pick_ci(d, key):
    """大小写不敏感地从 payload 里取字段（Worker 写大写键，旧代码读小写键导致字段全丢）。"""
    if not isinstance(d, dict):
        return ""
    for k, v in d.items():
        if str(k).lower() == key.lower() and isinstance(v, str) and v.strip():
            return v.strip()
    return ""

def _snapshot_value(value):
    """Normalize a D1 snapshot field without inventing values for absent data."""
    if value is None:
        return ""
    if isinstance(value, str):
        candidate = value.strip()
        if not candidate:
            return ""
        try:
            decoded = json.loads(candidate)
        except (TypeError, ValueError):
            return candidate
        if decoded is None or decoded == "" or decoded == [] or decoded == {}:
            return ""
        return candidate
    if isinstance(value, (dict, list)):
        if not value:
            return ""
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return str(value).strip()


def _snapshot_values_equal(left, right):
    """Compare JSON snapshots canonically without conflating bools and numbers."""
    try:
        left_value = json.loads(left)
        right_value = json.loads(right)
    except (TypeError, ValueError):
        return left == right
    # Python considers True == 1; JSON does not. Canonical serialization keeps
    # JSON scalar types distinct while ignoring object key order and whitespace.
    return json.dumps(
        left_value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ) == json.dumps(
        right_value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def _record_attribution_conflict(rec, field, existing, incoming):
    """Record a value conflict using hashes only; never duplicate raw attribution data."""
    existing_hash = hashlib.sha256(existing.encode("utf-8")).hexdigest()
    incoming_hash = hashlib.sha256(incoming.encode("utf-8")).hexdigest()
    conflicts = rec.get("attribution_conflicts")
    if not isinstance(conflicts, list):
        conflicts = []
        rec["attribution_conflicts"] = conflicts
    for item in conflicts:
        if (
            isinstance(item, dict)
            and item.get("field") == field
            and item.get("existing_sha256") == existing_hash
            and item.get("d1_sha256") == incoming_hash
        ):
            return False
    conflicts.append({
        "field": field,
        "existing_sha256": existing_hash,
        "d1_sha256": incoming_hash,
        "first_seen_at": now(),
    })
    return True


def cmd_sync(a):
    rows = d1_submissions()
    if rows is None:
        print("D1 查询失败（网络或权限）。账本未改动。")
        return 1
    if not rows:
        print("D1 里 0 条询盘（查询成功）。账本保持不变；北极星为 0 时先看流量与转化。")
    added = updated = review_flagged = 0
    attribution_backfilled = attribution_conflicts = 0
    with edit_ledger() as (recs, commit):
        for r in rows:
            sid = (r.get("submission_id") or "").strip()
            if not sid:
                continue
            source_status = str(r.get("status") or "unknown").strip() or "unknown"
            # Explicit allowlist: new/legacy/unknown Worker statuses are retained,
            # but held for human review until their capture semantics are understood.
            needs_review = (
                source_status == "turnstile_failed"
                or source_status not in KNOWN_D1_SOURCE_STATUSES
            )
            if sid in recs:
                rec = recs[sid]
                if rec.get("source_status") != source_status:
                    rec["source_status"] = source_status
                    updated += 1
                if rec.get("intake_review") is None:
                    rec["intake_review"] = "pending" if needs_review else "not_required"
                    if needs_review:
                        review_flagged += 1
                    updated += 1
                # Enrich only missing legacy snapshot fields from the current D1 row.
                # A non-empty ledger value is immutable here: disagreements are surfaced,
                # hashed and deduplicated rather than silently overwritten.
                for field in ATTRIBUTION_FIELDS:
                    incoming = _snapshot_value(r.get(field))
                    existing = _snapshot_value(rec.get(field))
                    if not existing:
                        if incoming:
                            rec[field] = incoming
                            attribution_backfilled += 1
                            updated += 1
                        elif rec.get(field) not in (None, ""):
                            # Persist the empty normalization too. Otherwise legacy
                            # JSON strings such as "[]" remain truthy to downstream
                            # consumers (e.g. lead_priority._path_key) and can become
                            # fabricated paths like "/[]".
                            rec[field] = ""
                            updated += 1
                    elif incoming and not _snapshot_values_equal(existing, incoming):
                        if _record_attribution_conflict(rec, field, existing, incoming):
                            attribution_conflicts += 1
                            updated += 1
                continue
            payload = r.get("payload") or {}
            if isinstance(payload, str):
                try:
                    payload = json.loads(payload)
                except Exception:
                    payload = {}
            if not isinstance(payload, dict):
                payload = {}
            recs[sid] = {
                "submission_id": sid,
                "email": (r.get("email") or pick_ci(payload, "email") or "").strip().lower(),
                "country": pick_ci(payload, "country") or r.get("country") or "",
                "project_type": pick_ci(payload, "product") or pick_ci(payload, "project_type") or r.get("project_type") or "",
                "name": pick_ci(payload, "firstname") or r.get("firstname") or "",
                "company": pick_ci(payload, "company") or r.get("company") or "",
                "project_note": (pick_ci(payload, "project") or r.get("project") or "")[:400],
                "form_type": r.get("form_type") or "",
                "consent": r.get("consent"),
                "source_status": source_status,
                "intake_review": "pending" if needs_review else "not_required",
                "attr_first": _snapshot_value(r.get("attr_first")),
                "attr_last": _snapshot_value(r.get("attr_last")),
                "content_path": _snapshot_value(r.get("content_path")),
                "created_at": r.get("created_at") or "",
                "status": "new",
                "max_stage": ORDER["new"],
                "qualification": {},
                "pipeline_value": 0,
                "currency": "USD",
                "events": [{"at": now(), "from": None, "to": "new", "by": "sync", "reason": ""}],
            }
            if needs_review:
                review_flagged += 1
            added += 1
        if added or updated:
            commit()
    print(
        f"sync 完成：D1 记录 {len(rows)} 条，本次新增 {added} 条、元数据更新 {updated} 条，"
        f"待人工复核 {review_flagged} 条；归因字段回填 {attribution_backfilled} 项，"
        f"归因冲突 {attribution_conflicts} 项（账本共 {len(recs)} 条）"
    )
    if added:
        new_sid = next(
            (k for k, v in recs.items() if v["status"] == "new" and is_intake_eligible(v)),
            None,
        )
        if new_sid:
            print("下一步：先确认真实询盘，再给符合条件的记录打 MQL / SAL / SAQO。例：")
            print(f"  python3 scripts/metrics/lead_lifecycle.py set {new_sid} mql --note \"有明确项目\"")
    return 0



def cmd_list(a):
    recs = load()
    if not recs:
        print("账本为空。先跑 sync。")
        return 0
    rows = list(recs.values())
    if not a.all:
        rows = [r for r in rows if r["status"] not in ("won", "lost", "disqualified")]
    rows.sort(key=lambda r: ORDER.get(r["status"], 9))
    print(f"{'status':<13} {'intake':<10} {'qual':<6} {'country':<12} {'created':<12} {'value':>9}  submission_id / email")
    for r in rows:
        q = r.get("qualification") or {}
        qn = f"{sum(1 for k in QUAL_KEYS if q.get(k))}/6"
        intake = r.get("intake_review") or "not_required"
        intake_label = "-" if intake == "not_required" else intake
        print(f"{r['status']:<13} {intake_label:<10} {qn:<6} {(r.get('country') or '-')[:11]:<12} "
              f"{(r.get('created_at') or '-')[:10]:<12} {r.get('pipeline_value') or 0:>9}  "
              f"{r['submission_id'][:14]} / {r.get('email', '')[:28]}")
    print(f"\n共 {len(rows)} 条" + ("" if a.all else "（未结案）"))
    return 0


def cmd_revert(a):
    """把状态回退一级（saqo→sal / sal→mql / mql→new），必须写 --reason，并留审计事件。"""
    with edit_ledger() as (recs, commit):
        rec = recs.get(a.submission_id)
        if not rec:
            print(f"账本里没有 {a.submission_id}。先 sync 或核对 ID。")
            return 1
        cur = rec.get("status")
        target = a.to or BACK.get(cur)
        if not target:
            print(f"{cur} 没有可回退的上一级（won/lost/disqualified 是结案状态，不能回退）。")
            return 1
        if BACK.get(cur) != target:
            print(f"只允许回退一级：{cur} → {BACK.get(cur)}；不允许 {cur} → {target}。")
            return 1
        if not a.reason:
            print("回退必须写 --reason（为什么之前的判定是错的）。")
            return 1
        ev = {"at": now(), "from": cur, "to": target, "by": a.by,
              "reason": a.reason, "note": a.note or "", "revert": True}
        rec.setdefault("events", []).append(ev)
        rec["status"] = target
        rec["updated_at"] = now()
        commit()
    print(f"{a.submission_id}: {cur} → {target}（回退，已留审计）")
    print("  原因:", a.reason)
    return 0



def cmd_review(a):
    """Resolve an unverified D1 intake without conflating it with sales qualification."""
    with edit_ledger() as (recs, commit):
        rec = recs.get(a.submission_id)
        if not rec:
            print(f"账本里没有 {a.submission_id}。先 sync。")
            return 1
        current = rec.get("intake_review") or "not_required"
        if current != "pending":
            print(f"该记录当前 intake_review={current}；只有 pending 记录可复核。")
            return 1
        decision = "approved" if a.decision == "approve" else "rejected"
        timestamp = now()
        rec.setdefault("events", []).append({
            "at": timestamp,
            "from": rec.get("status"),
            "to": rec.get("status"),
            "by": a.by,
            "reason": "intake_review_" + decision,
            "note": a.reason,
            "intake_review_before": current,
            "intake_review_after": decision,
            "source_status": rec.get("source_status") or "unknown",
        })
        rec["intake_review"] = decision
        rec["intake_review_reason"] = a.reason
        rec["intake_review_by"] = a.by
        rec["intake_review_at"] = timestamp
        rec["updated_at"] = timestamp
        commit()
    print(f"{a.submission_id}: intake_review {current} → {decision}（{a.by}：{a.reason}）")
    return 0


def cmd_set(a):
    with edit_ledger() as (recs, commit):
        rec = recs.get(a.submission_id)
        if not rec:
            print(f"账本里没有 {a.submission_id}。先 sync 或核对 ID。")
            return 1
        target = a.status
        cur = rec["status"]
        if not is_intake_eligible(rec):
            print(
                f"采集状态尚未通过复核（intake_review={rec.get('intake_review')}）；"
                "请先执行 review --decision approve 或 reject。"
            )
            return 1
        if target not in FORWARD.get(cur, set()):
            print(f"不允许 {cur} → {target}。允许：{sorted(FORWARD.get(cur, [])) or '无（已结案）'}")
            return 1
        if target in ("lost", "disqualified") and not a.reason:
            print(f"{target} 必须写 --reason（丢失原因要能反哺内容与 ICP 判断）。")
            return 1
        if a.value is not None and target not in ("saqo", "won"):
            print("pipeline_value 只能在状态进入 saqo/won 时设置；早期阶段不得写入。")
            return 1
        if a.value is not None and a.value < 0:
            print("pipeline_value 不能为负数。")
            return 1
        if target == "saqo":
            checks = rec.get("qualification") or {}
            missing = [k for k in QUAL_KEYS if not checks.get(k)]
            if missing:
                print(f"SAQO 需要六条件全部为真，缺：{', '.join(missing)}")
                print("  逐项确认：python3 scripts/metrics/lead_lifecycle.py qualify <sid> \\")
                print("            --real-contact --icp --market --need --trigger --accepted")
                print("  未满足就只能是 sal —— 不要为了让 SAQO 有数字而放宽标准。")
                return 1
        ev = {"at": now(), "from": cur, "to": target,
              "by": a.by, "reason": a.reason or "", "note": a.note or ""}
        if target == "saqo":
            ev["qualification"] = dict(rec.get("qualification") or {})
        if a.value is not None:
            old_value = rec.get("pipeline_value") or 0
            ev["pipeline_before"] = old_value
            ev["pipeline_after"] = a.value
            rec["pipeline_value"] = a.value
        rec.setdefault("events", []).append(ev)
        rec["status"] = target
        if target in ADVANCE:
            rec["max_stage"] = max(rec.get("max_stage") or 0, ORDER.get(target, 0))
        rec["updated_at"] = now()
        if a.owner:
            rec["owner"] = a.owner
        commit()
    print(f"{a.submission_id}: {cur} → {target}"
          + (f"（pipeline {rec['pipeline_value']}）" if a.value is not None else ""))
    return 0



def cmd_revalue(a):
    """只改 pipeline_value（不改状态），用于纠正金额；事件里留痕，可审计。"""
    if a.value < 0:
        print("pipeline_value 不能为负数。")
        return 1
    with edit_ledger() as (recs, commit):
        rec = recs.get(a.submission_id)
        if not rec:
            print(f"账本里没有 {a.submission_id}。先 sync。")
            return 1
        if not is_intake_eligible(rec):
            print(f"采集状态尚未通过复核（intake_review={rec.get('intake_review')}）；不能修改销售 pipeline 金额。")
            return 1
        if rec.get("status") not in ("saqo", "won"):
            print(f"只有 saqo/won 才有 pipeline 金额意义；当前是 {rec.get('status')}。")
            return 1
        old = rec.get("pipeline_value") or 0
        rec.setdefault("events", []).append({
            "at": now(), "from": rec["status"], "to": rec["status"], "by": a.by,
            "reason": "revalue", "note": a.note or "",
            "pipeline_before": old, "pipeline_after": int(a.value),
        })
        rec["pipeline_value"] = int(a.value)
        rec["updated_at"] = now()
        commit()
    print(f"{a.submission_id}: pipeline {old} → {int(a.value)}（状态仍为 {rec['status']}）")
    return 0



def cmd_qualify(a):
    """逐项确认 SAQO 六条件；每次真实变更都写审计事件。"""
    with edit_ledger() as (recs, commit):
        rec = recs.get(a.submission_id)
        if not rec:
            print(f"账本里没有 {a.submission_id}。先 sync。")
            return 1
        if not is_intake_eligible(rec):
            print(f"采集状态尚未通过复核（intake_review={rec.get('intake_review')}）；不能做销售资格判断。")
            return 1
        if rec.get("status") in ("won", "lost", "disqualified"):
            print(f"当前状态 {rec.get('status')} 已结案，不能再修改资格条件。")
            return 1
        flags = {"real_contact": a.real_contact, "icp": a.icp, "market": a.market,
                 "need": a.need, "trigger": a.trigger, "accepted": a.accepted}
        changed = [k for k, v in flags.items() if v is not None]
        if not changed:
            print("至少给一项：--real-contact / --icp / --market / --need / --trigger / --accepted")
            print("（对应 --no-real-contact 等可显式置假）")
            return 1
        q = rec.setdefault("qualification", {})
        before = {k: bool(q.get(k)) for k in changed}
        after = {k: bool(flags[k]) for k in changed}
        actual = [k for k in changed if before[k] != after[k]]
        if not actual:
            print(f"{a.submission_id} 资格条件没有变化；未新增审计事件。")
            return 0
        q.update(after)
        rec.setdefault("events", []).append({
            "at": now(), "from": rec.get("status"), "to": rec.get("status"),
            "by": a.by, "reason": "qualification_update", "note": a.note or "",
            "qualification_before": {k: before[k] for k in actual},
            "qualification_after": {k: after[k] for k in actual},
            "changed": actual,
        })
        rec["updated_at"] = now()
        commit()
    missing = [k for k in QUAL_KEYS if not (rec.get("qualification") or {}).get(k)]
    print(f"{a.submission_id} 六条件：通过 {len(QUAL_KEYS) - len(missing)}/6"
          + (f"  缺：{', '.join(missing)}" if missing else "  ✅ 可 set saqo"))
    return 0



def cmd_record_response(a):
    """Record a manually evidenced human first response; never send a message."""
    try:
        responded = dt.datetime.fromisoformat(a.responded_at.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        print("--responded-at must be an ISO-8601 timestamp with timezone.")
        return 2
    if responded.tzinfo is None or responded.utcoffset() is None:
        print("--responded-at must include an explicit UTC offset or Z.")
        return 2
    evidence_ref = (a.evidence_ref or "").strip()
    if not (a.by or "").strip():
        print("--by must identify the responding operator.")
        return 2
    if responded.astimezone(dt.timezone.utc) > dt.datetime.now(dt.timezone.utc):
        print("--responded-at cannot be in the future.")
        return 2
    if len(evidence_ref) < 3 or len(evidence_ref) > 512:
        print("--evidence-ref must be a 3–512 character message/ticket reference.")
        return 2

    with edit_ledger() as (recs, commit):
        rec = recs.get(a.submission_id)
        if not rec:
            print("账本里没有该 submission_id；先 sync 或核对 ID。")
            return 1
        if not is_intake_eligible(rec):
            print("采集状态尚未通过复核；不能记录销售首响。")
            return 1
        if rec.get("first_response"):
            print("first_response 已存在；首次响应记录不可覆盖。")
            return 1
        created_raw = rec.get("created_at") or ""
        try:
            created = dt.datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
        except (TypeError, ValueError):
            print("询盘 created_at 无法解析；拒绝记录响应时长。")
            return 1
        if created.tzinfo is None or created.utcoffset() is None:
            print("询盘 created_at 缺少时区；拒绝记录响应时长。")
            return 1
        if responded < created:
            print("响应时间早于询盘创建时间；拒绝记录。")
            return 1
        recorded_at = now()
        evidence_hash = hashlib.sha256(evidence_ref.encode("utf-8")).hexdigest()
        rec["first_response"] = {
            "responded_at": responded.isoformat(),
            "recorded_at": recorded_at,
            "by": a.by,
            "channel": a.channel,
            "evidence_ref_sha256": evidence_hash,
            "evidence_type": "operator_attested_reference",
        }
        rec.setdefault("events", []).append({
            "at": recorded_at,
            "from": rec.get("status"),
            "to": rec.get("status"),
            "by": a.by,
            "reason": "first_response_recorded",
            "channel": a.channel,
            "responded_at": responded.isoformat(),
            "evidence_ref_sha256": evidence_hash,
        })
        rec["updated_at"] = recorded_at
        commit()
    print("%s: first human response recorded (%s, %s); reference hash stored." %
          (a.submission_id, a.channel, responded.isoformat()))
    return 0


def cmd_show(a):
    recs = load()
    rec = recs.get(a.submission_id)
    print(json.dumps(rec, ensure_ascii=False, indent=2) if rec else "没有这条")
    return 0 if rec else 1


def cmd_report(a):
    recs = list(load().values())
    if not recs:
        print("账本为空。先跑 sync。")
        return 0
    cutoff = (dt.datetime.now().astimezone() - dt.timedelta(days=a.days)).isoformat()
    recent = [r for r in recs if (r.get("created_at") or "") >= cutoff]
    scope = recent or recs
    label = f"最近 {a.days} 天" if recent else "全部（窗口内无新询盘）"

    eligible_scope = [r for r in scope if is_intake_eligible(r)]
    review_pending = sum(1 for r in scope if r.get("intake_review") == "pending")
    review_rejected = sum(1 for r in scope if r.get("intake_review") == "rejected")

    def stage(r):
        # 历史最高阶段；老记录没有 max_stage 时退回当前状态
        return r.get("max_stage") if r.get("max_stage") is not None else ORDER.get(r["status"], 0)

    def cnt(s):
        return sum(1 for r in eligible_scope if stage(r) >= ORDER[s])

    valid = len(eligible_scope)
    mql = cnt("mql")
    sal = cnt("sal")
    saqo = cnt("saqo")
    won = sum(1 for r in eligible_scope if r["status"] == "won")
    lost = [r for r in eligible_scope if r["status"] in ("lost", "disqualified")]
    pipeline = sum((r.get("pipeline_value") or 0) for r in eligible_scope
                   if r["status"] in ("saqo", "won"))
    print(f"=== 生命周期漏斗（{label}）===")
    print(f"  D1 已记录提交       {len(scope)}")
    print(f"  待人工复核           {review_pending}")
    print(f"  复核拒绝             {review_rejected}")
    print(f"  可进入销售漏斗       {valid}")
    print(f"  MQL               {mql}" + (f"   {mql / valid * 100:.0f}%" if valid else ""))
    print(f"  SAL（销售接受）    {sal}" + (f"   {sal / valid * 100:.0f}%" if valid else ""))
    # 北极星只认「当前状态」；max_stage（历史最高）另列，避免回退后口径打架
    saqo_cur = sum(1 for r in eligible_scope if r["status"] in ("saqo", "won"))
    print(f"  SAQO（北极星）     {saqo_cur}")
    if saqo != saqo_cur:
        print(f"    ↳ 历史最高曾到 {saqo}（{saqo - saqo_cur} 条已按六条件回退，"
              f"见 events；不计入北极星）")
    print(f"  Won               {won}")
    print(f"  Pipeline (USD)    {pipeline:,}")
    if lost:
        print(f"\n  丢失 {len(lost)} 条，原因：")
        for r in lost:
            ev = [e for e in r.get("events", []) if e.get("reason")]
            print(f"    - {r['submission_id'][:14]} {r['status']}: "
                  f"{(ev[-1]['reason'] if ev else '（未填原因）')}")
    if valid == 0:
        print("\n  ⚠ 窗口内 0 条询盘——北极星为 0 时先看流量与转化，而不是继续加页面。")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync")
    p = sub.add_parser("list")
    p.add_argument("--all", action="store_true")
    review = sub.add_parser("review", help="复核 Turnstile 未通过/来源不明的提交")
    review.add_argument("submission_id")
    review.add_argument("--decision", choices=("approve", "reject"), required=True)
    review.add_argument("--by", required=True)
    review.add_argument("--reason", required=True)
    p = sub.add_parser("set")
    p.add_argument("submission_id")
    p.add_argument("status", choices=STATES)
    p.add_argument("--value", type=int)
    p.add_argument("--by", default=os.environ.get("USER", "unknown"))
    p.add_argument("--note", default="")
    p.add_argument("--reason", default="")
    p.add_argument("--owner", default="")
    p = sub.add_parser("qualify")
    p.add_argument("submission_id")
    for k in QUAL_KEYS:
        p.add_argument("--" + k.replace("_", "-"), dest=k, action="store_true", default=None)
        p.add_argument("--no-" + k.replace("_", "-"), dest=k, action="store_false", default=None)
    p.add_argument("--by", default=os.environ.get("USER", "unknown"))
    p.add_argument("--note", default="")
    response = sub.add_parser("record-response", help="记录人工首次响应（只登记，不发送消息）")
    response.add_argument("submission_id")
    response.add_argument("--responded-at", required=True, help="实际首次响应时间，ISO-8601 且必须含时区")
    response.add_argument("--by", required=True)
    response.add_argument("--channel", required=True, choices=("email", "whatsapp", "phone", "other"))
    response.add_argument("--evidence-ref", required=True, help="邮件/CRM/工单消息引用；仅保存 SHA-256")
    p = sub.add_parser("show")
    p.add_argument("submission_id")
    p = sub.add_parser("report")

    rvb = sub.add_parser("revert", help="回退一级状态（必须写 --reason，留审计）")
    rvb.add_argument("submission_id")
    rvb.add_argument("--to", help="目标状态；省略则退到上一级")
    rvb.add_argument("--reason", required=True)
    rvb.add_argument("--by", default="kerry")
    rvb.add_argument("--note", default="")
    rv = sub.add_parser("revalue", help="只改 pipeline 金额（状态不变，留痕）")
    rv.add_argument("submission_id")
    rv.add_argument("--value", type=int, required=True)
    rv.add_argument("--by", default="kerry")
    rv.add_argument("--note", default="")
    rv.set_defaults(func=cmd_revalue)
    p.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    rvb.set_defaults(func=cmd_revert)
    return {"sync": cmd_sync, "list": cmd_list, "review": cmd_review, "set": cmd_set, "qualify": cmd_qualify,
            "record-response": cmd_record_response, "show": cmd_show, "report": cmd_report,
            "revalue": cmd_revalue, "revert": cmd_revert}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())

