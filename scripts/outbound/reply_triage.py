#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reply_triage.py — 把 Instantly 收件箱里的"回复"分成：真人回复 / 自动回复 / 退信 / 推广噪音。

为什么要有它（2026-11-22 复盘发现的断点）：
  外联回复率 28%（7 条回复）看起来很好，但 7 条里只有 2 条变成 D1 询盘。
  再看原始收件箱：89 封"received"里混着自动回复（Risposta automatica / AW:）、
  退信、行业推广信 —— 如果只数总量，既高估回复率，也分不清哪几封真的需要人回。

分类规则（可持续维护，不猜）：
  bounce   : 发件人含 mailer-daemon / postmaster，或主题含 delivery status / undelivered
  auto     : 主题/正文含 out of office / automatic reply / auto-reply / risposta automatica / 自动回复 / AW: / vacation
  vendor   : 主题含 newsletter / submissions / webinar invite 等营销群发特征，且不含回复前缀
  human    : 其余（带 Re:/Re: 前缀或正文是对话）

用法：
  python3 scripts/outbound/reply_triage.py sync     # 拉取并更新台账
  python3 scripts/outbound/reply_triage.py report   # 看待处理
  python3 scripts/outbound/reply_triage.py set <email> --status converted --next "寄样品" --owner kerry
退出码：0 正常 / 1 拉取失败
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(WS, "scripts", "outbound"))
LEDGER = os.path.join(WS, "08-execution", "marketing-outbound", "reply-triage.json")

BOUNCE_FROM = re.compile(r"mailer-daemon|postmaster|no-?reply@", re.I)
BOUNCE_SUBJ = re.compile(r"undelivered|delivery status|delivery failure|returned mail|mail delivery", re.I)
AUTO = re.compile(r"out of office|out-of-office|automatic reply|auto[- ]?reply|autoreply|risposta automatica|"
                  r"r[ée]ponse automatique|respuesta autom[áa]tica|resposta autom[áa]tica|automatisch|"
                  r"автоответ|自动回复|vacation|on leave|maternity|paternity|abwesenheit|abwesend|"
                  r"^AW:|\bAW:\s*$|\bI'?m (?:currently )?(?:out|away)|\bI am (?:currently )?(?:out|away)|\bje suis absent|no estoy en la oficina", re.I)
AUTO_BODY = re.compile(r"(?:I am|Ich bin|Je suis|Estoy) (?:currently )?(?:out of the office|away|absent|"
                       r"abwesend|absent)|will be back|return on|zur[üu]ck am|de retour le", re.I)
VENDOR2 = re.compile(r"exclusive discount|limited[- ]time|last chance|save \d+%|claim your|"
                     r"sponsored (?:post|content)|link (?:insertion|building) offer", re.I)
OWN_DOMAINS = ("anarienergy.com", "anaricharge.com", "anariev.com")
VENDOR = re.compile(r"newsletter|submissions? before|webinar|invitation to (?:publish|submit)|"
                    r"sponsored|guest post opportunity|seo services|link insertion", re.I)


def classify(mail):
    frm = (mail.get("from_address_email") or "").lower()
    subj = mail.get("subject") or ""
    raw = mail.get("body")
    if isinstance(raw, dict):
        raw = raw.get("text") or raw.get("html") or ""
    body = str(raw or "")[:400]
    if BOUNCE_FROM.search(frm) or BOUNCE_SUBJ.search(subj):
        return "bounce"
    if any(d in frm for d in OWN_DOMAINS):
        return "internal"
    if AUTO.search(subj) or AUTO.search(body[:200]) or AUTO_BODY.search(body[:300]):
        return "auto"
    if VENDOR.search(subj) and not re.match(r"^\s*(re|aw|fw|fwd|回复)\s*:", subj, re.I):
        return "vendor"
    if VENDOR2.search(subj):
        return "vendor"
    return "human"


def load():
    try:
        return json.load(open(LEDGER, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"updated_at": None, "rows": []}


def save(d):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    d["updated_at"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    json.dump(d, open(LEDGER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def cmd_sync(_a):
    import instantly_client as ic
    mails = ic.received_emails(limit=100)
    d = load()
    by_email = {r["email"].lower(): r for r in d.get("rows") or [] if r.get("email")}
    added = 0
    for m in mails:
        kind = classify(m)
        email = (m.get("from_address_email") or "").strip().lower()
        if not email:
            continue
        if kind != "human":
            continue
        if email in by_email:
            by_email[email]["last_seen"] = m.get("timestamp_email") or m.get("timestamp_created")
            by_email[email]["messages"] = int(by_email[email].get("messages") or 1) + 1
            continue
        row = {
            "email": email,
            "class": kind,
            "name": (m.get("lead") or {}).get("first_name") if isinstance(m.get("lead"), dict) else None,
            "subject": m.get("subject"),
            "campaign_id": m.get("campaign_id"),
            "first_reply_at": m.get("timestamp_email") or m.get("timestamp_created"),
            "last_seen": m.get("timestamp_email") or m.get("timestamp_created"),
            "messages": 1,
            "status": "new",
            "age_days": None,
            "next_action": "",
            "owner": "",
        }
        d.setdefault("rows", []).append(row)
        by_email[email] = row
        added += 1
    # 过期标记：超过 30 天未处置的历史回复单独标 stale，避免"新回复"清单被稀释
    today = dt.date.today()
    for r in d.get("rows") or []:
        try:
            age = (today - dt.date.fromisoformat(str(r.get("first_reply_at"))[:10])).days
        except Exception:  # noqa: BLE001
            age = None
        r["age_days"] = age
        if age is not None and age > 30 and r.get("status") == "new":
            r["status"] = "stale"
    save(d)
    total = len(mails)
    human = len(by_email)
    print("收件 %d 封 → 真人线索 %d 条（新增 %d）；非真人已过滤" % (total, human, added))
    return 0


def cmd_report(_a):
    d = load()
    rows = d.get("rows") or []
    today = dt.date.today()
    pend = [r for r in rows if (r.get("status") or "new") in ("new", "seen", "in_progress")]
    stale = [r for r in rows if r.get("status") == "stale"]
    conv = [r for r in rows if r.get("status") == "converted"]
    print("真人回复 %d 条：待处置 %d / 历史未处置(>30天) %d / 已转询盘 %d"
          % (len(rows), len(pend), len(stale), len(conv)))
    for r in sorted(pend, key=lambda x: str(x.get("first_reply_at"))):
        try:
            age = (today - dt.date.fromisoformat(str(r["first_reply_at"])[:10])).days
        except Exception:  # noqa: BLE001
            age = "?"
        due = r.get("due") or "无 due"
        print("  [%-5s] %-30s %-32s 龄=%-3s 消息=%s due=%-10s next=%s" % (
            r.get("priority") or "-", r["email"][:30], str(r.get("subject"))[:32], age,
            r.get("messages"), due, (r.get("next_action") or "—")[:46]))
    return 0


def cmd_set(a):
    d = load()
    hit = [r for r in d.get("rows") or [] if r.get("email", "").lower() == a.email.lower()]
    if not hit:
        print("台账里没有这个邮箱:", a.email)
        return 1
    r = hit[0]
    if a.status:
        # 2026-11-23：declined 必须写明「营销侧关闭（不代表无业务跟进）」，
        # 否则后来者会把它读成"客户关系结束"。判关闭前还应确认是否已移交业务（handed_off 优先）。
        if a.status == "declined":
            note = (a.next or r.get("next_action") or "")
            if "不代表无业务跟进" not in note:
                print("declined 必须写明原因，并带上「不代表无业务跟进」。")
                print("  若线索已由业务接手，请改用 --status handed_off --owner 业务人员")
                return 1
        r["status"] = a.status
    if a.next:
        r["next_action"] = a.next
    if a.owner:
        r["owner"] = a.owner
    save(d)
    print("已更新:", r["email"], "→", r.get("status"), "|", r.get("next_action"))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync")
    sub.add_parser("report")
    s = sub.add_parser("set")
    s.add_argument("email")
    s.add_argument("--status")
    s.add_argument("--next", dest="next")
    s.add_argument("--owner")
    a = ap.parse_args()
    return {"sync": cmd_sync, "report": cmd_report, "set": cmd_set}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
