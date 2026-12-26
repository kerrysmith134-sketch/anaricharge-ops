#!/usr/bin/env python3
"""flywheel.py — 数据飞轮：快照 → 评估假设 → 识别能力缺口 → 提出下一步。

## 这个脚本解决什么
没有飞轮时，团队是「一轮一轮凭感觉改」。有飞轮后，循环是机械的：
    数据快照 → KPI 达成率 → 假设裁决 → 能力缺口排名 → 下一步建议 → 记录决策
下一次循环读上一次的决策，于是能看出"改了什么、有没有用"。

## 四层状态（都落 JSON，可追溯）
- `state.json`        KPI 定义 + 假设台账 + 决策日志 + 能力缺口
- `snapshot-<日期>.json` 当期数据快照（每次跑都新增，构成时间序列）
- `hypotheses.json`   待验假设（每个都有可证伪的判据）
- `decisions.jsonl`   决策流水（谁改了什么、依据哪条数据）

## 用法
  python3 scripts/metrics/flywheel.py snapshot     # 抓当期数据 + 更新 KPI 现值
  python3 scripts/metrics/flywheel.py evaluate     # 用新数据裁决假设
  python3 scripts/metrics/flywheel.py gaps         # 按 KPI 缺口排能力优先级
  python3 scripts/metrics/flywheel.py propose      # 生成下一轮建议（含"需要新建什么"）
  python3 scripts/metrics/flywheel.py status       # 一屏总览
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

WS = "/Users/kerrychu/anari-charge-website"
FW = os.path.join(WS, "08-execution", "flywheel")
STATE = os.path.join(FW, "state.json")
HYPO = os.path.join(FW, "hypotheses.json")
DECISIONS = os.path.join(FW, "decisions.jsonl")

# ---------------------------------------------------------------- 口径常量（2026-11-09）
# 为什么改（别回退）：本轮飞轮复审判定 C.social_drafts_ready 与 B.high_intent_conversations
# 的**度量口径错配**，用户 2026-11-09 裁定「按新口径保留，不删除」。具体：
#  · C.social_drafts_ready：Quora 自 2026-11-08 起已获直发授权（R6 批量授权），
#    它的待发件不需要人工确认 → 再算进"待人工确认草稿数"就是虚高；
#  · B.high_intent_conversations：只靠人手填 conversations.jsonl，实际从未有人填
#    → 恒 0 被误判"落后"，真相是**不可测** → 改为自动源优先 + 人工兜底。
# 若看到这里被改回"全部 pending 草稿"或"只读 conversations.jsonl"，是被回退了。
AUTHORIZED_CHANNELS = {"quora"}       # 已授权直发、无需逐条人工确认的渠道
AUTHORIZED_SINCE = "2026-11-08"       # Quora 直发授权生效日


def today():
    return dt.date.today().isoformat()


def load(p, default):
    if not os.path.exists(p):
        return default
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- 数据抓取
def gsc_latest():
    """取**日期最新**的 GSC 拉数文件。

    2026-11-22 修复（真实事故）：旧实现用 `sorted(glob(...))[-1]` 按文件名字母序取，
    而 `gsc-cannibal-20261110.json` 里 "c" > "2"，于是从 11-10 起一直被当成"最新"，
    A.org_impressions_28d / A.org_clicks_28d 冻在 3502 / 30 整整 12 天（真实值 6223 / 44）。
    现在只认文件名里的 8 位日期，取最大；没有日期的文件（如 cannibal 分析）直接排除。
    """
    import re as _re
    best, best_d = None, ""
    for f in glob.glob(os.path.join(WS, "08-execution", "gsc-*.json")):
        m = _re.search(r"gsc-(\d{8})\.json$", os.path.basename(f))
        if not m:
            continue
        if m.group(1) > best_d:
            best, best_d = f, m.group(1)
    return json.load(open(best, encoding="utf-8")) if best else None


def sitemap_count():
    """页面数要反映**线上状态**，不是本地检出分支的状态。

    本地镜像会切到各种分支（chore/content/seo），sitemap.xml 随之变化。
    若直接读工作区，同一个 KPI 在不同分支上会给出不同数字 → 飞轮数据失真。
    所以优先读 origin/main 的版本（= 线上已合并状态），读不到才回退工作区。
    """
    repo = os.path.join(WS, "06-site", "anari-new-site")
    try:
        import subprocess
        out = subprocess.run(["git", "-C", repo, "show", "origin/main:site/sitemap.xml"],
                             capture_output=True, text=True, timeout=20)
        if out.returncode == 0 and out.stdout:
            return out.stdout.count("<loc>")
    except Exception:  # noqa: BLE001
        pass
    p = os.path.join(repo, "site", "sitemap.xml")
    if os.path.exists(p):
        return open(p, encoding="utf-8").read().count("<loc>")
    return None


def opportunity():
    p = os.path.join(WS, "08-execution", "dashboard", "opportunity-rank.json")
    return load(p, None)


def outbound_stats():
    """只看营销线（MKT-OUTREACH-*），SDR 一律不碰。"""
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "outbound"))
        import instantly_client as ic
    except Exception:  # noqa: BLE001
        return {"error": "instantly_client 不可用"}
    try:
        camps = [c for c in ic.list_campaigns()
                 if (c.get("name") or "").startswith("MKT-OUTREACH")]
        rows = {c.get("campaign_id"): c for c in (ic.analytics() or [])}
        leads = sent = replies = 0
        for c in camps:
            items = (ic.call("/leads/list", "POST",
                             {"campaign": c.get("id"), "limit": 100}).get("items") or [])
            leads += len(items)
            a = rows.get(c.get("id"), {})
            sent += int(a.get("emails_sent_count") or 0)
            replies += int(a.get("reply_count_unique") or 0)
        return {"campaigns": len(camps), "leads": leads, "sent": sent, "replies": replies,
                "reply_rate_pct": round(replies / sent * 100, 2) if sent else None}
    except SystemExit as e:  # noqa: BLE001
        return {"error": str(e)[:200]}


def pool_stats():
    p = os.path.join(WS, "08-execution", "marketing-outbound", "prospect-pool.jsonl")
    if not os.path.exists(p):
        return {"total": 0, "ready": 0}
    rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    return {"total": len(rows),
            "ready": sum(1 for r in rows if r.get("status") == "ready"),
            "loaded": sum(1 for r in rows if r.get("status") == "loaded")}


def geo_stats():
    """geo-citations.json 既可能是 {"rows":[...]} 也可能是裸数组，两种都兼容。"""
    p = os.path.join(WS, "08-execution", "geo", "geo-citations.json")
    d = load(p, None)
    if d is None:
        return {"checked": 0, "cited": 0, "layer": None}
    rows = d.get("rows") if isinstance(d, dict) else d
    rows = rows or []
    return {"checked": len(rows),
            "cited": sum(1 for r in rows if r.get("cited")),
            "layer": d.get("layer") if isinstance(d, dict) else "unknown"}


def ga4_proxy():
    """D1 拿不到时的**代理口径**：GA4 前端事件。

    明确标注为代理 —— 它包含测试提交，不是真实询盘数。
    但"完全没有数"和"有个会骗人的数"，对 Pod B 的可管理性差别很大：
    前者无法判断方向，后者至少能看趋势（并在事件归零时立刻发现问题）。
    """
    g = gsc_latest()
    if not g:
        return {"available": False, "reason": "无 GSC/GA4 数据文件"}
    ev = {}
    for e in (g.get("ga4_events") or []):
        if isinstance(e, dict) and e:
            ev[list(e.keys())[0]] = list(e.values())[0]
    return {"available": bool(ev), "events": ev,
            "generate_lead": ev.get("generate_lead"),
            "form_submit": ev.get("form_submit"),
            "form_start": ev.get("form_start"),
            "note": "代理口径：GA4 事件含测试提交，真实询盘以 D1 为准"}


def d1_inquiries():
    """询盘唯一真实口径：D1 submissions。

    2026-11-07 起可用（wrangler OAuth 指向正确账号 db81cefb…）。
    自动回退顺序：OAuth → API token。
    """
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
        import d1_query as d1q
    except Exception as e:  # noqa: BLE001
        return {"available": False, "reason": "d1_query 不可用: %s" % e}
    try:
        rows = d1q.query(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN consent=1 THEN 1 ELSE 0 END) AS consent_1, "
            "SUM(CASE WHEN consent=0 THEN 1 ELSE 0 END) AS consent_0, "
            "SUM(CASE WHEN status='stored' THEN 1 ELSE 0 END) AS stored, "
            "SUM(CASE WHEN status='sent' THEN 1 ELSE 0 END) AS sent, "
            "SUM(CASE WHEN status='dead' THEN 1 ELSE 0 END) AS dead "
            "FROM submissions")
        r = rows[0] if rows else {}
        try:
            d1q.cache_put("counts", rows)      # 成功时留一份缓存，供卡住时降级
        except Exception:  # noqa: BLE001
            pass
        return {"available": True, "count": r.get("total", 0),
                "consent_1": r.get("consent_1") or 0,
                "consent_0": r.get("consent_0") or 0,
                "stored": r.get("stored") or 0,
                "sent": r.get("sent") or 0,
                "dead": r.get("dead") or 0,
                "source": "D1 submissions（wrangler OAuth）"}
    except (Exception, SystemExit) as e:  # noqa: BLE001  —— 含 subprocess.TimeoutExpired：wrangler 卡住不能拖垮看板；
        # 2026-11-27：d1_query 的凭证失败是 raise SystemExit（BaseException），原先接不住 → 软门禁直接崩。
        # 这里按「D1 不可用」降级：能用缓存就用缓存并标 stale，否则 available=False，让 evaluate 继续跑。
        # 降级：用上一次成功的缓存（标明时间，不假装是实时值）
        try:
            import d1_query as _d1q
            c = _d1q.cache_get("counts")
            if c:
                rows = c.get("rows") or []
                r = rows[0] if rows else {}
                return {"available": True, "stale": True,
                        "source": "cache@%s（本次查询失败：%s）" % (c.get("at"), type(e).__name__),
                        "count": r.get("total") or 0,
                        "consent_1": r.get("consent_1") or 0,
                        "consent_0": r.get("consent_0") or 0,
                        "stored": r.get("stored") or 0,
                        "sent": r.get("sent") or 0,
                        "dead": r.get("dead") or 0}
        except Exception:  # noqa: BLE001
            pass
        return {"available": False, "reason": "%s: %s" % (type(e).__name__, str(e)[:180])}


def _parse_dt(v):
    """把 Brevo 可能给的时间值（ISO 字符串 / epoch 秒 / epoch 毫秒）解析成 UTC datetime。"""
    import datetime as _dt
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)) or (isinstance(v, str) and v.strip().isdigit()):
        try:
            ts = float(v)
        except Exception:  # noqa: BLE001
            return None
        if ts > 1e11:                      # 毫秒时间戳
            ts /= 1000.0
        try:
            return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc)
        except Exception:  # noqa: BLE001
            return None
    try:
        d = _dt.datetime.fromisoformat(str(v).strip().replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None
    return d if d.tzinfo else d.replace(tzinfo=_dt.timezone.utc)


def _deal_created_at(deal):
    """尽量从 Brevo deal 里取创建时间，返回 (datetime|None, 字段名|None)。

    `/v3/crm/deals` 的返回里 created_at 落在哪里没有公开契约保证（顶层 / attributes /
    驼峰都可能），所以逐个候选尝试；都不认识就返回 None，上层据此判"无日期"而**不是猜**。
    """
    at = deal.get("attributes") or {}
    for field, v in (("created_at", deal.get("created_at")),
                     ("createdAt", deal.get("createdAt")),
                     ("attributes.created_at", at.get("created_at")),
                     ("attributes.createdAt", at.get("createdAt")),
                     ("created", deal.get("created")),
                     ("attributes.created", at.get("created"))):
        got = _parse_dt(v)
        if got is not None:
            return got, field
    return None, None


def _manual_high_intent():
    """人工台账 conversations.jsonl（D1 之外对话的兜底来源）。

    available 只表示**台账文件在**；count 是真实登记条数（空文件 = 0 条登记，不是假 0）。
    """
    import datetime as _dt
    path = os.path.join(WS, "08-execution", "inquiry", "conversations.jsonl")
    if not os.path.exists(path):
        return {"available": False, "count": None, "reason": "尚无 conversations.jsonl"}
    cut = _dt.date.today() - _dt.timedelta(days=30)
    n = 0
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
            d = _dt.date.fromisoformat(str(r.get("date") or "")[:10])
        except Exception:  # noqa: BLE001
            continue
        if d >= cut:
            n += 1
    return {"available": True, "count": n, "reason": ""}


def _brevo_high_intent():
    """Brevo CRM deals → 近 30 天、**非 D1 同步**的高意向商机数（自动源）。

    排重逻辑：brevo_crm.py 推送时把 D1 的 submission_id 写进 deal_description，
    所以带 `submission_id=` / `lead_lifecycle` 标记的 deal 视为"已在 B.inquiries 计过"
    → 排除并记 excluded_from_d1，避免同一个询盘被算两次。
    """
    import datetime as _dt
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
        import brevo_crm as bc
    except Exception as e:  # noqa: BLE001
        return {"available": False, "reason": "brevo_crm 不可用: %s: %s" % (type(e).__name__, str(e)[:120])}
    try:
        deals = bc.all_deals()
    except SystemExit as e:      # brevo_crm 用 SystemExit 报"缺 key / HTTP 失败"
        return {"available": False, "reason": "Brevo API 不可用: %s" % str(e)[:160]}
    except Exception as e:  # noqa: BLE001
        return {"available": False, "reason": "%s: %s" % (type(e).__name__, str(e)[:160])}

    cut = _dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=30)
    counted = excluded = undated = 0
    for d in deals:
        at = d.get("attributes") or {}
        desc = str(at.get("deal_description") or "")
        name = str(at.get("deal_name") or d.get("name") or "")
        blob = (desc + "\n" + name).lower()
        if bc.sid_of(d) or "submission_id=" in blob or "lead_lifecycle" in blob:
            excluded += 1
            continue
        when, _field = _deal_created_at(d)
        if when is None:
            undated += 1
            continue
        if when >= cut:
            counted += 1
    base = {"total": len(deals), "excluded_from_d1": excluded, "undated": undated}
    if not deals:
        # API 通、确实是空表 → 真实的 0（不是"拿不到"）
        return dict(base, available=True, count_30d=0, reason="")
    if undated == len(deals):
        # 有 deal 但取不到任何日期 → 不做 30 天过滤，直接报不可测（不猜）
        return dict(base, available=False, count_30d=None,
                    reason="Brevo 有 %d 个 deal，但返回里取不到 created_at → 无法按 30 天过滤（不猜）" % len(deals))
    return dict(base, available=True, count_30d=counted, reason="")


def high_intent_conversations():
    """高意向对话（近 30 天，D1 之外）——**自动采集优先，人工台账兜底**。

    2026-11-09 口径改造（用户裁定「按新口径保留，不删除」）：
    - 旧口径只读 `08-execution/inquiry/conversations.jsonl` 的人工登记。实际没有任何人
      往里面写 → 恒 0，看起来"落后"，真相是**不可测**（度量口径错配）。
    - 新口径：① Brevo CRM deals 近 30 天（自动源，销售真实在用的界面）；
              ② Brevo 不可用 → 退回人工台账。
              ③ 两路都不可用 → available=False / count_30d=None / reason 写明原因，
                 让飞轮判 no_data 而不是 behind。**绝不写 0 冒充有数据。**
    - D1 账本同步来的商机（带 submission_id= 标记）排除，记 excluded_from_d1，
      否则与 B.inquiries 重复计数。
    - caveat：Brevo 里"无 submission_id 标记"的 deal 才被算作 D1 之外 → 人工在 UI 手建
      时若漏标会**高估**（上限估计）；WhatsApp/直邮/来电没进 CRM 时会**低估**。
      所以这是约值，判定达标前需人工复核。
    """
    manual = _manual_high_intent()
    bv = _brevo_high_intent()
    out = {
        "available": False,
        "count_30d": None,
        "source": "none",
        "manual_count": manual.get("count"),
        "manual_available": manual.get("available"),
        "brevo_deals_30d": bv.get("count_30d"),
        "brevo_total": bv.get("total"),
        "excluded_from_d1": bv.get("excluded_from_d1"),
        "undated_deals": bv.get("undated"),
        "reason": "",
        "caveat": "",
    }
    if bv.get("available"):
        out.update(available=True, count_30d=bv.get("count_30d"),
                   source="Brevo CRM deals（近30天，已排除 D1 同步）")
        out["caveat"] = ("Brevo 中无 submission_id 标记的 deal 视为 D1 之外：人工手建漏标会高估，"
                         "未进 CRM 的 WhatsApp/直邮/来电会低估 → 约值，达标前需人工复核")
        if manual.get("available") and (manual.get("count") or 0) > (bv.get("count_30d") or 0):
            out["caveat"] += "；人工台账另有 %s 条未计入（Brevo 优先）" % manual.get("count")
        if bv.get("undated"):
            out["caveat"] += "；%d 个 deal 无日期未计入" % bv.get("undated")
    elif manual.get("available"):
        out.update(available=True, count_30d=manual.get("count"),
                   source="08-execution/inquiry/conversations.jsonl（人工台账；Brevo 不可用兜底）")
        out["reason"] = "Brevo 不可用：%s；已退回人工台账" % (bv.get("reason") or "未知")
    else:
        out["reason"] = "两路都不可用：Brevo=%s；人工台账=%s" % (
            bv.get("reason") or "未知", manual.get("reason") or "未知")
    return out


def inquiry_alert_latency():
    """询盘告警延迟：从提交落库到**任一通道首次通知**的时长（小时）。

    2026-11-12 口径修正（重要）：
    - 旧口径只数 `08-execution/inquiry/alerts-*.jsonl`，那是 **4 次/天的人工巡检档**。
      巡检间隔本身在夜间有 ~12 小时空档，于是把「等档位」当成了「告警慢」——
      实测 9.46h 里大部分是巡检节奏，不是通知通道。
    - 真实第一通知通道：Worker 落库后写 D1 `outbox(kind='notify')` → Brevo 即时邮件。
      实测 Novekta 那条：submission 19:12:06.497Z → outbox sent_at 19:12:09.345Z = **2.8 秒**。
    - 新口径 = **多通道取最早**：① outbox notify ② 巡检 alerts 日志。每条询盘取最早一次，
      并记录用了哪个通道、是否超 4h 目标。
    - 诚实边界：n<3 时不下结论（本工作区既有纪律），返回里带 caveat。
    """
    import datetime as _dt

    def _p(v):
        if not v:
            return None
        try:
            d = _dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        except Exception:  # noqa: BLE001
            return None
        return d if d.tzinfo else d.replace(tzinfo=_dt.timezone.utc)

    # ① 主通道：D1 submissions × outbox(kind=notify)
    subs, chans = {}, {}
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
        import d1_query as d1q
        rows = d1q.query(
            "SELECT s.submission_id AS sid, s.created_at AS sub_at, "
            "o.sent_at AS o_sent, o.created_at AS o_created, o.status AS o_status "
            "FROM submissions s LEFT JOIN outbox o "
            "ON o.submission_id = s.submission_id AND o.kind = 'notify' "
            "ORDER BY s.created_at DESC LIMIT 50")
        for r in rows:
            sid = r.get("sid")
            if not sid:
                continue
            subs.setdefault(sid, _p(r.get("sub_at")))
            t = _p(r.get("o_sent")) or _p(r.get("o_created"))
            if t and (r.get("o_status") in (None, "sent", "pending", "retry")):
                chans.setdefault(sid, []).append(("outbox_notify", t))
    except (Exception, SystemExit):  # noqa: BLE001 —— d1_query 凭证失败是 SystemExit，接不住会崩整个 evaluate
        pass

    # ② 兜底：4×/天巡检日志
    import glob as _glob
    for f in sorted(_glob.glob(os.path.join(WS, "08-execution", "inquiry", "alerts-*.jsonl")))[-30:]:
        try:
            for line in open(f, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if r.get("type") != "new":
                    continue
                sid, c, a = r.get("submission_id"), _p(r.get("created_at")), _p(r.get("alert_at"))
                if sid and c and a:
                    subs.setdefault(sid, c)
                    chans.setdefault(sid, []).append(("monitor_alert", a))
        except Exception:  # noqa: BLE001
            continue

    items = []
    for sid, c in subs.items():
        if not c or not chans.get(sid):
            continue
        chan, t = min(chans[sid], key=lambda x: x[1])
        h = (t - c).total_seconds() / 3600.0
        if h < 0:                      # 时钟/时区异常，跳过而不是记负数
            continue
        items.append({"submission_id": sid, "created_at": c.isoformat(),
                      "first_notice_at": t.isoformat(), "channel": chan,
                      "latency_h": round(h, 3),
                      "over_target": h > 4.0})
    if not items:
        return {"available": False, "reason": "尚无询盘通知记录（D1 无询盘或 outbox 无 notify）"}

    vals = [i["latency_h"] for i in items]
    by_ch = {}
    for i in items:
        by_ch[i["channel"]] = by_ch.get(i["channel"], 0) + 1
    out = {"available": True,
           "avg_h": round(sum(vals) / len(vals), 2),
           "max_h": round(max(vals), 2),
           "min_h": round(min(vals), 2),
           "n": len(items),
           "over_target": sum(1 for i in items if i["over_target"]),
           "by_channel": by_ch,
           "source": "多通道取最早：D1 outbox(kind=notify) ∪ 巡检 alerts 日志",
           "items": items}
    if len(items) < 3:
        out["caveat"] = "n=%d <3，样本不足，均值不作考核结论（团队既有纪律）" % len(items)
    return out


def outcome_goals():
    """结果目标（R18 2026-12-15 起）：读 ops/goal-activation.json。

    为什么必须进飞轮：活动 KPI（页数/收录/发稿）在 12-15 一周仍然全绿，
    而周曝光 3910→3199、周点击 23→11 —— 飞轮不能用绿灯掩盖结果下滑。
    """
    p = os.path.join(WS, "ops", "goal-activation.json")
    d = load(p, None)
    if not d or not d.get("goals"):
        return {"available": False}
    return {"available": True, "as_of": d.get("as_of"), "window": d.get("window"),
            "goals": {g.get("id"): {"metric": g.get("metric"), "value": g.get("value"),
                                    "prev": g.get("prev"), "status": g.get("status"),
                                    "stop_line": g.get("stop_line"),
                                    "recovery_line": g.get("recovery_line")}
                      for g in d.get("goals") or []}}


def index_coverage():
    """收录覆盖（GSC URL Inspection API 结果，样本或全量）。

    这是 Pod A 唯一能证明"页面工厂真的起作用"的直接指标 —— 页面数不等于被收录页数。
    数据由 `scripts/index_coverage.py` 产出；此处只读取最新一份。
    """
    import glob as _glob
    # 只信 scope=full 的那份。2026-11-07 踩过：我写了一份 20 条的抽检文件，
    # 按 mtime 取最新会让 KPI 变成"20 条样本的收录率"，看起来像全站数据。
    # 没有 scope 字段的历史文件按文件名判断（含 full）。
    cand = _glob.glob(os.path.join(WS, "08-execution", "tech", "index-coverage*.json"))
    if not cand:
        return {"available": False, "reason": "尚无 index-coverage*.json（跑 index_coverage.py）"}

    def is_full(path):
        d = load(path, None) or {}
        scope = d.get("scope")
        if scope == "full":
            return True
        # 2026-11-26：index_coverage.py 的 --scope 默认值是 partial，而 R2 档位的提示词
        # 不带 --scope → R2 真正跑的全站审计被这里判为"样本"丢掉，KPI 于是停在上一份手工
        # full 文件（11-23 的数字冻了 3 天，sitemap 却从 293 涨到 312）。
        # 判定改为看**实际覆盖**：检查了站点 ≥90% 的 URL 就是实质全量。
        if scope:
            try:
                insp, total = int(d.get("inspected") or 0), int(d.get("sitemap_urls") or 0)
                return total > 0 and insp >= 0.9 * total
            except Exception:  # noqa: BLE001
                return False
        return "full" in os.path.basename(path)

    full = [f for f in cand if is_full(f)] or sorted(cand, key=lambda f: os.path.getmtime(f))[-1:]
    # 2026-12-18 事故：3 条 spot-check 也写成 scope=full（restored3-20261218.json）→ 按 mtime 被当成
    # 全站审计，KPI 在 100.0 与 66.7 之间跳。规则：sitemap_urls 必须 ≥ 最大候选的 90% 才算全站。
    def _size(p):
        x = load(p, None) or {}
        return int(x.get("sitemap_urls") or x.get("inspected") or 0)
    _ref = max([_size(p) for p in full] or [0])

    def _self_ok(p):
        x = load(p, None) or {}
        tot = int(x.get("sitemap_urls") or 0)
        insp = int(x.get("inspected") or 0)
        # 站点 sitemap 因 noindex 从 414 缩到 313（2026-12-18）——所以不能要求 ≥ 历史最大，
        # 只要求「不是小样本」：≥ 历史最大的 50%，且自己检查了本人 sitemap 的 ≥90%。
        return tot > 0 and tot >= 0.5 * _ref and insp >= 0.9 * tot
    _big = [p for p in full if _self_ok(p)]
    files = sorted(_big or full, key=lambda f: os.path.getmtime(f))
    d = load(files[-1], None) or {}
    inspected = int(d.get("inspected") or 0)
    # 2026-12-07 事故：审计脚本换成新 schema（summary.by_verdict / results），旧读取只认
    # verdict_dist → PASS 数被读成 0，KPI 从 94.0 掉到 0.0，看起来像"收录崩了"。
    # 规则：取不到 PASS 数就返回 None（→ no_data），**绝不把"读不到"写成 0**。
    passed = None
    dist = d.get("verdict_dist") or {}
    if dist.get("PASS") is not None:
        passed = int(dist.get("PASS") or 0)
    else:
        byv = ((d.get("summary") or {}).get("by_verdict")) or {}
        if byv.get("PASS") is not None:
            passed = int(byv.get("PASS") or 0)
        elif d.get("results"):
            passed = sum(1 for r in d["results"] if (r.get("verdict") or "") == "PASS")
    return {"available": inspected > 0,
            "file": os.path.basename(files[-1]),
            "inspected": inspected,
            "indexed": passed,
            "indexed_pct": (round(passed / inspected * 100, 1)
                            if (inspected and passed is not None) else None),
            "coverage_dist": d.get("coverage_dist") or ((d.get("summary") or {}).get("by_coverage")),
            "sitemap_urls": d.get("sitemap_urls")}


def referring_domains():
    """引用域（真实外链验证过的唯一域名数）。

    与 GEO 引用不同：这里只算**真的链到我们**的页面，逐页抓取验证。
    台账由 `scripts/metrics/referring_domains.py` 维护（add / verify / report）。
    """
    p = os.path.join(WS, "08-execution", "backlink", "referring-domains.json")
    d = load(p, None)
    if not d:
        return {"available": False, "reason": "尚无 referring-domains.json"}
    rows = d.get("rows") or []
    active = [r for r in rows if r.get("status") == "active"]
    follow = [r for r in active if (r.get("result") or {}).get("rel") != "nofollow"]
    return {"available": True,
            "entries": len(rows),
            "active": len(active),
            "domains": len({r["domain"] for r in active}),
            "follow_domains": len({r["domain"] for r in follow})}


def geo_ai_stats():
    """AI 引擎层的 GEO 可见度（Perplexity 等真实回答里是否引用我们）。

    与 search_proxy 层的区别：搜索结果是"排名位次"，AI 答案是"是否被当成来源引用"。
    GEO 的目标是后者，所以有 AI 层数据时 KPI 用 AI 层。
    """
    p = os.path.join(WS, "08-execution", "geo", "geo-citations-ai.json")
    d = load(p, None)
    if not d:
        return {"available": False, "reason": "尚无 geo-citations-ai.json"}
    rows = d.get("rows") or []
    cited_now = sum(1 for r in rows if r.get("cited"))

    # 2026-11-22 修复：AI 引用是**单次采样**，波动极大（11-16 记 4，11-20 记 0）。
    # 旧实现直接取最近一次 → KPI 在 4 和 0 之间跳，H-08 因此被误判为"确认后又崩"。
    # 现在维护 run 历史，KPI 取最近 3 次采样的**中位数**；不足 2 次只报观测值。
    hist_p = os.path.join(WS, "08-execution", "geo", "geo-citations-ai-history.jsonl")
    # 2026-12-02：历史只存了计数，导致 11-26 唯一一次「被引 1」无法归属到查询（细节已被覆盖）。
    # 现在同时存每个查询的被引状态，便于事后做相关性分析（GEO 8 周验证协议需要）。
    run = {"checked_at": d.get("checked_at"), "engine": d.get("engine"),
           "checked": len(rows), "cited": cited_now,
           "per_query": [{"q": r.get("q"), "cluster": r.get("cluster"),
                          "cited": bool(r.get("cited")), "mentioned": bool(r.get("mentioned")),
                          "sources": r.get("sources") or r.get("cited_sources") or []}
                         for r in rows]}
    runs = []
    try:
        if os.path.exists(hist_p):
            for line in open(hist_p, encoding="utf-8"):
                line = line.strip()
                if line:
                    try:
                        runs.append(json.loads(line))
                    except Exception:  # noqa: BLE001
                        continue
        if not runs or runs[-1].get("checked_at") != run["checked_at"]:
            runs.append(run)
            with open(hist_p, "a", encoding="utf-8") as f:
                f.write(json.dumps(run, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass

    tail = runs[-3:]
    vals = sorted(r.get("cited") or 0 for r in tail)
    cited = vals[len(vals) // 2] if len(vals) >= 2 else cited_now
    return {"available": bool(rows), "engine": d.get("engine"),
            "checked": len(rows), "cited": cited, "cited_last": cited_now,
            "runs_used": len(tail), "recent_runs": [r.get("cited") for r in tail],
            "method": "median of last 3 runs" if len(vals) >= 2 else "single run",
            "checked_at": d.get("checked_at")}


def internal_health():
    """内链健康度：孤儿页数（站内入链为 0 的页面）。

    数据源是站仓库里的 `scripts/audit-inbound-links.js --json`（CI 里同一条门禁）。
    内链一直有工作流但没有 KPI —— 没有指标的工作流等于没人管。
    """
    import subprocess
    repo = os.path.join(WS, "06-site", "anari-new-site")
    try:
        out = subprocess.run(["node", "scripts/audit-inbound-links.js", "--json"],
                             cwd=repo, capture_output=True, text=True, timeout=90).stdout
        d = json.loads(out[:out.rindex("}") + 1])
        fams = d.get("families") or []
        return {"available": True, "orphans": len(d.get("orphans") or []),
                "families": len(fams),
                "min_inbound": min([f.get("inbound", 0) for f in fams], default=None)}
    except Exception as e:  # noqa: BLE001
        return {"available": False, "reason": "%s: %s" % (type(e).__name__, str(e)[:120])}


def _draft_channel(path):
    """草稿的渠道标记：approval.py 约定文件首行是 JSON meta（含 platform）。

    取不到/不是 JSON → 返回 "unmarked"（老格式草稿）。不能因为格式老就悄悄丢掉。
    """
    try:
        with open(path, encoding="utf-8") as f:
            first = f.readline().strip()
    except Exception:  # noqa: BLE001
        return "unmarked"
    try:
        meta = json.loads(first)
    except Exception:  # noqa: BLE001
        return "unmarked"
    if not isinstance(meta, dict):
        return "unmarked"
    ch = str(meta.get("platform") or meta.get("channel") or "").strip().lower()
    return ch or "unmarked"


def social_posts():
    """近 30 天社媒/社区实际发布数 + 待人工确认草稿数（仅未授权渠道）。

    2026-11-09 口径改造（用户裁定「按新口径保留，不删除」）：
    - `drafts_ready`（KPI C.social_drafts_ready）旧口径数 pending/ 下**全部** *.md。
      但 Quora 自 2026-11-08 起已获直发授权（R6 批量授权），Quora 待发件不需要人工确认
      → 继续计入就是口径错配（数值虚高，还激励继续写 Quora 草稿）。
      新口径只数**未授权渠道**的待确认草稿，附 by_channel 明细；被排除的记在
      excluded_authorized 里（含说明，便于复核）。
    - 渠道取自草稿首行 JSON meta 的 platform（approval.py 的写入格式）；
      无 meta 的老草稿按 "unmarked" 计入（宁多不少，不能因格式悄悄漏计）。

    发布数口径不变：Quora/Reddit 以 quora-log.jsonl 为准（有 permalink 才算发布）；
    LinkedIn 等以 08-execution/social/*-dispatch.md 为准（当前无自动记录 → 只数文件）。
    """
    import datetime as _dt
    cut = _dt.date.today() - _dt.timedelta(days=30)
    n = 0
    details = {}
    log = os.path.join(WS, "08-execution", "community", "quora-log.jsonl")
    if os.path.exists(log):
        for line in open(log, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if r.get("status") != "published":
                continue
            try:
                d = _dt.date.fromisoformat((r.get("date") or "")[:10])
            except Exception:  # noqa: BLE001
                continue
            if d >= cut:
                n += 1
        details["quora"] = n
    pend = os.path.join(WS, "08-execution", "community", "pending")
    files = sorted(f for f in os.listdir(pend) if f.endswith(".md")) if os.path.isdir(pend) else []
    by_channel, excl_by_channel, excl_files = {}, {}, []
    for fn in files:
        ch = _draft_channel(os.path.join(pend, fn))
        if ch in AUTHORIZED_CHANNELS:
            excl_by_channel[ch] = excl_by_channel.get(ch, 0) + 1
            excl_files.append(fn)
            continue
        by_channel[ch] = by_channel.get(ch, 0) + 1
    drafts_ready = sum(by_channel.values())
    details["pending_total"] = len(files)
    return {"available": True, "posts_30d": n, "drafts_ready": drafts_ready,
            "details": details,
            "by_channel": by_channel,
            "excluded_authorized": {
                "count": sum(excl_by_channel.values()),
                "by_channel": excl_by_channel,
                "files": excl_files,
                "note": "已授权直发渠道（%s，自 %s 起）不需逐条人工确认 → 不计入待确认草稿" % (
                    "/".join(sorted(AUTHORIZED_CHANNELS)), AUTHORIZED_SINCE)}}


# ---------------------------------------------------------------- 语种需求（2026-11-09 补的计量缺口）
# 为什么加：2026-11-09 做 RU/ES 诊断时发现"没有任何 KPI 能回答某个语种有没有需求"，
# 结论只能靠一次性 join，下一轮无法复现 → 按「计量缺口优先于能力缺口」补三个口子：
#   ① 需求：非英语查询的展示量（按语言拆）
#   ② 捕获：/ru /es 页自身的自然搜索展示（只从 GSC 页面维度取，免费）
#   ③ 使用：/ru /es 的 GA4 session（全渠道，带缓存，别每次命令都打 API）
LOCALE_PREFIX = {"ru": ("/ru",), "es": ("/es",)}
LOCALE_SESSION_CACHE = os.path.join(WS, "08-execution", "metrics", "ga4-locale-cache.json")
LOCALE_CACHE_TTL_H = 6

# 按文字体系判语种（可靠，不猜）；拉丁字母的非英语只能靠词表启发（标注 heuristic）。
_SCRIPT_RANGES = [
    ("ru", r"[\u0400-\u04FF]"),            # 西里尔
    ("he", r"[\u0590-\u05FF]"),            # 希伯来（以色列是 ICP 市场）
    ("ar", r"[\u0600-\u06FF]"),            # 阿拉伯
    ("zh", r"[\u4e00-\u9fff]"),
    ("ja", r"[\u3040-\u30ff]"),
    ("ko", r"[\uac00-\ud7af]"),
    ("el", r"[\u0370-\u03FF]"),
    ("th", r"[\u0E00-\u0E7F]"),
    ("hi", r"[\u0900-\u097F]"),
]
# 拉丁字母非英语：**宁可漏报，不可虚高**。只认"强特征词"（不在英文里出现的那种）+
# 有变音符；或 ≥2 个强特征词。第一版把 anariev.com 判成葡语（因为 "com"）、
# 把 "residential ev installation roi" 判成法语（because "installation"）——所以词表
# 剔掉了所有与英文重叠的词（installation/service/para/com/guide/...）。
_LATIN_STRONG = {
    "es": r"(c[oó]mo|cu[aá]nto|cu[aá]nta|precio|estaci[oó]n|cargador|bater[ií]a|instalaci[oó]n|d[oó]nde|mejor|gu[ií]a|cu[aá]l|recarga|carga\b|cargan)",
    "pt": r"(quanto|pre[cç]o|esta[cç][aã]o|carregador|bateria|instala[cç][aã]o|melhor|guia|recarga|carregamento|ponto de|fornecedor)",
    "fr": r"(combien|borne de recharge|recharge|entreprise|meilleur|pourquoi|comment installer)",
    "de": r"(wieviel|ladeger[aä]t|ladeinfrastruktur|unternehmen|preisvergleich|wie funktioniert)",
}
_DIACRITIC = r"[áéíóúñãõçàèêôûäöüßâîù]"


def _is_operator_query(s):
    """GSC 会把我们自己/工具发起的检索式也记成 query（如 "x" -site:...）。这些不是用户需求。"""
    low = s.lower()
    return ("-site:" in low) or low.startswith('"') or (" or " in low and "site:" in low)


def detect_query_language(q):
    """返回 (lang, method)。method: 'script'（可靠）/ 'latin-strong'（窄口径）/ None。

    设计原则：拉丁字母的误判会直接污染 KPI，所以只认窄口径强特征 + 变音符；
    拿不准就返回 None（当英文/未知），宁可漏报。
    """
    s = (q or "").strip()
    if not s or _is_operator_query(s):
        return None, None
    for lang, pat in _SCRIPT_RANGES:
        if re.search(pat, s):
            return lang, "script"
    low = s.lower()
    for lang in ("pt", "es", "fr", "de"):     # pt 先：'carga' 两语共用，pt 独有词更具体
        if re.search(_LATIN_STRONG[lang], low):
            return lang, "latin-strong"
    return None, None


def locale_of(path):
    """'/ru/agents/' → 'ru'；'/rules' 不会被误判成 ru。"""
    p = (path or "").split("?")[0]
    for loc in LOCALE_PREFIX:
        if p == "/" + loc or p.startswith("/" + loc + "/"):
            return loc
    return None


def non_english_demand():
    """非英语查询的可归因展示（28 天窗口，来自 GSC 查询维度）。

    口径警告：低流量站 GSC 会把约 60% 展示匿名化，查询维度是**下限**，不是总量。
    用途只有两个：① 有没有非英语需求；② 需求落在哪种语言。不能用来算总量。
    """
    g = gsc_latest()
    if not g:
        return {"available": False, "reason": "无 gsc-*.json"}
    rows = g.get("queries") or []
    by_lang, detail = {}, []
    total = 0
    for r in rows:
        q = r.get("query") or ""
        lang, method = detect_query_language(q)
        if not lang:
            continue
        imp = int(r.get("impressions") or 0)
        total += imp
        d = by_lang.setdefault(lang, {"queries": 0, "impressions": 0, "best_position": None,
                                      "methods": set()})
        d["queries"] += 1
        d["impressions"] += imp
        d["methods"].add(method)
        pos = r.get("position")
        if pos is not None:
            d["best_position"] = pos if d["best_position"] is None else min(d["best_position"], pos)
        detail.append({"query": q, "lang": lang, "method": method,
                       "impressions": imp, "position": round(pos, 1) if pos is not None else None})
    for v in by_lang.values():
        v["methods"] = sorted(v["methods"])
    return {"available": bool(rows),
            "window": g.get("window"),
            "impressions_lower_bound": total,
            "by_language": by_lang,
            "queries": sorted(detail, key=lambda x: -x["impressions"])[:40],
            "note": "查询维度因 GSC 匿名化丢约 60% 展示 → 这是下限；只判有无与语种，不算总量"}


def locale_organic():
    """/ru /es 页自身的自然搜索表现（GSC 页面维度，免费，无额外 API 调用）。"""
    g = gsc_latest()
    if not g:
        return {"available": False, "reason": "无 gsc-*.json"}
    by = {"ru": {"pages": 0, "impressions": 0, "clicks": 0},
          "es": {"pages": 0, "impressions": 0, "clicks": 0}}
    for r in (g.get("pages") or []):
        u = r.get("page") or ""
        path = u.split("anaricharge.com", 1)[-1] if "anaricharge.com" in u else u
        loc = locale_of(path)
        if not loc:
            continue
        by[loc]["pages"] += 1
        by[loc]["impressions"] += int(r.get("impressions") or 0)
        by[loc]["clicks"] += int(r.get("clicks") or 0)
    impr = by["ru"]["impressions"] + by["es"]["impressions"]
    return {"available": True, "impressions": impr,
            "clicks": by["ru"]["clicks"] + by["es"]["clicks"],
            "by_locale": by,
            "note": "只算 GSC 页面维度里出现过的语种页（有展示才在列）"}


def ga4_locale_sessions():
    """GA4 全渠道 session（/ru /es），带 6 小时缓存 —— 别让每条命令都打 API。"""
    import datetime as _dt
    try:
        c = load(LOCALE_SESSION_CACHE, None)
        if c and c.get("at"):
            age = (_dt.datetime.now() - _dt.datetime.fromisoformat(c["at"])).total_seconds() / 3600
            if age < LOCALE_CACHE_TTL_H:
                return c["data"]
    except Exception:  # noqa: BLE001
        pass
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
        import ga4_query as g4
        d = g4.post("runReport", {
            "dateRanges": [{"startDate": "28daysAgo", "endDate": "today"}],
            "dimensions": [{"name": "pagePath"}],
            "metrics": [{"name": "screenPageViews"}, {"name": "sessions"}],
            "limit": 500,
        })
        if d.get("error"):
            raise RuntimeError("GA4 %s: %s" % (d.get("error"), str(d.get("body"))[:120]))
        by = {"ru": {"sessions": 0, "views": 0}, "es": {"sessions": 0, "views": 0}}
        for r in (d.get("rows") or []):
            path = r["dimensionValues"][0]["value"]
            loc = locale_of(path)
            if not loc:
                continue
            by[loc]["views"] += int(r["metricValues"][0]["value"])
            by[loc]["sessions"] += int(r["metricValues"][1]["value"])
        out = {"available": True,
               "sessions": by["ru"]["sessions"] + by["es"]["sessions"],
               "views": by["ru"]["views"] + by["es"]["views"],
               "by_locale": by}
        save(LOCALE_SESSION_CACHE, {"at": _dt.datetime.now().isoformat(timespec="seconds"), "data": out})
        return out
    except SystemExit as e:                     # 缺凭证
        return {"available": False, "sessions": None, "reason": "缺 GA4 OAuth 凭证：%s" % str(e)[:120]}
    except Exception as e:                      # noqa: BLE001
        return {"available": False, "sessions": None,
                "reason": "%s: %s" % (type(e).__name__, str(e)[:150])}


def ai_visibility_latest(daily_dir=None, now=None, max_age_hours=36):
    """Load the newest AI visibility observation without merging measurement layers.

    This is deliberately informational: it does not feed O1-O4, target status,
    KPI gaps, or automatic action selection.
    """
    daily_dir = daily_dir or os.path.join(WS, "08-execution", "daily")
    files = glob.glob(os.path.join(daily_dir, "ai-visibility-*.json"))
    dated = []
    for path in files:
        match = re.search(r"ai-visibility-(\d{8})\.json$", os.path.basename(path))
        if match:
            dated.append((match.group(1), path))
    if not dated:
        return {"available": False, "freshness": "unknown",
                "reason": "no_ai_visibility_snapshot"}
    _, path = max(dated, key=lambda item: item[0])
    payload = load(path, None)
    if not isinstance(payload, dict):
        return {"available": False, "freshness": "unknown",
                "reason": "snapshot_unreadable", "source_file": os.path.basename(path)}

    generated = payload.get("generated_at")
    age_hours = None
    freshness = "unknown"
    try:
        stamp = dt.datetime.fromisoformat(str(generated).replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=dt.timezone.utc)
        else:
            stamp = stamp.astimezone(dt.timezone.utc)
        reference = now or dt.datetime.now(dt.timezone.utc)
        if reference.tzinfo is None:
            reference = reference.replace(tzinfo=dt.timezone.utc)
        else:
            reference = reference.astimezone(dt.timezone.utc)
        age_hours = (reference - stamp).total_seconds() / 3600
        freshness = ("future_timestamp" if age_hours < 0 else
                     "fresh" if age_hours <= max_age_hours else "stale")
    except (TypeError, ValueError):
        freshness = "unknown"

    ga4 = payload.get("ga4_ai_referrals")
    geo = payload.get("geo_citations")
    gsc = payload.get("gsc_generative_ai")
    ga4 = ga4 if isinstance(ga4, dict) else {}
    geo = geo if isinstance(geo, dict) else {}
    gsc = gsc if isinstance(gsc, dict) else {}
    surfaces = gsc.get("surfaces") if isinstance(gsc.get("surfaces"), dict) else {}

    def surface_observation(value):
        if not isinstance(value, dict):
            return {"status": "missing", "metrics": None}
        aggregate = value.get("summary_aggregate")
        metrics = None
        if isinstance(aggregate, dict) and aggregate.get("status") == "row_returned":
            candidate = aggregate.get("metrics")
            if isinstance(candidate, dict):
                metrics = {
                    key: candidate.get(key)
                    for key in ("clicks", "impressions", "ctr_pct")
                }
        return {
            "status": value.get("status", "unknown"),
            "available": bool(value.get("available")),
            "metrics": metrics,
            "aggregation_basis": value.get("summary_aggregation_basis"),
            "aggregation_type": (aggregate or {}).get("response_aggregation_type")
                if isinstance(aggregate, dict) else None,
            "errors": value.get("errors") or {},
        }

    return {
        "available": True,
        "usable": freshness == "fresh",
        "freshness": freshness,
        "snapshot_age_hours": round(age_hours, 2) if age_hours is not None else None,
        "max_age_hours": max_age_hours,
        "generated_at": generated,
        "source_file": os.path.basename(path),
        "window": payload.get("window"),
        "ga4_ai_referrals": {
            "available": bool(ga4.get("available")),
            "sessions": ga4.get("sessions") if ga4.get("available") else None,
            "users": ga4.get("users") if ga4.get("available") else None,
        },
        "external_geo_citations": {
            "available": bool(geo.get("available")),
            "engine": geo.get("engine"),
            "checked": geo.get("checked"),
            "cited": geo.get("cited"),
            "citation_rate_pct": geo.get("citation_rate_pct"),
            "checked_at": geo.get("checked_at"),
        },
        "google_generative_ai": {
            "available": bool(gsc.get("available")),
            "status": gsc.get("status", "unknown"),
            "report_timezone": gsc.get("report_timezone"),
            "pulled_at_report_tz": gsc.get("pulled_at_report_tz"),
            "window": gsc.get("window"),
            "surfaces": {
                name: surface_observation(value)
                for name, value in surfaces.items()
            },
        },
        "layers_separate": True,
        "decision_use": "observation_only; excluded from O1-O4 and KPI gap ranking",
    }


def snapshot():
    g = gsc_latest()
    org = {}
    if g:
        pt = g.get("page_totals") or {}
        org = {"clicks": pt.get("clicks"), "impressions": pt.get("impressions"),
               "ctr_pct": pt.get("ctr"), "avg_position": pt.get("avg_position_weighted"),
               "window": g.get("window"), "pages_with_impressions": g.get("pages_with_impressions")}
    opp = opportunity() or {}
    snap = {
        "date": today(),
        "organic": org,
        "sitemap_urls": sitemap_count(),
        "opportunity_clicks_total": opp.get("total_opportunity_clicks"),
        "outbound": outbound_stats(),
        "pool": pool_stats(),
        "geo": geo_stats(),
        "geo_ai": geo_ai_stats(),
        "internal_health": internal_health(),
        "inquiry_alert": inquiry_alert_latency(),
        "high_intent": high_intent_conversations(),
        "social": social_posts(),
        "index_coverage": index_coverage(),
        "referring_domains": referring_domains(),
        "d1": d1_inquiries(),
        "conversion_proxy": ga4_proxy(),
        "non_en": non_english_demand(),
        "locale_organic": locale_organic(),
        "locale_ga4": ga4_locale_sessions(),
        # Independent observation layer only; never merged into organic KPI/O1-O4.
        "ai_visibility": ai_visibility_latest(),
        "outcome": outcome_goals(),
    }
    if org.get("impressions") and snap["sitemap_urls"]:
        snap["impressions_per_page_month"] = round(
            org["impressions"] / snap["sitemap_urls"] * 30 / 28, 1)
    _snap_path = os.path.join(FW, "snapshot-%s.json" % today())
    _prev = _prev_snapshot(_snap_path)          # 必须在 save 之前取上一份
    save(_snap_path, snap)
    return snap


# ---------------------------------------------------------------- KPI
def _outreach_actions_total():
    """外联有效动作数（ops/outreach-ledger.jsonl，逐条须有证据）。取不到返回 None。"""
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
        import outreach_actions as oa  # noqa: E402
        return oa.summarize(oa.load_rows()).get("total")
    except Exception:  # noqa: BLE001
        return None


def compute_kpis(snap, state):
    """把快照映射成 KPI 现值 + 达成判定。"""
    kpis = state["kpis"]
    out = {}
    org = snap.get("organic") or {}
    ob = snap.get("outbound") or {}
    proxy = snap.get("conversion_proxy") or {}
    d1 = snap.get("d1") or {}
    d1_count = d1.get("count") if d1.get("available") else None
    vals = {
        # Pod A 需求
        "A.org_clicks_28d": org.get("clicks"),
        "A.org_impressions_28d": org.get("impressions"),
        "A.indexable_pages": snap.get("sitemap_urls"),
        "A.impressions_per_page_month": snap.get("impressions_per_page_month"),
        "A.index_coverage_pct": (snap.get("index_coverage") or {}).get("indexed_pct"),
        "A.orphan_pages": (snap.get("internal_health") or {}).get("orphans"),
        "B.inquiry_alert_latency_h": (snap.get("inquiry_alert") or {}).get("avg_h"),
        "B.high_intent_conversations": (snap.get("high_intent") or {}).get("count_30d"),
        "C.social_posts_30d": (snap.get("social") or {}).get("posts_30d"),
        "C.social_drafts_ready": (snap.get("social") or {}).get("drafts_ready"),
        # Pod B 转化
        # D1 是唯一真实口径；拿不到时退到 GA4 代理（status 会标成 proxy，不冒充达标）
        "B.inquiries": d1_count if d1_count is not None else proxy.get("generate_lead"),
        # 2026-11-13：营销同意率 = consent=1 / 全部询盘。
        # 为什么：11-12 两条询盘都是 consent=0 → 进不了 Brevo 培育（consent 是独立断点，
        # 不是链路 bug，也绝不能预勾选）。没有这个 KPI 就无法判断改文案有没有用。
        "B.consent_optin_pct": (
            round((d1.get("consent_1") or 0) / d1_count * 100, 1)
            if (d1.get("available") and d1_count) else None),
        # Pod C 权威
        "C.outreach_sent": ob.get("sent"),
        # 2026-11-25 用户批准 M1 重定义：外联看「有效动作」而不是冷邮件封数
        "C.outreach_actions": _outreach_actions_total(),
        # 结果目标（R18 outcome-first）
        "O1.weekly_impressions": ((snap.get("outcome") or {}).get("goals") or {}).get("O1", {}).get("value"),
        "O2.weekly_clicks": ((snap.get("outcome") or {}).get("goals") or {}).get("O2", {}).get("value"),
        "O3.ctr_pct": ((snap.get("outcome") or {}).get("goals") or {}).get("O3", {}).get("value"),
        "O4.avg_position": ((snap.get("outcome") or {}).get("goals") or {}).get("O4", {}).get("value"),
        "C.outreach_reply_rate_pct": ob.get("reply_rate_pct"),
        "C.prospect_pool_ready": (snap.get("pool") or {}).get("ready"),
        "C.geo_cited": ((snap.get("geo_ai") or {}).get("cited")
                        if (snap.get("geo_ai") or {}).get("available")
                        else (snap.get("geo") or {}).get("cited")),
        "C.referring_domains": (snap.get("referring_domains") or {}).get("domains"),
        # 语种需求三件套（2026-11-09 补的计量缺口）
        "A.non_en_impressions_28d": (snap.get("non_en") or {}).get("impressions_lower_bound"),
        "A.locale_impressions_28d": (snap.get("locale_organic") or {}).get("impressions"),
        "A.locale_sessions_28d": (snap.get("locale_ga4") or {}).get("sessions"),
    }
    for key, spec in kpis.items():
        v = vals.get(key)
        target = spec.get("target")
        status, detail = "no_data", ""
        # 2026-11-30：M1 重定义后旧 KPI 必须能"退役"，否则会永远以 behind 出现在缺口里，
        # 让团队去追一个已经放弃的口径（C.outreach_sent 60 封 ↔ C.outreach_actions 40 个）
        if spec.get("deprecated"):
            status, detail = "deprecated", (spec.get("deprecated_note") or "已退役")
        is_proxy = (key == "B.inquiries" and d1_count is None
                    and proxy.get("generate_lead") is not None)
        if v is None:
            status = "no_data"
            detail = "无数据来源" if not spec.get("source_ready", True) else "本期无值"
        elif is_proxy:
            status = "proxy"
            detail = "代理口径（GA4 generate_lead，含测试）；D1 为准"
        elif status == "deprecated":
            pass
        elif target is None:
            status = "tracking"
        elif spec.get("direction") == "higher":
            status = "on_track" if v >= target else "behind"
            detail = "目标 ≥%s" % target
        else:
            status = "on_track" if v <= target else "behind"
            detail = "目标 ≤%s" % target
        # 2026-11-22：GEO 被引改为"最近 3 次中位数"后，采样不足 3 次只作观测，不判达标
        # （单次采样的 4→0 波动不能当趋势；与告警延迟/同意率同一纪律）
        if key == "C.geo_cited":
            gi = snap.get("geo_ai") or {}
            if gi.get("available") and (gi.get("runs_used") or 1) < 3:
                status = "tracking"
                detail = "采样 %s 次（%s），不足 3 次不判达标" % (
                    gi.get("runs_used") or 1, gi.get("recent_runs"))
        # 2026-11-13：同意率样本 n<5 时只作观测，不判达标（0/2 这种比率毫无统计意义）
        if key == "B.consent_optin_pct" and d1_count is not None and d1_count < 5:
            status = "tracking"
            detail = "样本 n=%s <5，不判达标（同意率只作观测）" % d1_count
        # 2026-11-12：告警延迟改为多通道取最早后，n<3 时不许判达标（团队既有纪律）
        if key == "B.inquiry_alert_latency_h":
            ia = snap.get("inquiry_alert") or {}
            if ia.get("available") and (ia.get("n") or 0) < 3:
                status = "tracking"
                detail = "样本 n=%s <3，不判达标（%s）" % (ia.get("n"), ia.get("caveat") or "")
        out[key] = {"pod": spec["pod"], "name": spec["name"], "value": v,
                    "target": target, "status": status, "detail": detail,
                    "source": spec.get("source", "")}
    return out


# ---------------------------------------------------------------- 假设裁决
EVO = os.path.join(FW, "evolutions.jsonl")


def _prev_snapshot(today_file):
    """取上一份快照（用于比对 KPI 状态变化）。没有就返回 None。"""
    import glob as _glob
    files = sorted(_glob.glob(os.path.join(FW, "snapshot-*.json")))
    files = [f for f in files if f != today_file]
    if not files:
        return None
    return load(files[-1], None)


def evolution_append(change, because, evidence, kind="measurement_driven"):
    """把一条进化写进台账 —— 只有代码写进来的才算"机制"。

    此前 20 条 evolution 全是人手写的（grep 确认没有任何代码写这个文件），
    也就是说"自进化台账"只是一本日记。现在由 KPI 状态迁移自动产生。
    """
    rec = {"date": today(), "type": kind, "change": change,
           "because": because, "evidence": evidence, "generated_by": "flywheel.py"}
    try:
        with open(EVO, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return True
    except Exception:  # noqa: BLE001
        return False


def evolution_from_kpi_delta(prev, kpis):
    """比对上一份快照与当期 KPI 状态，状态迁移 → 自动写进化条目。

    这是自进化的"闭环出口"：没有它，KPI 变了也没人记录"我因此改了什么"。
    """
    if not prev:
        return []
    pk = prev.get("kpis") or {}
    out = []
    for key, cur in (kpis or {}).items():
        old = pk.get(key) or {}
        o, n = old.get("status"), cur.get("status")
        if not o or o == n:
            continue
        ov, nv = old.get("value"), cur.get("value")
        if o == "no_data" and n in ("on_track", "behind"):
            change = "%s 从不可测变为可测（%s）" % (key, cur.get("name"))
            why = "补上了数据源：%s" % (cur.get("source") or "见 state.json")
        elif o == "behind" and n == "on_track":
            change = "%s 由落后转为达标（%s → %s）" % (key, ov, nv)
            why = "按 KPI 判据达成，方法有效，可复制到同级指标"
        elif o == "on_track" and n == "behind":
            change = "%s 由达标退为落后（%s → %s）" % (key, ov, nv)
            why = "回归！先查是不是口径变了或数据源失效，再查执行"
        elif o in ("proxy", "no_data") and n == "behind":
            change = "%s 代理口径切换为正式口径（%s）" % (key, cur.get("name"))
            why = "计量缺口已补，此后该指标可用于判断达标"
        else:
            change = "%s 状态迁移 %s → %s（值 %s → %s）" % (key, o, n, ov, nv)
            why = "按 KPI 判据自动记录"
        evolution_append(change, why,
                         "flywheel snapshot 比对：上一份 %s" % (prev.get("date") or "?"))
        out.append(key)
    return out


def evolution_from_verdicts(changed_ids, hypos):
    """假设被裁决（证实/过期）→ 自动写进化条目。"""
    out = []
    _items = hypos.get("items") if isinstance(hypos, dict) else hypos
    for h in (_items or []):
        if h.get("id") not in changed_ids:
            continue
        verdict = h.get("verdict") or ""
        evolution_append(
            "假设 %s 裁决为 %s：%s" % (h.get("id"), h.get("status"), h.get("claim")),
            verdict or "判据满足",
            "hypotheses.json / %s" % (h.get("test") or ""), kind="hypothesis_verdict")
        out.append(h.get("id"))
    return out


def evaluate(snap, kpis):
    hypos = load(HYPO, {"items": []})
    # 兼容两种落盘结构：{"items":[...]} 与 直接 list（2026-11-21 发现 list 会让 evaluate 崩溃）
    hypo_items = hypos.get("items") if isinstance(hypos, dict) else hypos
    if not isinstance(hypo_items, list):
        hypo_items = []
    today_s = today()
    changed = []
    for h in hypo_items:
        if h.get("status") != "open":
            continue
        m = h.get("metric")
        if m in kpis and kpis[m]["status"] != "no_data":
            v = kpis[m]["value"]
            op, thr = h.get("op"), h.get("threshold")
            hit = (v >= thr) if op == ">=" else (v <= thr)
            h["last_value"] = v
            h["last_checked"] = today_s
            if hit:
                h["status"] = "confirmed"
                h["verdict"] = "判据满足：%s %s %s（实测 %s）" % (m, op, thr, v)
                changed.append(h["id"])
        if h.get("due") and h["due"] < today_s and h.get("status") == "open":
            h["status"] = "expired"
            h["verdict"] = "到期仍未满足判据，按未证实处理"
            changed.append(h["id"])
    save(HYPO, hypos)
    if changed:
        evolution_from_verdicts(changed, hypos)
    return changed


# ---------------------------------------------------------------- 缺口
GAP_RULES = {
    "no_data": ("计量缺口", "没有可信数据源 → 先补测量，否则这条 KPI 永远无法管理"),
    "proxy": ("计量缺口", "只有代理口径（GA4 事件，含测试）→ 真实结果仍不可知，必须补正式测量"),
    "behind": ("能力缺口", "有数据但未达标 → 需要加强该 Pod 的执行力或方法"),
}


def gaps(kpis):
    rows = []
    for key, k in kpis.items():
        if k["status"] in GAP_RULES:
            kind, why = GAP_RULES[k["status"]]
            rows.append({"kpi": key, "pod": k["pod"], "name": k["name"],
                         "status": k["status"], "kind": kind,
                         "value": k["value"], "target": k["target"], "why": why})
    order = {"no_data": 0, "behind": 1}
    rows.sort(key=lambda r: (order.get(r["status"], 9), r["pod"]))
    return rows


# ---------------------------------------------------------------- 建议
# KPI 依赖链：前一个不解决，后面的努力会被浪费。
# 飞轮只报**链上第一个断点**（根因），不把下游结果当成新问题。
CHAINS = {
    "Pod A": ["A.indexable_pages", "A.impressions_per_page_month",
              "A.org_impressions_28d", "A.org_clicks_28d"],
    "Pod C": ["C.prospect_pool_ready", "C.outreach_sent",
              "C.outreach_reply_rate_pct"],
}
STANDALONE = {"Pod B": ["B.inquiries"], "Pod C_geo": ["C.geo_cited"]}

FIX = {
    "A.indexable_pages": ("build", "扩下一个页面族（F3 场站场景 / F1 国别页），页面数是展示量的唯一量级杠杆"),
    "A.impressions_per_page_month": ("strengthen", "页均展示偏低 → 查收录率与位次，不是继续堆页"),
    "A.org_impressions_28d": ("strengthen", "展示不足 → 位次太远，需要外链/内链，不是改 title"),
    "A.org_clicks_28d": ("strengthen", "有点击但太少 → 先解决上游展示量，CTR 天花板已知仅 14.7"),
    "B.inquiries": ("observe", "P0 修复已上线（main 0168d8a，线上已无 consent 门）⇒ 询盘现在会真的落库。"
                              "当前 D1 仍 0 行。下一步：① 等第一条真实询盘并核对 D1+audit_log；"
                              "② 中期建议把 Worker 变主后端（现在主后端是 Web3Forms 第三方，Worker 只是 sendBeacon 副发）"),
    "C.prospect_pool_ready": ("build", "目标池 ready 未达标 → 继续每周三发现并换路径补抓（/editorial 等）；"
                                       "同时检查 ready 是否卡在『已就绪但没发首触』"),
    "A.index_coverage_pct": ("strengthen", "收录先分因：新页未收录（unknown/discovered）→ 集中点索引 + 新页内链；"
                                          "老页掉收录 → 查 canonical/robots/状态码。每周一次 --scope full 全量审计作基线"),
    "C.referring_domains": ("method", "引用域第 4 种方法：停『编辑投稿/目录注册』（都要对方点头、3 次为 0）→ "
                                     "改伙伴/供应商/客户页互链 + 已有客稿的数据复用；先拿不依赖编辑审核的那 1 个域"),
    "B.high_intent_conversations": ("build", "高意向对话恒 0/不可测 → 给 WhatsApp/来电一条进 CRM 的入口，"
                                             "让自动源能看见，而不是继续要求人工填台账"),
    "C.social_drafts_ready": ("build", "待确认草稿恒 0 是结构性的（Quora 已授权直发）→ "
                                       "只有未授权渠道（Reddit 等）才有意义，排 1 条真草稿而不是刷数"),
    "C.outreach_sent": ("strengthen", "活动已 armed 但没发出去 → 检查 start_date 与发送窗口，不是加名单"),
    "C.outreach_reply_rate_pct": ("measure", "发了但回复率无数据 → 等首批发出后统计 unique reply"),
    "O1.weekly_impressions": ("strengthen", "周曝光触止损线 → 冻结期内只做修复/清洗；12-22 按 R16 决策点判断止跌，解冻后按 Q3/Q5 质量门重建（不恢复薄页）"),
    "O2.weekly_clicks": ("strengthen", "周点击崩 → 先查品牌词与站点级可见性（品牌词 −78%），不靠加内容；内容侧只做商业意图页的质量修复"),
    "O3.ctr_pct": ("strengthen", "CTR 掉 → 标题/描述批量改动在冻结期内禁止；只对单页做修复并留前后基线"),
    "O4.avg_position": ("strengthen", "位次退 → 只读跟踪 12-13 队列页与品牌词；解冻后先修位次 10–20 的商业意图页"),
    "C.outreach_actions": ("strengthen", "外联有效动作：把『等授权』的队列压成一条可回答清单（本周哪几封发/不发）；"
                                         "已授权未发的 5 封媒体收尾 + 3 封引用包跟进 + 1 封拒报价按优先级发出；每周新增 3 个首触"),
    "C.geo_cited": ("strengthen", "GEO 按 v2 判据继续：按查询多次采样报命中率（panel 中位 1/3，Q16 单查询 40%），"
                                  "聚焦能赢的查询；不再做泛化数据页"),
}

# ---------------------------------------------------------------- 指派路由（2026-11-23）
# 铁律（2026-11-21）：每条进化判定必须指派到具体档位，没有指派 = 判定无效。
# 为什么写进代码：规则只写在提示词里时，11-21 的 3 条动作 0 条带 assignee、
# 105 条进化记录 0 条带 assignee —— 判定写了没人执行，飞轮看起来就是空转。
# 路由值 = (schedule id, 档位名, due 天数, 下次复盘怎么验证它做了)。
# 档位的运行节律（天）。2026-12-10 事故：给 R2（只在周一跑）设了周四到期，
# 结构上不可能达成 —— 完成率因此被自己的排期设计拉低。propose 的 due 取 max(ROUTE, CADENCE)。
CADENCE = {
    "schedule-74e5b711-4869-4674-83eb-ce4c2f2280e6": 7,   # R2 技术 SEO：周一
    "schedule-43caec01-5ddd-4c33-9612-d75ffb67e115": 7,   # Pod C 外链：每周
    "schedule-48b5bcf4-027a-45e2-93aa-109be6be2558": 1,   # 守夜：每日 4 次
    "schedule-c445c15d-3d89-45e9-9740-2ec5c3806004": 7,   # 存量刷新：每周
    "schedule-3c4c14ea-e317-4301-b7bc-13fb8a5ae514": 7,   # GEO：每周
    "schedule-fc8a1568-c149-4f0e-9097-ba3e5cf585d6": 7,   # 社媒分发：每周
    "schedule-64b5e246-e09c-401f-8219-e5e20906f41a": 7,   # 飞轮：周一
}

ROUTE = {
    "A.index_coverage_pct": (
        "schedule-74e5b711-4869-4674-83eb-ce4c2f2280e6", "技术 SEO 巡检 + 收录覆盖（R2）", 3,
        "index-coverage-*.json indexed_pct ≥90 且 unknown to Google ≤20"),
    "A.impressions_per_page_month": (
        "schedule-c445c15d-3d89-45e9-9740-2ec5c3806004", "存量刷新与内链加固（Pod A）", 7,
        "下期 status 页均展示 ≥24，且『展示增长 vs 页面扩张』两个分量可查"),
    "A.org_impressions_28d": (
        "schedule-74e5b711-4869-4674-83eb-ce4c2f2280e6", "技术 SEO 巡检 + 收录覆盖（R2）", 7,
        "GSC 28d 展示环比上升，且未收录页继续下降"),
    "A.org_clicks_28d": (
        "schedule-0f15afe7-a637-4b40-b932-1e459c3e850d", "CRO 转化优化与询盘链路诊断（P5）", 7,
        "GSC 28d 点击环比上升，或有 A/B 前后对照记录"),
    "B.inquiries": (
        "schedule-48b5bcf4-027a-45e2-93aa-109be6be2558", "表单询盘守夜（R6，L2）", 7,
        "D1 submissions 增加且账本 sync 后 SAQO 口径未放宽"),
    "B.high_intent_conversations": (
        "schedule-48b5bcf4-027a-45e2-93aa-109be6be2558", "表单询盘守夜（R6，L2）", 3,
        "brevo_deals_30d ≥1（带 whatsapp/phone 渠道标记）且 B.high_intent ≥1"),
    "C.outreach_sent": (
        "schedule-0fc0c28c-1ec4-4419-90d1-a1476a55dbbb", "营销外联（Pod C）", 7,
        "外联台账有 5 个首触决策 + 每条回复 24h 处置记录；『发 60 封』改为机会目标并留改判记录"),
    "C.outreach_reply_rate_pct": (
        "schedule-0fc0c28c-1ec4-4419-90d1-a1476a55dbbb", "营销外联（Pod C）", 7,
        "回复台账按 unique 回复统计，样本 <10 只作观测"),
    "C.prospect_pool_ready": (
        "schedule-43caec01-5ddd-4c33-9612-d75ffb67e115", "外链资产化推进（Pod C，每周）", 7,
        "prospect-pool.jsonl ready ≥8，且 loaded 有推进记录（不是只增不发）"),
    "C.referring_domains": (
        "schedule-43caec01-5ddd-4c33-9612-d75ffb67e115", "外链资产化推进（Pod C，每周）", 7,
        "referring-domain 台账新增 ≥1 条 dofollow（逐页抓取验证），或 3 家媒体的数据引用请求已排队"),
    "C.geo_cited": (
        "schedule-3c4c14ea-e317-4301-b7bc-13fb8a5ae514", "GEO / AI 可见度（P4，两层测量）", 7,
        "geo-citations-ai 中位 ≥3（按查询多次采样）或指定查询命中率 ≥40%（连续 3 次）"),
    "C.social_drafts_ready": (
        "schedule-fc8a1568-c149-4f0e-9097-ba3e5cf585d6", "社媒分发（P6）", 7,
        "community/pending/ 出现 ≥1 条未授权渠道（非 Quora）草稿，带 approval.py 约定的首行 meta"),
}
ROUTE["C.outreach_actions"] = (
    "schedule-0fc0c28c-1ec4-4419-90d1-a1476a55dbbb", "营销外联（Pod C）", 7,
    "ops/outreach-ledger.jsonl 新增 ≥5 个动作（逐条带 Gmail Sent 证据），且待授权清单有明确结论")
ROUTE["C.outreach_reply_rate_pct"] = (
    "schedule-0fc0c28c-1ec4-4419-90d1-a1476a55dbbb", "营销外联（Pod C）", 7,
    "reply_rate 按 unique 回复统计；样本 <10 只作观测")
ROUTE["O1.weekly_impressions"] = (
    "schedule-74e5b711-4869-4674-83eb-ce4c2f2280e6", "技术 SEO（R2）", 7,
    "goal-activation.json 下个完整周 O1 ≥ 3199 且不再低于前周（止跌），freeze_check 通过")
ROUTE["O2.weekly_clicks"] = (
    "schedule-25763395-e753-4fea-b45b-3dbb3f6c3f7c", "内容主编（R3）", 7,
    "下个完整周 O2 不再下降；品牌词/商业意图查询复盘落文件")
ROUTE["O3.ctr_pct"] = (
    "schedule-74e5b711-4869-4674-83eb-ce4c2f2280e6", "技术 SEO（R2）", 7,
    "下个完整周 O3 不再下降（冻结期内不做批量 title 改）")
ROUTE["O4.avg_position"] = (
    "schedule-74e5b711-4869-4674-83eb-ce4c2f2280e6", "技术 SEO（R2）", 7,
    "下个完整周 O4 不再变差（≤23.19）")
ROUTE_DEFAULT = ("schedule-64b5e246-e09c-401f-8219-e5e20906f41a", "数据飞轮复盘（L3）", 7,
                 "下轮复盘可见该 KPI 的处置记录，否则算未执行")

# 判定类进化条目：从 2026-11-21 起必须带 assignee（度量/修复类不算判定）
JUDGMENT_TYPES = ("method", "build", "strengthen", "capability", "stop", "retire", "expand", "redefine")
ASSIGNEE_RULE_SINCE = "2026-11-21"

# 2026-12-04：判定的「可证伪」与「信用分配」
# 为什么：133 条判定里 0 条写下过可验证的预测，于是每轮只能靠印象判断"上次那条到底有没有用"。
# 规则：会产生结果的判定（换方法/新建/加强/停/退役）必须带 predict，否则 evolve 拒写。
# 不要求 predict 的类型：measurement/correction/fix（记录事实）与 capability（能力建设，
# 往往无法直接映射到一个 KPI —— 硬塞一个数字只会制造假信号）。
PREDICT_REQUIRED_TYPES = ("method", "build", "strengthen", "stop", "retire", "expand", "redefine")
SEED = os.path.join(FW, "calibration-seed.json")
CALIB = os.path.join(FW, "calibration.jsonl")
VOID = os.path.join(FW, "calibration-void.json")   # 口径/分母变更而作废的预测（不计命中率）


def parse_predict(spec):
    """解析 --predict。支持两种写法：
      "KPI:higher:90:14"                      （kpi:方向:阈值:观察窗天数）
      '{"kpi":..,"direction":"higher","threshold":90,"window_days":14}'
    返回 dict；非法输入抛 ValueError。
    """
    if not spec:
        raise ValueError("空 predict")
    spec = spec.strip()
    if spec.startswith("{"):
        d = json.loads(spec)
    else:
        parts = spec.split(":")
        if len(parts) != 4:
            raise ValueError("格式应为 KPI:higher|lower:阈值:观察窗天数")
        d = {"kpi": parts[0], "direction": parts[1],
             "threshold": float(parts[2]), "window_days": int(parts[3])}
    d["kpi"] = str(d["kpi"]).strip()
    d["direction"] = str(d["direction"]).strip().lower()
    if d["direction"] not in ("higher", "lower"):
        raise ValueError("direction 只能是 higher / lower")
    d["threshold"] = float(d["threshold"])
    d["window_days"] = int(d["window_days"])
    if not 1 <= d["window_days"] <= 90:
        raise ValueError("window_days 应在 1..90")
    return d


def propose(kpis, gap_rows, snap, only=None):
    """按依赖链找根因，每个 Pod 只给 1–2 条可执行动作。

    每条动作必须带 assignee / due / evidence_expected（铁律 1）：
    没有指派的动作下次复盘无法核对，等于没写。
    """
    sug = []
    seen = set()

    def add(pod, kpi):
        if kpi in seen:
            return
        seen.add(kpi)
        kind, action = FIX.get(kpi, ("strengthen", "未达标，需要加强"))
        k = kpis.get(kpi, {})
        aid, atitle, days, evidence_expected = ROUTE.get(kpi) or ROUTE_DEFAULT
        days = max(days, CADENCE.get(aid, 1))   # due 不能早于承接档位的下一次运行
        sug.append({"type": kind, "pod": pod, "kpi": kpi,
                    "action": action,
                    "assignee": aid, "assignee_title": atitle,
                    "due": (dt.date.today() + dt.timedelta(days=days)).isoformat(),
                    "evidence_expected": evidence_expected,
                    "evidence": "现值 %s / 目标 %s（%s）" % (
                        k.get("value"), k.get("target"), k.get("status"))})

    if only:
        # 复盘时人工挑定的本周动作：按给定顺序生成，仍然用实时 KPI 值做依据
        for kpi in only:
            k = kpis.get(kpi)
            if k:
                add(k.get("pod") or "Pod ?", kpi)
        return sug

    # 1) 每条依赖链只报第一个断点
    for pod, chain in CHAINS.items():
        for kpi in chain:
            k = kpis.get(kpi)
            if not k:
                continue
            if k["status"] != "on_track":
                add(pod, kpi)
                break

    # 2) 独立 KPI
    for pod, keys in STANDALONE.items():
        for kpi in keys:
            k = kpis.get(kpi)
            if k and k["status"] != "on_track":
                add(pod.replace("_geo", ""), kpi)

    # 3) 外部事实型提示（数据说不通的地方）
    ob = snap.get("outbound") or {}
    if (ob.get("sent") or 0) >= 5 and (ob.get("replies") or 0) == 0:
        sug.append({"type": "strengthen", "pod": "Pod C", "kpi": "C.outreach_reply_rate_pct",
                    "action": "已发 %s 封但 0 回复 → 先改首句与名单质量，不要加量" % ob.get("sent"),
                    "evidence": "sent=%s replies=0" % ob.get("sent")})
    if (ob.get("sent") or 0) == 0 and (ob.get("leads") or 0) > 0:
        sug.append({"type": "note", "pod": "Pod C", "kpi": "C.outreach_sent",
                    "action": "19 条线索已 armed 但今天未到发送窗口（周一至周五 09:00–18:00）→ 等 11-10 起观察",
                    "evidence": "leads=19 sent=0"})
    return sug


def lint_assignments():
    """检查「判定 → 指派」是否合规（铁律 1，2026-11-21 起）。

    返回 (broken, history_gaps)：
    - broken：**当前** next-actions.json 的动作缺 assignee/due/evidence_expected，
      或 due 超过 7 天 → 这是本轮就没做对，必须修，lint 退出码 1。
    - history_gaps：规则生效后已写入、但没有 assignee 的历史判定条目。
      只报告不阻断（不能改写历史），但必须在复盘里出现，否则这条规则又会腐烂。
    """
    broken, history_gaps = [], []
    na = load(os.path.join(FW, "next-actions.json"), {}) or {}
    acts = na.get("actions") or []
    base = None
    try:
        base = dt.date.fromisoformat(str(na.get("generated_at") or "")[:10])
    except Exception:  # noqa: BLE001
        pass
    for i, a in enumerate(acts):
        label = a.get("kpi") or ("action[%d]" % i)
        for f in ("action", "assignee", "due", "evidence_expected"):
            if not a.get(f):
                broken.append("next-actions[%d] %s 缺 %s" % (i, label, f))
        if base and a.get("due"):
            try:
                if (dt.date.fromisoformat(str(a["due"])[:10]) - base).days > 7:
                    broken.append("next-actions[%d] %s 的 due 超过 7 天（%s）"
                                  % (i, label, a["due"]))
            except Exception:  # noqa: BLE001
                broken.append("next-actions[%d] %s 的 due 不是日期（%s）"
                              % (i, label, a.get("due")))
    if os.path.exists(EVO):
        for line in open(EVO, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if str(r.get("date") or "") < ASSIGNEE_RULE_SINCE:
                continue
            if r.get("type") in JUDGMENT_TYPES and not r.get("assignee"):
                history_gaps.append("%s「%s」%s" % (
                    r.get("date"), r.get("type"), str(r.get("change"))[:50]))
    return broken, history_gaps


def cmd_evolve(a):
    """写一条带指派（且须可证伪）的进化判定。"""
    if not (a.assignee or "").strip():
        print("❌ 拒绝写入：每条进化判定必须指派到具体档位（--assignee）。"
              "没有指派的判定 = 无效判定。")
        return 2
    rec = {"date": today(), "type": a.type, "change": a.change,
           "because": a.because, "evidence": a.evidence,
           "assignee": a.assignee, "generated_by": "flywheel.py evolve"}
    # 2026-12-04：会改结果的判定必须写下可验证的预测（否则事后无法评分）；
    # capability/measurement/correction/fix 可选——但**只要给了就必须解析并保存**
    # （曾漏掉这步：capability 传了 --predict 被静默丢弃，评分时查不到）
    if a.type in PREDICT_REQUIRED_TYPES and not (a.predict or "").strip():
        print("❌ 拒绝写入：type=%s 属于会改变结果的判定，必须给 --predict "
              "（例：A.index_coverage_pct:higher:90:14）。没有预测就没有信用分配。" % a.type)
        return 2
    if (a.predict or "").strip():
        try:
            pr = parse_predict(a.predict)
        except Exception as e:  # noqa: BLE001
            print("❌ --predict 解析失败：%s" % e)
            return 2
        st = load(STATE, {}) or {}
        latest = st.get("kpis_latest") or {}
        pr["baseline"] = (latest.get("values") or {}).get(pr["kpi"])
        pr["baseline_date"] = latest.get("date")
        rec["predict"] = pr
    try:
        with open(EVO, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception as e:  # noqa: BLE001
        print("❌ 写入失败：%s" % e)
        return 1
    print("✅ 已记录判定 type=%s assignee=%s%s" % (
        a.type, a.assignee,
        ("，预测 %s %s %s（%s 天）" % (rec["predict"]["kpi"], rec["predict"]["direction"],
                                    rec["predict"]["threshold"], rec["predict"]["window_days"]))
        if rec.get("predict") else ""))
    return 0


def _load_jsonl(path):
    rows = []
    if not os.path.exists(path):
        return rows
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:  # noqa: BLE001
            pass
    return rows


def _kpi_at(date_str, state, kpi):
    """取 >= date_str 的最早一条快照值；没有则退回最后一条，并标记 late。"""
    rows = state.get("history") or []
    after = [r for r in rows if str(r.get("date") or "") >= date_str]
    if after:
        r = after[0]
        return (r.get("kpis") or {}).get(kpi), r.get("date"), False
    if rows:
        r = rows[-1]
        return (r.get("kpis") or {}).get(kpi), r.get("date"), True
    return None, None, True


def score(print_it=True, write=True):
    """判定信用分配：把每条带 predict 的判定与到期后的真实 KPI 对齐，算命中率。

    只读。产出 calibration-<date>.json + 追加一行汇总到 calibration.jsonl。
    预测来源两类：
      ① evolutions.jsonl 里带 predict 的判定（2026-12-04 起强制）
      ② calibration-seed.json 里**在看到结果之前就写在别处**的预测（带 stated_in 证据路径）
    """
    state = load(STATE, {}) or {}
    items = []
    for rec in _load_jsonl(EVO):
        pr = rec.get("predict")
        if pr:
            items.append({"date": rec.get("date"), "type": rec.get("type"),
                          "assignee": rec.get("assignee"), "change": rec.get("change"),
                          "predict": pr, "source": "evolutions.jsonl"})
    for rec in _load_jsonl(SEED):
        items.append({"date": rec.get("date"), "type": rec.get("type"),
                      "assignee": rec.get("assignee"), "change": rec.get("change"),
                      "predict": rec.get("predict"), "source": rec.get("stated_in") or "seed"})
    t = dt.date.today()
    # 2026-12-21：KPI 定义/分母变更时旧预测作废（例：noindex 105 页把收录分母 414→313，
    # 收录率 94.4→100 是分母效应，不是方法生效）——否则 RSI 会学会"删页面提指标"。
    _void = []
    for v in _load_jsonl(VOID):
        _void.append((str(v.get("date") or ""), str(v.get("kpi") or ""), v.get("reason") or ""))
    def _is_void(date, kpi):
        for d0, k0, why in _void:
            if d0 == str(date) and k0 == kpi:
                return why or "口径变更"
        return None
    decided, hits, pending, undecidable, trivial_rows = [], [], [], [], []
    voided = []
    for it in items:
        pr = it.get("predict") or {}
        if not pr.get("kpi") or pr.get("threshold") is None:
            undecidable.append({**it, "why": "predict 不完整"})
            continue
        try:
            due = dt.date.fromisoformat(str(it["date"])) + dt.timedelta(days=int(pr["window_days"]))
        except Exception:  # noqa: BLE001
            undecidable.append({**it, "why": "日期非法"})
            continue
        row = {"date": it["date"], "type": it["type"], "assignee": it["assignee"],
               "kpi": pr["kpi"], "direction": pr["direction"], "threshold": pr["threshold"],
               "due": due.isoformat(), "baseline": pr.get("baseline"),
               "source": it["source"], "change": (it.get("change") or "")[:80]}
        _why = _is_void(it.get("date"), pr.get("kpi"))
        if _why:
            row["status"] = "void"
            row["why"] = _why
            voided.append(row)
            continue
        base = pr.get("baseline")
        trivial = False
        if base is not None:
            try:
                trivial = (float(base) >= float(pr["threshold"]) if pr["direction"] == "higher"
                           else float(base) <= float(pr["threshold"]))
            except Exception:  # noqa: BLE001
                trivial = False
        if trivial:
            row["status"] = "trivial"
            row["why"] = "基线 %s 已满足阈值（预测不可能失败，无信息量）" % base
            trivial_rows.append(row)
            continue
        if t < due:
            row["status"] = "pending"
            pending.append(row)
            continue
        val, sample_date, late = _kpi_at(due.isoformat(), state, pr["kpi"])
        row["sample"] = val
        row["sample_date"] = sample_date
        row["late_sample"] = late
        if val is None:
            row["status"] = "undecidable"
            undecidable.append(row)
            continue
        hit = (val >= pr["threshold"]) if pr["direction"] == "higher" else (val <= pr["threshold"])
        row["status"] = "hit" if hit else "miss"
        decided.append(row)
        if hit:
            hits.append(row)

    def rate(rows):
        h = sum(1 for r in rows if r.get("status") == "hit")
        return h, len(rows), (round(h / len(rows) * 100, 1) if rows else None)

    by_type = {}
    for r in decided:
        by_type.setdefault(r["type"] or "?", []).append(r)
    by_assignee = {}
    for r in decided:
        by_assignee.setdefault((r["assignee"] or "?").split("（")[0], []).append(r)

    out = {"generated_at": dt.datetime.now().isoformat(timespec="seconds"),
           "total_items": len(items),
           "decided": len(decided), "hits": len(hits),
           "hit_rate": round(len(hits) / len(decided) * 100, 1) if decided else None,
           "pending": len(pending), "undecidable": len(undecidable),
           "trivial": len(trivial_rows),
           "void": len(voided),
           "decided_rows": decided,
           "by_type": {k: {"hit": rate(v)[0], "n": rate(v)[1], "rate": rate(v)[2]}
                       for k, v in sorted(by_type.items())},
           "by_assignee": {k: {"hit": rate(v)[0], "n": rate(v)[1], "rate": rate(v)[2]}
                           for k, v in sorted(by_assignee.items())},
           "pending_rows": pending, "trivial_rows": trivial_rows,
           "void_rows": voided}
    if write:
        save(os.path.join(FW, "calibration-%s.json" % t.isoformat()), out)
        try:
            with open(CALIB, "a", encoding="utf-8") as f:
                f.write(json.dumps({"date": t.isoformat(), "decided": len(decided),
                                    "hits": len(hits), "hit_rate": out["hit_rate"],
                                    "pending": len(pending)}, ensure_ascii=False) + "\n")
        except Exception:  # noqa: BLE001
            pass

    if print_it:
        print("=== 判定命中率（校准）%s ===" % t.isoformat())
        if not decided:
            print("已裁决 0 条：还没有到期的预测（pending %d）" % len(pending))
        else:
            print("已裁决 %d 条 · 命中 %d（%.1f%%）· 待观察 %d · 无信息量 %d · 不可判 %d" % (
                len(decided), len(hits), out["hit_rate"], len(pending),
                len(trivial_rows), len(undecidable)))
            if voided:
                print("已作废 %d 条（口径/分母变更，不计命中率）" % len(voided))
            print("按类型：" + " · ".join("%s %d/%d" % (k, v["hit"], v["n"]) for k, v in out["by_type"].items()))
            print("按档位：" + " · ".join("%s %d/%d" % (k, v["hit"], v["n"]) for k, v in out["by_assignee"].items()))
        mark = {"hit": "✅", "miss": "❌", "pending": "⏳", "undecidable": "❔", "trivial": "⚪️", "void": "🚫"}
        for r in decided + pending + trivial_rows + undecidable + voided:
            print("  %s %s %-10s %s %s %s → %s（样本 %s%s）" % (
                mark.get(r.get("status"), "?"), r.get("date"), r.get("type"),
                r.get("kpi"), r.get("direction"), r.get("threshold"),
                r.get("sample", r.get("why", "-")), r.get("sample_date") or "-",
                "，迟到样本" if r.get("late_sample") else ""))
        print("→ 08-execution/flywheel/calibration-%s.json" % t.isoformat())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["snapshot", "evaluate", "gaps", "propose", "status",
                                    "lint", "evolve", "score"],
                    help="lint=指派合规检查（非零=本轮动作不合规）；evolve=写一条带指派的判定")
    ap.add_argument("--only", default="", help="propose 用：只生成这些 KPI 的动作（逗号分隔，按给定顺序）")
    ap.add_argument("--write", action="store_true",
                    help="propose 用：强制覆盖 next-actions.json（否则非周一只写候选文件）")
    ap.add_argument("--type", default="strengthen",
                    choices=list(JUDGMENT_TYPES) + ["measurement", "correction", "fix"],
                    help="evolve 用：判定类型")
    ap.add_argument("--change", default="", help="evolve 用：改了什么")
    ap.add_argument("--because", default="", help="evolve 用：为什么（根因）")
    ap.add_argument("--evidence", default="", help="evolve 用：证据路径/读数")
    ap.add_argument("--assignee", default="", help="evolve 用：指派到的档位或 schedule id（必填）")
    ap.add_argument("--predict", default="",
                    help="evolve 用（method/build/strengthen/stop/retire 必填）：KPI:higher|lower:阈值:观察窗天数")
    a = ap.parse_args()
    state = load(STATE, None)
    if not state:
        raise SystemExit("缺 state.json（KPI 定义），先建。")

    if a.cmd == "evolve":
        return cmd_evolve(a)
    if a.cmd == "score":
        score()
        return 0
    if a.cmd == "lint":
        broken, hist = lint_assignments()
        for b in broken:
            print("❌ " + b)
        print("历史欠账（%s 起判定类条目无 assignee）：%d 条" % (ASSIGNEE_RULE_SINCE, len(hist)))
        for h in hist[:10]:
            print("   · " + h)
        if broken:
            print("❌ 指派合规：%d 条不合规" % len(broken))
            return 1
        print("✅ 指派合规：next-actions 每条都有 action/assignee/due/evidence_expected")
        return 0

    if a.cmd == "snapshot":
        snap = snapshot()
        kpis = compute_kpis(snap, state)
        _prev_hist = (state.get("history") or [None])[-1]
        state["kpis_latest"] = {"date": today(), "values": kpis}
        # 同一天多次快照只留最后一条：否则「连续 N 轮 behind」会被同日重复灌水
        # （2026-11-23 实测：17 天的历史里有 43 条，看似连续 43 轮，实际是天数）
        _row = {"date": today(),
                "kpis": {k: v["value"] for k, v in kpis.items()},
                "statuses": {k: v["status"] for k, v in kpis.items()}}
        _hist = state.setdefault("history", [])
        if _hist and _hist[-1].get("date") == today():
            _hist[-1] = _row
        else:
            _hist.append(_row)
        save(STATE, state)
        # 自进化的闭环出口：KPI 状态迁移 → 自动写进化条目（此前只能手写）
        if _prev_hist:
            _old = {k: {"status": s, "name": (state["kpis"].get(k) or {}).get("name"),
                        "value": (_prev_hist.get("kpis") or {}).get(k),
                        "source": (state["kpis"].get(k) or {}).get("source")}
                    for k, s in (_prev_hist.get("statuses") or {}).items()}
            _moved = evolution_from_kpi_delta(
                {"date": _prev_hist.get("date"), "kpis": _old}, kpis)
            if _moved:
                print("→ 自动记录 %d 条 KPI 状态迁移到 evolutions.jsonl" % len(_moved))
        print(json.dumps(snap, ensure_ascii=False, indent=1))
        return 0

    if a.cmd == "evaluate":
        snap = snapshot()
        kpis = compute_kpis(snap, state)
        ch = evaluate(snap, kpis)
        print("本次裁决变化的假设:", ch or "无")
        # 2026-11-27：D1 凭证过期时不再崩溃，但必须把「降级」说出来——否则软门禁看着绿、询盘口径其实是旧数。
        _d1 = (snap or {}).get("d1") or {}
        if _d1.get("stale"):
            print("⚠️ D1 询盘口径降级（缓存）：%s" % str(_d1.get("source"))[:160])
        elif _d1.get("available") is False:
            print("⚠️ D1 询盘口径不可用：%s" % str(_d1.get("reason"))[:160])
        # 软门禁输出：判定没指派就不算判定（铁律 1），这里只告警不阻断发布
        _broken, _hist = lint_assignments()
        if _broken:
            print("⚠️ 指派合规：%d 条 next-actions 不合规（跑 flywheel.py lint 看明细）" % len(_broken))
        if _hist:
            print("⚠️ 历史无指派判定：%d 条（规则生效后累计）" % len(_hist))
        # 信用分配：判定命中率（只读，不写文件，避免门禁每跑一次就落一份报告）
        try:
            _cal = score(print_it=False, write=False)
            if _cal.get("decided"):
                print("校准：已裁决 %s 条 · 命中 %s（%s%%）· 待观察 %s · 无信息量 %s" % (
                    _cal["decided"], _cal["hits"], _cal["hit_rate"],
                    _cal["pending"], _cal.get("trivial", 0)))
        except Exception as e:  # noqa: BLE001
            print("⚠️ 校准失败：%s" % str(e)[:80])
        return 0

    snap = snapshot()
    kpis = compute_kpis(snap, state)
    if a.cmd == "gaps":
        for g in gaps(kpis):
            print("  [%s] %-22s %-6s %s" % (g["status"], g["kpi"], g["pod"], g["name"]))
        return 0
    if a.cmd == "propose":
        _only = [x.strip() for x in (a.only or "").split(",") if x.strip()]
        rows = propose(kpis, gaps(kpis), snap, only=_only or None)
        for s in rows:
            print("  → [%-10s|%s] %s\n      依据: %s\n      指派: %s（%s）· due %s\n      验收: %s" % (
                s["type"], s["pod"], s["action"], s.get("evidence", ""),
                s.get("assignee_title"), s.get("assignee"), s.get("due"),
                s.get("evidence_expected")))
        print("\n共 %d 条动作（%s）" % (
            len(rows), "复盘挑定，按给定顺序" if _only else "按依赖链根因给，不是把所有未达标都列一遍"))
        # 落盘：让每日/每周档位能消费"下一步该做什么"，而不是只停留在屏幕上
        # 归属规则（2026-11-26 修）：next-actions.json 是**周一复盘的契约**，只有
        #   ① 周一跑 propose ② 复盘挑定（--only）③ 显式 --write ④ 文件不存在
        # 才允许覆盖；其余日子只写 next-actions-candidates.json。
        # 起因：11-25 09:28 某日更跑了 propose，把 11-23 周一复盘的 3 条动作整份覆盖，
        # 导致周四中间裁决想核对"上轮完成率"时，上轮动作已经不存在了。
        try:
            import datetime as _dt
            _out = os.path.join(FW, "next-actions.json")
            _is_owner = (a.write or bool(_only) or _dt.date.today().weekday() == 0
                         or not os.path.exists(_out))
            if not _is_owner:
                _out = os.path.join(FW, "next-actions-candidates.json")
                print("（非周一日更：只写候选文件 %s；next-actions.json 归周一复盘）"
                      % os.path.basename(_out))
            _prev = load(_out, {}) or {}
            save(_out, {"generated_at": _dt.datetime.now().isoformat(timespec="seconds"),
                        "actions": rows, "acked": _prev.get("acked") or [],
                        "selected_by": "flywheel review" if _only else "propose chain"})
            print("（已落盘 %s，日报/周报复用）" % os.path.basename(_out))
        except Exception as e:  # noqa: BLE001
            print("（落盘失败：%s）" % str(e)[:80])
        return 0
    # status
    print("=== KPI 现状（%s）===" % today())
    for k, v in kpis.items():
        print("  %-28s %-8s 值=%-8s 目标=%-6s %s" % (
            k, v["pod"], v["value"], v["target"], v["status"]))
    ai = snap.get("ai_visibility") or {}
    if ai.get("available"):
        ga4_ai = ai.get("ga4_ai_referrals") or {}
        geo_ai = ai.get("external_geo_citations") or {}
        google_ai = ai.get("google_generative_ai") or {}
        surfaces = google_ai.get("surfaces") or {}
        print(
            "AI 可见度观察层（不计入 O1-O4）：freshness=%s · GA4=%s sessions · "
            "外部 GEO=%s/%s · GSC GenAI=%s [web=%s / multimodal=%s / discover=%s]"
            % (
                ai.get("freshness"),
                ga4_ai.get("sessions") if ga4_ai.get("available") else "unknown",
                geo_ai.get("cited") if geo_ai.get("available") else "unknown",
                geo_ai.get("checked") if geo_ai.get("available") else "unknown",
                google_ai.get("status", "unknown"),
                (surfaces.get("web") or {}).get("status", "missing"),
                (surfaces.get("webMultimodal") or {}).get("status", "missing"),
                (surfaces.get("discover") or {}).get("status", "missing"),
            )
        )
    else:
        print("AI 可见度观察层：%s" % ai.get("reason", "no_snapshot"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
