#!/usr/bin/env python3
"""weekly_five.py — 增长修复计划的「五个数」周报（2026-12-13 起）。

为什么只报五个数：12-12 门禁复盘证明，28 天滚动 KPI 会掩盖周维度下滑（点击 23→18 连跌四周，
28 天却一直是 81）。团队每周五 09:40 只看这五个数，其它一律当诊断项：

  1) 周点击        （GSC 无维度总量，本周 7 天 vs 上周 7 天）
  2) 周曝光        （同上）
  3) 唯一引用域    （08-execution/backlink/referring-domains.json，T1 权威度的唯一硬指标）
  4) 商业词进 ≤15 的条数（49 条商业意图查询清单里，本周位次 ≤15 的有几条）
  5) 询盘新增      （D1 submissions，窗口内新增条数；0 就写 0，读不到写 unknown）

口径与主看板一致：属性时区 America/Los_Angeles、end = 今天 − 2、dataState = all。
用法：python3 scripts/metrics/weekly_five.py [--json]
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

WS = "/Users/kerrychu/anari-charge-website"
sys.path.insert(0, os.path.join(WS, "scripts"))
sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))

PROPERTY_TZ = "America/Los_Angeles"
TARGETS_FILE = os.path.join(WS, "08-execution", "growth",
                            "2026-12-13-commercial-query-targets.json")
RD_LEDGER = os.path.join(WS, "08-execution", "backlink", "referring-domains.json")


def _pt_today():
    return dt.datetime.now(ZoneInfo(PROPERTY_TZ)).date()


def _totals(rows):
    i = sum(int(r.get("impressions") or 0) for r in rows)
    c = sum(int(r.get("clicks") or 0) for r in rows)
    return {"clicks": c, "impressions": i, "ctr": round(c / i * 100, 2) if i else 0.0}


def _effective_end(at):
    """GSC 实际返回数据的最后一天（比「今天-2」更真实；无数据日不能算进周窗口）。"""
    import gsc_pull as gp
    # 周报再退一天：T+2 的最后一天常是「有数但未定稿」，单独算一天会低估点击
    # （实测 12-05..12-11 只有 14 点击，而 12-04..12-10 有 18——差的正是那个未定稿日）。
    probe_end = _pt_today() - dt.timedelta(days=3)
    probe_start = probe_end - dt.timedelta(days=20)
    rows = gp.gsc(["date"], probe_start.isoformat(), probe_end.isoformat(), 100, at)
    got = sorted(r["keys"][0] for r in rows if int(r.get("impressions") or 0) > 0)
    return dt.date.fromisoformat(got[-1]) if got else probe_end


def gsc_weeks():
    import gsc_pull as gp
    at = gp.access_token()
    end = _effective_end(at)
    wk = (end - dt.timedelta(days=6), end)
    pw = (wk[0] - dt.timedelta(days=7), wk[0] - dt.timedelta(days=1))

    def tot(a, b):
        return _totals(gp.gsc([], a.isoformat(), b.isoformat(), 1000, at))

    return {"this": {"window": [wk[0].isoformat(), wk[1].isoformat()], **tot(*wk)},
            "prev": {"window": [pw[0].isoformat(), pw[1].isoformat()], **tot(*pw)}}, at, end


def referring_domains():
    """唯一引用域数（T1 的唯一硬指标）。"""
    try:
        d = json.load(open(RD_LEDGER, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"available": False, "error": str(e)[:120]}
    items = d.get("rows") or d.get("items") or d.get("entries") or []
    domains = set()
    for it in items:
        if not isinstance(it, dict):
            continue
        st = (it.get("status") or "").lower()
        # 只算「已验证有效」的引用域，与 referring_domains.py report 的口径一致
        if st != "active":
            continue
        dom = (it.get("domain") or "").lower()
        if not dom:
            u = it.get("url") or it.get("page_url") or ""
            m = re.match(r"https?://([^/]+)/?", u)
            dom = m.group(1).lower() if m else ""
        dom = dom.replace("www.", "").strip()
        if dom:
            domains.add(dom)
    return {"available": True, "unique_domains": len(domains), "domains": sorted(domains)}


def commercial_le15(at, end):
    """49 条商业词里，本周位次 ≤15 的有几条（查询维度只作参考，不用于 KPI）。"""
    try:
        tg = json.load(open(TARGETS_FILE, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"available": False, "error": str(e)[:120]}
    wanted = {t["query"] for t in tg.get("queries") or []}
    import gsc_pull as gp
    start = end - dt.timedelta(days=6)
    rows = gp.shape(gp.gsc(["query"], start.isoformat(), end.isoformat(), 1000, at), ["query"])
    hit = [r for r in rows if r["query"] in wanted]
    le15 = [r for r in hit if r["position"] <= 15]
    return {"available": True, "tracked": len(wanted), "seen": len(hit),
            "le15": len(le15), "window": [start.isoformat(), end.isoformat()]}


def inquiries(end):
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
        import d1_query as d1
        start = end - dt.timedelta(days=6)
        rows = d1.query("SELECT COUNT(*) AS n FROM submissions WHERE created_at >= '%s'" % start.isoformat())
        total = d1.query("SELECT COUNT(*) AS n FROM submissions")
        return {"available": True, "new_in_window": (rows or [{}])[0].get("n") or 0,
                "total": (total or [{}])[0].get("n") or 0}
    except (Exception, SystemExit) as e:  # noqa: BLE001
        return {"available": False, "error": "%s: %s" % (type(e).__name__, str(e)[:120])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    weeks, at, end = gsc_weeks()
    rd = referring_domains()
    comm = commercial_le15(at, end)
    inq = inquiries(end)
    cur, prev = weeks["this"], weeks["prev"]
    dd = lambda x, y: round((x - y) / y * 100, 1) if y else None  # noqa: E731
    out = {
        "generated_at": dt.datetime.now(ZoneInfo(PROPERTY_TZ)).isoformat(timespec="seconds"),
        "basis": {"property_tz": PROPERTY_TZ, "data_state": "all", "end": end.isoformat()},
        "weekly_clicks": {**cur, "prev": prev, "change_pct": dd(cur["clicks"], prev["clicks"])},
        "weekly_impressions": {"this": cur["impressions"], "prev": prev["impressions"],
                               "change_pct": dd(cur["impressions"], prev["impressions"])},
        "referring_domains": rd,
        "commercial_queries_le15": comm,
        "inquiries": inq,
    }
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    print("== 五个数（%s..%s，PT，all）==" % (cur["window"][0], cur["window"][1]))
    print("  1) 周点击   %s  vs %s  (%+.1f%%)" % (cur["clicks"], prev["clicks"],
                                                 dd(cur["clicks"], prev["clicks"]) or 0))
    print("  2) 周曝光   %s  vs %s  (%+.1f%%)" % (cur["impressions"], prev["impressions"],
                                                 dd(cur["impressions"], prev["impressions"]) or 0))
    print("  3) 唯一引用域 %s" % (rd.get("unique_domains") if rd.get("available") else "unknown"))
    print("  4) 商业词进≤15  %s / %s（本周见到 %s 条）" % (
        comm.get("le15", "?"), comm.get("tracked", "?"), comm.get("seen", "?")))
    print("  5) 询盘新增   %s（累计 %s）" % (
        inq.get("new_in_window", "unknown"), inq.get("total", "unknown")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
