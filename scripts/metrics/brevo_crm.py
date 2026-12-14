#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""brevo_crm.py — SAQO 账本 → Brevo CRM Deals 同步（GROW-005 完整版）

## 为什么这么做
本地账本（`08-execution/inquiry/lifecycle.jsonl`）解决了"有没有把线索当机会看"，
但销售不在这里工作。Brevo 已经有账号、有联系人，**自带 CRM Deals**，
所以用它做销售侧的共同界面，比再引入一个 HubSpot 合理。

## 关键事实（2026-11-08 实测，别再猜）
- `POST /v3/crm/deals` 可用；返回 `{id}`
- deal 的 attributes 里：`deal_name`、`deal_description`、`amount`、
  `deal_stage`、`pipeline`、`deal_owner` 由服务端补默认值
- **没有公开的 pipeline / stage 列表端点**（`/v3/crm/pipelines` 404 等）
  ⇒ 本脚本不猜 stage id：**stage 留给销售在 UI 里推进**，
  我们在 `deal_name` 与 `deal_description` 里写清楚状态、六条件进度与 submission_id。

## 幂等与联系人关联
按 deal_description 里的 submission_id 匹配已有 deal：有则 PATCH，无则 POST。重复跑不会产生重复商机。
每个商机都必须关联 Brevo Contact：按 D1 email 查找，缺失时仅创建 CRM contact（不传 listIds，不自动订阅营销邮件），再通过 linkedContactsIds 或 link-unlink API 关联。

## 用法
  python3 scripts/metrics/brevo_crm.py whoami
  python3 scripts/metrics/brevo_crm.py deals                 # 列出现有 deals
  python3 scripts/metrics/brevo_crm.py push --dry            # 预览要推什么
  python3 scripts/metrics/brevo_crm.py push                  # 真推
  python3 scripts/metrics/brevo_crm.py verify                # 对账：账本 vs Brevo
  python3 scripts/metrics/brevo_crm.py delete --sid <sid>    # 删测试残留（默认 dry-run）
  python3 scripts/metrics/brevo_crm.py delete --sid <sid> --yes   # 真删（不可逆）

## 删除护栏（2026-11-09 加）
DELETE 是不可逆动作（R6）。本命令只用于清理**测试残留**：
- 默认 dry-run，必须显式 `--yes` 才真删；
- 若 `--sid` 命中本地账本里的记录 → **直接拒绝**（真实商机只能人工在 UI 处理）。
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SECRETS = os.path.join(WS, ".secrets", "brevo.json")
API = "https://api.brevo.com/v3"
STATUS_LABEL = {
    "new": "New inquiry", "mql": "MQL", "sal": "SAL",
    "saqo": "SAQO", "won": "Won", "lost": "Lost", "disqualified": "Disqualified",
}
PUSH_STATUSES = {"mql", "sal", "saqo", "won", "lost"}   # new 不推：还没被当机会
VERIFY_UNVERIFIABLE = 2  # 0=verified clean, 1=verified drift, 2=unable to verify


def key():
    try:
        d = json.load(open(SECRETS, encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"缺少 {SECRETS}（Brevo API key，600 权限）")
    k = (os.environ.get("BREVO_API_KEY") or d.get("api_key") or "").strip()
    if not k.startswith("xkeysib-"):
        raise SystemExit("Brevo API key 格式不对（应以 xkeysib- 开头）")
    return k


def call(method, path, body=None, timeout=30):
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"api-key": key(), "Content-Type": "application/json",
                 "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "ignore")
        return e.code, {"error": raw[:300]}
    except Exception as e:  # noqa: BLE001
        return 0, {"error": f"{type(e).__name__}: {str(e)[:200]}"}


def ledger():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lead_lifecycle as L
    return list(L.load().values())


def pushable_records():
    """Qualified sales records only; an unverified D1 capture is not a CRM Deal."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lead_lifecycle as L
    records = ledger()
    candidates = [r for r in records if r.get("status") in PUSH_STATUSES]
    ready = [r for r in candidates if L.is_intake_eligible(r)]
    withheld = len(candidates) - len(ready)
    if withheld:
        print(f"⏸ {withheld} 条已到销售阶段但 intake_review 未通过的记录，已阻止同步到 Brevo。")
    return ready


def all_deals(limit=100):
    """Fetch a complete, stable Deal snapshot or fail closed.

    Offset pagination must never silently return a truncated snapshot: cmd_push
    uses this set to decide whether to create or update Deals. A repeated/overlapping
    page is treated as unverifiable rather than as a clean partial result.
    """
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("deal page limit must be a positive integer")

    out, offset = [], 0
    seen_ids = set()
    seen_pages = set()
    max_pages = 1000  # hard safety bound; reaching it is an incomplete snapshot
    page_count = 0

    while True:
        code, d = call("GET", f"/crm/deals?limit={limit}&offset={offset}&sort=asc")
        if code != 200:
            detail = d.get("error", "") if isinstance(d, dict) else str(d)
            raise SystemExit(f"读取 deals 失败 HTTP {code}: {detail}")

        items = d.get("items")
        if not isinstance(items, list):
            raise SystemExit("Brevo deals 响应缺少有效 items 数组；拒绝使用不完整快照")
        if len(items) > limit:
            raise SystemExit("Brevo deals 返回数量超过请求 limit；拒绝使用异常分页结果")
        if not items:
            break

        page_ids = []
        for item in items:
            if not isinstance(item, dict) or not item.get("id"):
                raise SystemExit("Brevo deals 分页包含无效记录或缺少 id；拒绝使用不完整快照")
            deal_id = str(item["id"])
            if deal_id in seen_ids:
                raise SystemExit(f"Brevo deals 分页出现重复 id={deal_id}；拒绝使用不一致快照")
            seen_ids.add(deal_id)
            page_ids.append(deal_id)

        signature = tuple(page_ids)
        if signature in seen_pages:
            raise SystemExit("Brevo deals 分页重复；拒绝无限循环或静默截断")
        seen_pages.add(signature)
        out.extend(items)
        page_count += 1

        if len(items) < limit:
            break
        if page_count >= max_pages:
            raise SystemExit(
                f"Brevo deals 分页达到安全上限 {max_pages}；快照不完整，拒绝继续同步"
            )
        offset += len(items)

    return out


def sid_of(deal):
    desc = (deal.get("attributes") or {}).get("deal_description") or ""
    for part in desc.replace("|", ";").split(";"):
        part = part.strip()
        if part.startswith("submission_id="):
            return part.split("=", 1)[1].strip()
    return ""


def index_deals_by_sid(deals):
    """Index CRM Deals by lifecycle submission_id and preserve duplicate evidence."""
    by_sid = {}
    duplicates = {}
    for deal in deals:
        sid = sid_of(deal)
        if not sid:
            continue
        if sid in by_sid:
            duplicates.setdefault(sid, [by_sid[sid]]).append(deal)
        else:
            by_sid[sid] = deal
    return by_sid, duplicates


def find_contact_id(email):
    """Read-only lookup. Returns None only for a confirmed 404; transport/auth errors raise."""
    email = (email or "").strip()
    if not email or "@" not in email:
        raise ValueError("lead has no usable email")
    path = "/contacts/" + urllib.parse.quote(email, safe="")
    code, data = call("GET", path)
    if code == 404:
        return None
    if code != 200:
        raise RuntimeError(f"Brevo contact lookup failed HTTP {code}: {data.get('error', '')[:160]}")
    contact_id = data.get("id")
    if contact_id is None:
        raise RuntimeError("Brevo returned contact without id")
    return int(contact_id)


def ensure_contact_id(rec):
    """Return the Brevo contact ID for a D1 lead, creating a CRM-only contact if needed.

    Deliberately omits listIds: a sales CRM contact is not automatically a marketing opt-in.
    """
    email = (rec.get("email") or "").strip()
    found = find_contact_id(email)
    if found is not None:
        return found

    # Create a CRM contact only. No listIds / marketing list mutation is permitted here.
    code, data = call("POST", "/contacts", {"email": email})
    if code in (200, 201) and data.get("id") is not None:
        return int(data["id"])

    # A concurrent run may have created the same contact after the 404 lookup.
    if code == 400:
        found = find_contact_id(email)
        if found is not None:
            return found

    raise RuntimeError(f"Brevo contact creation failed HTTP {code}: {data.get('error', '')[:160]}")


def deal_payload(rec, contact_id=None):
    status = rec.get("status", "new")
    q = rec.get("qualification") or {}
    qn = sum(1 for v in q.values() if v)
    desc = (f"submission_id={rec['submission_id']}; status={status}; "
            f"qualification={qn}/6; country={rec.get('country') or '-'}; "
            f"project_type={rec.get('project_type') or '-'}; "
            f"source={(rec.get('attr_first') or rec.get('content_path') or '-')[:120]}")
    name = f"{STATUS_LABEL.get(status, status)} · {rec.get('country') or 'Unknown market'} · " \
           f"{rec.get('project_type') or 'project'}"
    attrs = {"deal_name": name[:120], "deal_description": desc[:1000]}
    # 2026-11-21 修：pipeline 被清零（180k→0）时，原逻辑因 falsy 不清空 Brevo 的 amount。
    if "pipeline_value" in rec:
        attrs["amount"] = rec.get("pipeline_value") or 0
    payload = {"name": name[:120], "attributes": attrs}
    if contact_id is not None:
        payload["linkedContactsIds"] = [int(contact_id)]
    return payload


def cmd_whoami(a):
    code, d = call("GET", "/account")
    if code != 200:
        print(f"❌ HTTP {code}: {d}"); return 1
    plan = (d.get("plan") or [{}])[0]
    print(f"✅ {d.get('email')} · {d.get('companyName')} · plan={plan.get('type')} "
          f"credits={plan.get('credits')}")
    code2, deals = call("GET", "/crm/deals?limit=1")
    print(f"   CRM deals 端点: HTTP {code2} · 现有 {((deals.get('pager') or {}).get('total'))} 个")
    return 0


def cmd_deals(a):
    ds = all_deals()
    if not ds:
        print("Brevo 里还没有 deal。")
        return 0
    print(f"{'submission_id':<16} {'amount':>10}  name")
    for d in ds:
        at = d.get("attributes") or {}
        print(f"{sid_of(d)[:16]:<16} {str(at.get('amount') or 0):>10}  {at.get('deal_name','')[:60]}")
    print(f"\n共 {len(ds)} 个")
    return 0


def cmd_push(a):
    recs = pushable_records()
    if not recs:
        print("账本里没有 mql/sal/saqo/won/lost 的记录（new 不推）——先 qualify 再 push。")
        return 0
    existing, duplicates = index_deals_by_sid(all_deals())
    if duplicates:
        detail = ", ".join(
            f"{sid} ({len(rows)} Deals)" for sid, rows in sorted(duplicates.items())
        )
        print(f"❌ Brevo 存在重复 submission_id，拒绝任何 push：{detail}")
        return 1
    created = updated = failed = 0
    for rec in recs:
        sid = rec["submission_id"]
        if a.dry:
            verb = "UPDATE" if sid in existing else "CREATE"
            name = deal_payload(rec)["name"]
            print(f"  [dry] {verb} {sid} → {name[:60]} · contact will be resolved by email; no marketing list added")
            continue

        try:
            contact_id = ensure_contact_id(rec)
        except (ValueError, RuntimeError) as e:
            failed += 1
            print(f"  ❌ SKIP {sid}: contact resolution failed: {str(e)[:180]}")
            continue

        payload = deal_payload(rec, contact_id)
        if sid in existing:
            did = existing[sid].get("id")
            code, d = call("PATCH", f"/crm/deals/{did}",
                           {"name": payload["name"], "attributes": payload["attributes"]})
            if code not in (200, 204):
                failed += 1
                print(f"  ❌ UPDATE {sid} HTTP {code} {d.get('error', '')[:120]}")
                continue
            # Add the current contact without replacing other manually linked contacts/companies.
            link_code, link_data = call("PATCH", f"/crm/deals/link-unlink/{did}",
                                        {"linkContactIds": [contact_id]})
            if link_code not in (200, 204):
                failed += 1
                print(f"  ❌ LINK {sid} HTTP {link_code} {link_data.get('error', '')[:120]}")
                continue
            updated += 1
            print(f"  ✅ UPDATE + LINK {sid} → contact {contact_id}")
        else:
            code, d = call("POST", "/crm/deals", payload)
            if code in (200, 201):
                created += 1
                print(f"  ✅ CREATE {sid} → deal {d.get('id')} · contact {contact_id}")
            else:
                failed += 1
                print(f"  ❌ CREATE {sid} HTTP {code} {d.get('error', '')[:120]}")
    print(f"\n{'预览' if a.dry else '完成'}：新建 {created} · 更新 {updated} · 失败 {failed}")
    return 1 if failed else 0


def cmd_verify(a):
    """Read-only reconciliation of qualified D1 leads, Brevo Deals and contact links.

    Exit codes: 0 = verified consistent, 1 = confirmed drift, 2 = unverifiable.
    Network/auth failures must never be reported to automation as a successful check.
    """
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lead_lifecycle as L
    all_recs = ledger()
    candidates = [r for r in all_recs if r.get("status") in PUSH_STATUSES]
    recs = [r for r in candidates if L.is_intake_eligible(r)]
    withheld = [r for r in candidates if not L.is_intake_eligible(r)]
    try:
        ds = all_deals()
    except SystemExit as e:
        print(f"⚠ [UNVERIFIABLE] 无法连接 Brevo，本次跳过对账：{str(e)[:120]}")
        return VERIFY_UNVERIFIABLE
    deal_by_sid, duplicate_deals = index_deals_by_sid(ds)
    pushed = {r["submission_id"] for r in recs}
    in_brevo = set(deal_by_sid)
    missing = pushed - in_brevo
    all_ledger_sids = {r["submission_id"] for r in all_recs}
    orphan = in_brevo - all_ledger_sids
    withheld_sids = {r["submission_id"] for r in withheld}
    unreviewed_deals = withheld_sids & in_brevo
    missing_contact = []
    unlinked = []
    contact_cache = {}
    for rec in recs:
        sid = rec["submission_id"]
        deal = deal_by_sid.get(sid)
        if not deal:
            continue
        email = (rec.get("email") or "").strip().lower()
        if email not in contact_cache:
            try:
                contact_cache[email] = find_contact_id(email)
            except RuntimeError as e:
                print(f"⚠ [UNVERIFIABLE] 联系人关联核验暂不可用：{str(e)[:140]}")
                return VERIFY_UNVERIFIABLE
            except SystemExit as e:
                print(f"⚠ [UNVERIFIABLE] Brevo 凭据/配置不可用：{str(e)[:140]}")
                return VERIFY_UNVERIFIABLE
            except ValueError:
                contact_cache[email] = None
        contact_id = contact_cache[email]
        if contact_id is None:
            missing_contact.append(sid)
            continue
        linked = {int(x) for x in (deal.get("linkedContactsIds") or [])}
        if contact_id not in linked:
            unlinked.append(sid)
    print(f"账本里该推的 {len(pushed)} 条 · Brevo 有 {len(in_brevo)} 条")
    if missing:
        print(f"  ⚠ 账本有但 Brevo 没有 {len(missing)} 条：{sorted(missing)[:5]}")
    if orphan:
        print(f"  ⚠ Brevo 有但账本没有 {len(orphan)} 条（可能是人工建的）：{sorted(orphan)[:5]}")
    if missing_contact:
        print(f"  ⚠ 缺少 Brevo CRM 联系人 {len(missing_contact)} 条：{missing_contact[:5]}")
    if unlinked:
        print(f"  ⚠ Deal 未关联对应联系人 {len(unlinked)} 条：{unlinked[:5]}")
    if withheld:
        print(f"  ⏸ {len(withheld)} 条 intake review 未通过的销售阶段记录被排除在同步核验之外")
    if unreviewed_deals:
        print(f"  ❌ 未通过 intake review 的记录却已有 Brevo Deals：{sorted(unreviewed_deals)[:10]}")
    if duplicate_deals:
        print(
            f"  ❌ 重复 submission_id 对应多个 Deals {len(duplicate_deals)} 组："
            + ", ".join(f"{sid} ({len(rows)} Deals)" for sid, rows in sorted(duplicate_deals.items())[:10])
        )
    if not any((missing, orphan, missing_contact, unlinked, duplicate_deals, unreviewed_deals)):
        print("  ✅ Deal、D1 账本与联系人关联一致")
    return 0 if not any((missing, missing_contact, unlinked, duplicate_deals, unreviewed_deals)) else 1


def cmd_delete(a):
    """删测试残留 deal。默认 dry-run；账本里的真实商机拒绝删除（护栏）。

    为什么要有这个命令：11-08 的 GA4 e2e 自测在 Brevo 留了 1 条
    `TEST-ga4-e2e-001`，对账时长期报「Brevo 有但账本没有」——噪声会让
    真正的异常淹没。清理动作必须可复跑、可审计，不能靠一次性脚本。
    """
    target = a.sid.strip()
    try:
        ds = all_deals()
    except SystemExit as e:
        print(f"⚠ 连不上 Brevo，本次无法删除：{str(e)[:120]}")
        return 1
    hit = [d for d in ds if sid_of(d) == target]
    if not hit:
        print(f"❌ Brevo 里没有 submission_id={target} 的 deal（未做任何事）")
        return 1
    # 护栏：真实商机只能人工处理
    if target in {r["submission_id"] for r in ledger()}:
        print(f"⛔ {target} 在本地账本里，拒绝删除（真实商机必须人工在 Brevo UI 处理）")
        return 2
    for d in hit:
        at = d.get("attributes") or {}
        print(f"  目标：id={d.get('id')} · {at.get('deal_name')} · {at.get('deal_description','')[:80]}")
        if not a.yes:
            print("  [dry-run] 未删除。确认要删请加 --yes（不可逆）")
            continue
        code, body = call("DELETE", f"/crm/deals/{d.get('id')}")
        ok = code in (200, 204)
        print(f"  {'✅ 已删除' if ok else '❌ 删除失败'} HTTP {code} {'' if ok else body.get('error','')[:160]}")
        if not ok:
            return 1
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("whoami"); sub.add_parser("deals"); sub.add_parser("verify")
    p = sub.add_parser("push"); p.add_argument("--dry", action="store_true")
    p = sub.add_parser("delete")
    p.add_argument("--sid", required=True, help="submission_id（如 TEST-ga4-e2e-001）")
    p.add_argument("--yes", action="store_true", help="真删（不可逆，必须显式）")
    a = ap.parse_args()
    return {"whoami": cmd_whoami, "deals": cmd_deals,
            "push": cmd_push, "verify": cmd_verify,
            "delete": cmd_delete}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
