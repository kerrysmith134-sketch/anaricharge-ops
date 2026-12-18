#!/usr/bin/env python3
"""daily_dashboard.py — R6 每日看板数据文件生成器。

为什么单独一个脚本（而不是在 north_star.py 里加）：
  1) north_star.py 的窗口是「今天往前 N 天」，包含未 finalize 的今天；
     本文件按任务书用「昨天往前 N 天」，并把未 finalize 的日期显式标出来。
  2) 任务书要求的前 10 页、环比、周环比、0 点击页是固定字段，
     需要落成一份可被外部消费的 JSON（08-execution/daily/dashboard-<day>.json）。

口径（AGENTS.md §3 铁律）：
  - KPI 只用 GSC **页面维度** 或 **无维度总量**；
  - 查询词维度在低流量站会因匿名化丢约 60% 展示（本轮 1013/2824），
    只放进原始文件供选题参考，**不参与任何 KPI 计算**；
  - GSC 有 finalize 延迟（T+2~T+3），API 不返回的日期按「未 finalize」处理，
    绝不当作 0 流量；周环比因此同时给出「按任务书窗口」和「只用已 finalize 日」
    两个口径，判读以后者为准。

用法：
  # 先用官方脚本拉原始数据（任务书第 2 步）
  python3 scripts/gsc_pull.py --start <start> --end <end> ... \
      --out 08-execution/daily/gsc-YYYYMMDD.json
  # 再生成看板
  python3 scripts/metrics/daily_dashboard.py [--day YYYY-MM-DD] [--days 28]
"""
import argparse
import datetime as dt
import json
import os
import sys

WS = "/Users/kerrychu/anari-charge-website"
DAILY = os.path.join(WS, "08-execution", "daily")

sys.path.insert(0, os.path.join(WS, "scripts"))
import gsc_pull as gp  # noqa: E402


# ---------- 小工具 ----------

def _iso(d):
    return d.isoformat()


def totals(rows):
    """页面维度/无维度行 → 总量。位次按展示加权（简单平均会误读）。"""
    c = sum(int(r.get("clicks") or 0) for r in rows)
    i = sum(int(r.get("impressions") or 0) for r in rows)
    w = sum(float(r.get("position") or 0) * int(r.get("impressions") or 0) for r in rows)
    return {
        "clicks": c,
        "impressions": i,
        "ctr": round(c / i * 100, 2) if i else 0.0,
        "avg_position_weighted": round(w / i, 2) if i else 0.0,
        "pages": len(rows),
    }


def change(cur, prev):
    """总量变化率。prev 为 0 时返回 None（不编 -100%/无穷大）。"""
    if prev in (None, 0) or cur is None:
        return None
    return round((cur - prev) / prev * 100, 2)


def diff_stats(cur, prev):
    return {
        "clicks": change(cur.get("clicks"), prev.get("clicks")),
        "impressions": change(cur.get("impressions"), prev.get("impressions")),
        "ctr_pp": round((cur.get("ctr") or 0) - (prev.get("ctr") or 0), 2),
        "avg_position_delta": round((cur.get("avg_position_weighted") or 0)
                                    - (prev.get("avg_position_weighted") or 0), 2),
    }


def split_totals(t, label=None):
    d = dict(t)
    if label:
        d = {"window": label, **d}
    return d


def strip_none(obj):
    """递归删掉值为 None 的键（W19 §⑥：null 字段省略，历史踩坑 plan.md:230）。"""
    if isinstance(obj, dict):
        return {k: strip_none(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, list):
        return [strip_none(v) for v in obj]
    return obj


def monday_of(d):
    return d - dt.timedelta(days=d.weekday())


# ---------- 主流程 ----------


# ---------- cohort 拆分（2026-11-13 新增） ----------
# 为什么要它：页均展示从 16.9 掉到 13.8，不是内容变差，是**分母膨胀**——
# 页面数 188→272（+46%）而展示只 +18%。没有按页面龄分层，就看不出「新页没成熟」
# 和「老页在退步」的区别，容易把结构问题误判成质量问题。
REPO = os.path.join(WS, "06-site", "anari-new-site")
AGE_CACHE = os.path.join(WS, "ops", "page-age.json")


def _sitemap_paths():
    """本地 sitemap 的 URL 路径集合（不含域名，去掉尾斜杠）。"""
    import re
    p = os.path.join(REPO, "site", "sitemap.xml")
    if not os.path.exists(p):
        return []
    xml = open(p, encoding="utf-8").read()
    out = []
    for u in re.findall(r"<loc>(.*?)</loc>", xml):
        path = u.replace("https://www.anaricharge.com", "").replace("http://www.anaricharge.com", "")
        out.append(path.rstrip("/") or "/")
    return out



def _audit_rows_ok(d):
    """审计文件的逐页数组是否可信：>=50 条、且 >=80% 是单条 http URL。

    2026-12-13 事故：某次全量审计只写了 1 条结果，url 字段是逗号拼接的 400+ 个 URL，
    看板照单全收 → 「已收录 0 页 / 未收录 414」。坏文件不能当数据用。
    """
    rows = d.get("rows") or d.get("results") or []
    if not isinstance(rows, list) or len(rows) < 50:
        return []
    ok = 0
    for r in rows:
        u = r.get("url") if isinstance(r, dict) else None
        if isinstance(u, str) and u.startswith("http") and "," not in u:
            ok += 1
    return rows if ok >= 0.8 * len(rows) else []


def _pick_audit():
    """从新到旧挑第一个可信的全量审计文件；跳过坏文件。"""
    import glob as _g
    cands = [x for x in _g.glob(os.path.join(WS, "08-execution", "tech", "index-coverage*.json"))
             if "full" in os.path.basename(x)]
    for p in sorted(cands, key=os.path.getmtime, reverse=True):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        rows = _audit_rows_ok(d)
        if rows:
            return p, d, rows
    return None, None, []

def _page_file(path):
    base = os.path.join(REPO, "site")
    p = path.strip("/")
    cands = ([os.path.join(base, p, "index.html"), os.path.join(base, p + ".html"),
              os.path.join(base, p)] if p else [os.path.join(base, "index.html")])
    for c in cands:
        if os.path.isfile(c):
            return os.path.relpath(c, REPO)
    return None


def _first_commit(relfile, cache):
    """页面首次提交日期（git --diff-filter=A）。结果进 ops/page-age.json 缓存，
    否则每天 272 次 git 调用会拖慢看板。"""
    if relfile in cache:
        return cache[relfile] or None
    import subprocess
    try:
        r = subprocess.run(["git", "-C", REPO, "log", "--diff-filter=A",
                            "--format=%ad", "--date=short", "--reverse", "--", relfile],
                           capture_output=True, text=True, timeout=20)
        val = (r.stdout.strip().split("\n")[0] if r.stdout.strip() else "") or ""
    except Exception:  # noqa: BLE001
        val = ""
    cache[relfile] = val
    return val or None


def position_by_age(gsc_pages, day):
    """位次按页龄拆分（2026-11-26）：新页排得深会拖坏全站位次，必须分开看。
    返回 mature_ge14d / new_lt14d 的 {pages, impressions, clicks, position}。
    """
    cache = {}
    try:
        cache = json.load(open(AGE_CACHE, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        cache = {}
    per = {}
    for r in gsc_pages:
        u = (r.get("page") or "").replace("http://", "https://")
        key = u.replace("https://www.anaricharge.com", "")
        key = key.split("?")[0].split("#")[0].rstrip("/") or "/"
        entry = per.setdefault(key, {"imp": 0, "clicks": 0, "w": 0.0})
        imp = int(r.get("impressions") or 0)
        entry["imp"] += imp
        entry["clicks"] += int(r.get("clicks") or 0)
        entry["w"] += imp * float(r.get("position") or 0)
    out = {}
    for label, want_new in (("mature_ge14d", False), ("new_lt14d", True)):
        pages = imp = clicks = w = 0
        for path, e in per.items():
            relfile = _page_file(path)
            fd = _first_commit(relfile, cache) if relfile else None
            age = None
            if fd:
                try:
                    age = (day - dt.date.fromisoformat(fd)).days
                except Exception:  # noqa: BLE001
                    age = None
            is_new = True if age is None else age < 14
            if is_new != want_new:
                continue
            pages += 1; imp += e["imp"]; clicks += e["clicks"]; w += e["w"]
        out[label] = {"pages": pages, "impressions": imp, "clicks": clicks,
                      "position": round(w / imp, 2) if imp else None}
    return out


def position_quality(cur_rows, prev_rows):
    """位次质量的「固定队列 + 分簇 + 构成分解」（2026-11-26 归因后加入）。

    为什么不用单一加权位次：全站「曝光加权位次」会被产能污染——markets pSEO 页
    每天新增，位次 40–70 的曝光占比上升，即使所有老页都进步，加权均值也会变差。
    11-26 归因实测：加权位次 +4.27 里 +4.09 来自曝光构成（mix），/blog/ 内容页
    同期 19.58→18.29（变好）。

    返回：三队列（both/entrants/exits）的加权位次与中位数、both 的
    「自身位次变化 + 曝光构成变化」分解（应满足 own + mix = delta）、按路径前缀分簇。
    """
    def norm(u):
        u = (u or "").replace("http://", "https://").replace("https://www.anaricharge.com", "")
        return u.split("?")[0].split("#")[0].rstrip("/") or "/"

    def index(rows):
        out = {}
        for r in rows:
            page = r.get("page")
            if not page and r.get("keys"):
                page = r["keys"][0]
            k = norm(page)
            e = out.setdefault(k, {"i": 0, "c": 0, "w": 0.0})
            imp = int(r.get("impressions") or 0)
            e["i"] += imp
            e["c"] += int(r.get("clicks") or 0)
            e["w"] += imp * float(r.get("position") or 0)
        return out

    cur, prev = index(cur_rows), index(prev_rows)
    both = set(cur) & set(prev)
    ent = set(cur) - set(prev)
    ex = set(prev) - set(cur)

    def wpos(d, keys):
        den = sum(d[k]["i"] for k in keys)
        return round(sum(d[k]["w"] for k in keys) / den, 2) if den else None

    def med(d, keys):
        vals = [d[k]["w"] / d[k]["i"] for k in keys if d[k]["i"]]
        vals.sort()
        if not vals:
            return None
        n = len(vals)
        return round(vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2, 2)

    res = {"cohorts": {}, "prefixes": {}, "note": (
        "both=两窗口都有曝光的固定队列（看它，别看全站加权）；"
        "entrants/exits=新进/退出曝光；前缀分簇用于区分 pSEO 与内容页。"
        "加权=曝光加权，median=页面中位数（不被曝光结构放大）。")}
    for name, keys, d in (("both", both, cur), ("entrants", ent, cur), ("exits", ex, prev)):
        if keys:
            res["cohorts"][name] = {"pages": len(keys),
                                    "impressions": sum(d[k]["i"] for k in keys),
                                    "weighted_position": wpos(d, keys),
                                    "median_position": med(d, keys)}

    if both:
        imp_r = sum(cur[k]["i"] for k in both)
        rb, pb = wpos(cur, both), wpos(prev, both)
        own = sum(cur[k]["i"] * (cur[k]["w"] / max(cur[k]["i"], 1) - prev[k]["w"] / max(prev[k]["i"], 1))
                  for k in both) / imp_r if imp_r else 0
        mix = (sum(cur[k]["i"] * (prev[k]["w"] / max(prev[k]["i"], 1)) for k in both) / imp_r - pb) if imp_r else 0
        res["decomposition_both"] = {"recent_weighted_position": rb, "prior_weighted_position": pb,
                                     "delta": round((rb or 0) - (pb or 0), 2),
                                     "own_position_change": round(own, 2),
                                     "impression_mix_effect": round(mix, 2),
                                     "check_sum": round(own + mix, 2)}

    for pref in ("/blog/", "/markets/", "/products/", "/turnkey/", "/solutions/",
                 "/cost/", "/regulations/", "/cases/", "/tools/", "/academy/"):
        keys = [k for k in both if k.startswith(pref)]
        if not keys:
            continue
        a, b = wpos(prev, keys), wpos(cur, keys)
        res["prefixes"][pref] = {
            "pages": len(keys),
            "impressions_prior": sum(prev[k]["i"] for k in keys),
            "impressions_recent": sum(cur[k]["i"] for k in keys),
            "weighted_position_prior": a, "weighted_position_recent": b,
            "delta": round((b or 0) - (a or 0), 2),
            "median_position_prior": med(prev, keys), "median_position_recent": med(cur, keys),
        }
    res["verdict"] = {"blog_delta": (res["prefixes"].get("/blog/") or {}).get("delta"),
                      "rule": "位次目标看 /blog/ 与 both 队列中位数；markets 与商业页单列观察。"}
    return res

def cohort_block(gsc_pages, day, days, want_cache=False):
    """按页面龄分层：页数 / 展示 / 点击 / 页均展示（折算月）。

    - 页面龄 = 该页**首次提交**到看板日期的天数（不是 lastmod，避免改文案把老页算成新页）
    - 展示/点击来自 GSC 页面维度（同一窗口）
    - 页均展示按月折算：impr / pages * 30/days，与 KPI `A.impressions_per_page_month` 同口径
    """
    cache = {}
    try:
        cache = json.load(open(AGE_CACHE, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        cache = {}

    # GSC 页面 → 路径（归一化；http/https 都算同一页）
    impr, clicks = {}, {}
    for r in gsc_pages:
        u = (r.get("page") or "").replace("http://", "https://")
        key = u.replace("https://www.anaricharge.com", "")
        key = key.split("?")[0].split("#")[0].rstrip("/") or "/"
        impr[key] = impr.get(key, 0) + int(r.get("impressions") or 0)
        clicks[key] = clicks.get(key, 0) + int(r.get("clicks") or 0)

    buckets = {"<7d": [0, 0, 0], "7-13d": [0, 0, 0],
               "14-27d": [0, 0, 0], ">=28d": [0, 0, 0], "unknown-age": [0, 0, 0]}
    for path in _sitemap_paths():
        relfile = _page_file(path)
        fd = _first_commit(relfile, cache) if relfile else None
        if not fd:
            b = "unknown-age"
        else:
            try:
                age = (day - dt.date.fromisoformat(fd)).days
            except Exception:  # noqa: BLE001
                b = "unknown-age"
            else:
                b = ("<7d" if age < 7 else "7-13d" if age < 14
                     else "14-27d" if age < 28 else ">=28d")
        buckets[b][0] += 1
        buckets[b][1] += impr.get(path, 0)
        buckets[b][2] += clicks.get(path, 0)

    def _row(v):
        n, im, cl = v
        return {"pages": n, "impressions": im, "clicks": cl,
                "impr_per_page_month": round(im / n * 30 / days, 1) if n else None}

    rows = {k: _row(v) for k, v in buckets.items()}
    mature_n = rows[">=28d"]["pages"] + rows["14-27d"]["pages"]
    mature_im = rows[">=28d"]["impressions"] + rows["14-27d"]["impressions"]
    new_n = rows["<7d"]["pages"] + rows["7-13d"]["pages"]
    new_im = rows["<7d"]["impressions"] + rows["7-13d"]["impressions"]
    res = {
        "by_age": rows,
        "mature_ge14d": {"pages": mature_n, "impressions": mature_im,
                         "impr_per_page_month": round(mature_im / mature_n * 30 / days, 1)
                         if mature_n else None},
        "new_lt14d": {"pages": new_n, "impressions": new_im,
                      "impr_per_page_month": round(new_im / new_n * 30 / days, 1)
                      if new_n else None},
        "share_new_pages_pct": round(new_n / (mature_n + new_n) * 100, 1) if (mature_n + new_n) else None,
        "note": ("页龄取页面首次 git 提交日；页均展示按月折算，与 KPI 同口径。"
                 "新页占比越高，全站页均展示越低——这是分母效应，不是内容质量下降。"
                 "口径警告：页龄取「文件首次提交」，仓库重构/文件搬家会让老内容显得新（本轮 156 页 <7d，"
                 "但同期站点实际只净增 84 页），所以只看相对趋势，不看绝对页龄。"),
    }

    # 补充口径（更客观）：按「是否已收录」拆，不依赖 git 年龄
    try:
        latest, cov, _rows = _pick_audit()
        if latest:
            idx = {}
            # 2026-12-05：新审计输出把逐页数组放在 results（旧版是 rows），两种都认
            for r in _rows:
                u = (r.get("url") or "").replace("http://", "https://")
                key = u.replace("https://www.anaricharge.com", "").rstrip("/") or "/"
                idx[key] = (r.get("verdict") == "PASS")
            grp = {"indexed": [0, 0, 0], "not_indexed": [0, 0, 0]}
            for path in _sitemap_paths():
                g = "indexed" if idx.get(path) else "not_indexed"
                grp[g][0] += 1
                grp[g][1] += impr.get(path, 0)
                grp[g][2] += clicks.get(path, 0)
            res["by_index_status"] = {k: _row(v) for k, v in grp.items()}
            res["index_status_source"] = {
                "file": os.path.basename(latest),
                "audited_at": cov.get("generated_at"),
            }
    except Exception as e:  # noqa: BLE001
        res["by_index_status_note"] = "读取收录审计失败: %s" % str(e)[:120]

    if want_cache:
        return res, cache
    return res


def build(day, days, raw_path, lag_days=2, end_override=None):
    # 2026-11-24 口径修订：GSC 最近 1-2 天未定稿，窗口末端留 T+2；
    # 日期边界按属性时区 America/Los_Angeles（不是本地时区）。
    # end_override：运行日（本地日期，用于命名）与属性时区「今天」差一天时，
    # 显式指定窗口末端，避免为了对齐窗口去谎报 lag_days。
    end = dt.date.fromisoformat(end_override) if end_override else day - dt.timedelta(days=lag_days)
    start = end - dt.timedelta(days=days - 1)
    c_end = start - dt.timedelta(days=1)
    c_start = c_end - dt.timedelta(days=days - 1)

    # 任务书字面的「本周 / 上周」= 请求窗口最后 7 天 vs 再前 7 天
    wk_end, wk_start = end, end - dt.timedelta(days=6)
    pw_end, pw_start = wk_start - dt.timedelta(days=1), wk_start - dt.timedelta(days=7)

    out = {
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "day": _iso(day),
        "role": "R6 数据分析师",
        "property": "sc-domain:anaricharge.com",
        "ga4": "G-MT63H5Q8EV",
        "window": {"start": _iso(start), "end": _iso(end), "days": days},
        "method": {"property_tz": "America/Los_Angeles", "lag_days": lag_days,
                   "data_state": "all",
                   "note": "窗口末端留 T+2 定稿；日期边界按 GSC 属性时区"},
        "raw_gsc_file": os.path.relpath(raw_path, WS),
    }

    # --- 认证 ---
    try:
        at = gp.access_token()
    except Exception as e:  # noqa: BLE001
        out.update({
            "auth": {"gsc": "failed", "ga4": "unknown"},
            "error": "OAuth refresh_token 换 access_token 失败: %s: %s"
                     % (type(e).__name__, str(e)[:300]),
            "retry_suggestion": [
                "检查 ~/Documents/kimi/workspace/.secrets/gsc-oauth.json 是否仍存在且未过期（只读引用，不要复制/打印内容）",
                "确认 refresh_token 未被用户撤销、系统时间正确（OAuth 对时钟偏移敏感）",
                "网络/代理异常时先 curl -sI https://oauth2.googleapis.com/token 确认可达，再重跑 gsc_pull.py",
                "重试用尽仍失败：停止产出数字，人工在 GSC 后台导出 CSV 备查；不得用旧文件冒充新数据",
            ],
            "numbers_produced": False,
        })
        return out

    out["auth"] = {"gsc": "ok", "ga4": None}

    # --- 原始文件（gsc_pull.py 产物）；缺失/窗口不符则当场拉一次 ---
    raw = None
    raw_note = None
    if os.path.exists(raw_path):
        try:
            cand = json.load(open(raw_path, encoding="utf-8"))
            if ((cand.get("window") or {}).get("start") == _iso(start)
                    and (cand.get("window") or {}).get("end") == _iso(end)):
                raw = cand
            else:
                raw_note = "原始文件窗口 %s 与期望窗口不一致，已改用当场拉取" % (
                    cand.get("window"))
        except Exception as e:  # noqa: BLE001
            raw_note = "原始文件不可读（%s），已改用当场拉取" % str(e)[:120]
    else:
        raw_note = "原始文件不存在，已改用当场拉取"

    if raw is None:
        pages_rows = gp.gsc(["page"], _iso(start), _iso(end), 1000, at)
        raw = {
            "pages": gp.shape(pages_rows, ["page"]),
            "page_totals": totals(pages_rows),
            "pages_with_impressions": sum(1 for r in pages_rows if (r.get("impressions") or 0) > 0),
            "ga4_events": None,
        }
        try:
            rep = gp.ga4({
                "dateRanges": [{"startDate": _iso(start), "endDate": _iso(end)}],
                "metrics": [{"name": "eventCount"}],
                "dimensions": [{"name": "eventName"}],
                "limit": 100,
            }, at)
            raw["ga4_events"] = [
                {r["dimensionValues"][0]["value"]: int(r["metricValues"][0]["value"])}
                for r in rep.get("rows") or []
            ]
        except Exception as e:  # noqa: BLE001
            raw["ga4_error"] = "%s: %s" % (type(e).__name__, str(e)[:200])

    pages_raw = raw.get("pages") or []
    # 2026-11-26 KPI 口径净化：剔除已 301 的旧 URL（GSC 仍会记它们的展示/位次）
    try:
        import kpi_hygiene as _kh
        pages, _excluded = _kh.split_redirected(pages_raw)
        _excl_impr = sum((r.get("impressions") or 0) for r in _excluded)
    except Exception:  # noqa: BLE001
        pages, _excluded, _excl_impr = pages_raw, [], 0
    page_totals = raw.get("page_totals") or totals(pages)

    # 口径可复现：把 gsc_pull 的 method（dataState/属性时区/拉取时点）与 daily 原样带进看板
    if isinstance(raw.get("method"), dict):
        out["method"].update(raw["method"])
    if raw.get("daily"):
        out["daily"] = raw["daily"]
        out["daily_note"] = ("来自 gsc_pull.py 的 date 维度序列（dataState=all）。"
                             "与页面维度 KPI 不完全相等，KPI 以页面维度为准。")

    # --- 数据 finalize 边界：按 date 维度看 API 最后返回的是哪天 ---
    effective_end = None
    daily_series = []
    try:
        drows = gp.gsc(["date"], _iso(start), _iso(end), 1000, at)
        for r in sorted(drows, key=lambda x: x["keys"][0]):
            daily_series.append({
                "date": r["keys"][0],
                "clicks": int(r.get("clicks") or 0),
                "impressions": int(r.get("impressions") or 0),
                "ctr": round(float(r.get("ctr") or 0) * 100, 2),
                "position": round(float(r.get("position") or 0), 1),
            })
        got = sorted(r["keys"][0] for r in drows if int(r.get("impressions") or 0) > 0)
        if got:
            effective_end = dt.date.fromisoformat(got[-1])
    except Exception as e:  # noqa: BLE001
        out.setdefault("errors", []).append("date 维度探测失败: %s" % str(e)[:160])
    if daily_series:
        out["daily_series"] = daily_series
        out["daily_series_note"] = (
            "GSC 日期维度，只用于看趋势形状。其行之和与页面维度 KPI 不完全相等"
            "（GSC 聚合/匿名化差异：日期维度行之和通常略低于页面维度总量），"
            "KPI 以页面维度为准。")

    # --- 主体 KPI（无维度总量）---
    # 2026-11-28 口径修订：headline 改用**无维度总量**。
    # 原因：页面维度合计受长尾页阈值效应放大且随窗口漂移 —— 同一周实测
    # page-dim 2,379 vs date/nodim 1,936（+23%），另一周只差 +3%，
    # 于是「本周 vs 上周」会凭空出现 −13% 的假跌。nodim 与 date 维度自洽、
    # 也与 GSC 网页总数一致，适合当 KPI；页面维度保留做逐页分析。
    nd_total = totals(gp.gsc([], _iso(start), _iso(end), 1000, at))
    out.update({
        "clicks": nd_total.get("clicks"),
        "impressions": nd_total.get("impressions"),
        "ctr": nd_total.get("ctr"),
        "avg_position_weighted": nd_total.get("avg_position_weighted"),
        "kpi_basis": "no-dimension total（与 GSC 网页一致；页面维度仅用于逐页分析）",
        "page_dimension": {"clicks": page_totals.get("clicks"),
                           "impressions": page_totals.get("impressions"),
                           "ctr": page_totals.get("ctr"),
                           "avg_position_weighted": page_totals.get("avg_position_weighted")},
        "pages_with_impressions": raw.get("pages_with_impressions"),
        "pages_scanned": len(pages),
        "position_split": position_by_age(pages, day),
        "kpi_hygiene": {"excluded_redirect_pages": len(_excluded),
                        "excluded_redirect_impressions": _excl_impr,
                        "note": "已剔除 301 源 URL（GSC 残留展示/差位次会拖坏加权位次）"},
        "top_pages": sorted(pages, key=lambda p: -(p.get("impressions") or 0))[:10],
    })
    # 向后兼容：W19 老字段名 position = 加权平均位次（W1 消费时两个名字都能用）
    out["position"] = out["avg_position_weighted"]
    if effective_end:
        out["effective_data_end"] = _iso(effective_end)
        lag = (end - effective_end).days
        out["data_lag_days"] = lag
        if lag > 0:
            out["data_lag_note"] = (
                "GSC 只返回至 %s（距请求窗口末端 %s 差 %d 天，属正常 finalize 延迟 T+2~T+3）。"
                "未返回的日期不是 0 流量，而是尚未 finalize；窗口末端 %d 天数据缺失，"
                "任何含这些日期的环比都会被低估。"
                % (_iso(effective_end), _iso(end), lag, lag))
    out["query_dimension_dropped_pct"] = None
    qt = raw.get("query_totals") or {}
    if qt.get("impressions") and page_totals.get("impressions"):
        dropped = 1 - qt["impressions"] / page_totals["impressions"]
        out["query_dimension_dropped_pct"] = round(dropped * 100, 1)
    out["basis"] = (
        "GSC 页面维度（page dimension）。查询词维度展示为 %s，页面维度为 %s"
        "（匿名化丢 %.0f%% 展示），按 AGENTS.md §3 只用于选题参考、不进 KPI。"
        % (qt.get("impressions"), page_totals.get("impressions"),
           (out["query_dimension_dropped_pct"] or 0)))

    # 交叉核对：同一窗口的无维度总量。两者都符合 §3 口径，但 GSC 聚合后数值不同。
    # 本看板统一用页面维度（与历史 north-star 序列一致），差额只作提示、不参与计算。
    try:
        nd = nd_total
        out["cross_check"] = {
            "no_dimension_total": {"clicks": nd["clicks"],
                                   "impressions": nd["impressions"],
                                   "ctr": nd["ctr"],
                                   "avg_position_weighted": nd["avg_position_weighted"]},
            "page_dimension_total": {"clicks": page_totals.get("clicks"),
                                     "impressions": page_totals.get("impressions")},
            "note": ("无维度总量与 date 维度自洽，作为 KPI；页面维度合计会被长尾"
                     "阈值效应放大且逐窗口漂移（实测同期 +3% ~ +23%），只用于逐页分析。"),
        }
    except Exception as e:  # noqa: BLE001
        out.setdefault("errors", []).append("无维度总量核对失败: %s" % str(e)[:160])

    # --- GA4 ---
    raw_events = raw.get("ga4_events") or []
    events = {}
    for e in raw_events:
        if isinstance(e, dict) and e:
            k = list(e.keys())[0]
            events[k] = list(e.values())[0]
    out["ga4_events"] = events or None
    if events:
        out["ga4_note"] = ("GA4 事件数为观测口径，含内部测试提交；"
                           "真实询盘以 D1 submissions 为准（见 inquiries_d1）。")
    # --- GA4 漏斗（询盘页口径；2026-11-16 CRO 对账后新增）---
    try:
        import ga4_query as gq
        body = {
            "dateRanges": [{"startDate": _iso(start), "endDate": _iso(end)}],
            "dimensions": [{"name": "eventName"}, {"name": "date"}],
            "metrics": [{"name": "eventCount"}],
            "dimensionFilter": {"andGroup": {"expressions": [
                {"filter": {"fieldName": "pagePath",
                            "stringFilter": {"matchType": "EXACT", "value": "/inquiry"}}},
                {"filter": {"fieldName": "eventName", "inListFilter": {
                    "values": ["form_start", "submit_attempt", "submit_failure",
                               "form_submit", "generate_lead"]}}},
                gq.diag_exclusion(),
            ]}},
            "limit": 200,
        }
        r = gq.post("runReport", body)
        if "error" not in r:
            f, by_date = {}, {}
            for row in r.get("rows", []):
                ev = row["dimensionValues"][0]["value"]
                # 注意：这里**不能**用 day 作循环变量——它会把 build() 的日期参数
                # 覆盖成字符串，导致后面的 cohort 页龄分层全部落到 unknown-age、
                # 周序列拉取报 'str' object has no attribute 'weekday'（2026-11-22 修）。
                dayk = row["dimensionValues"][1]["value"]
                v = int(row["metricValues"][0]["value"])
                f[ev] = f.get(ev, 0) + v
                by_date.setdefault(dayk, {})[ev] = by_date.setdefault(dayk, {}).get(ev, 0) + v
            out["ga4_funnel_inquiry_page"] = f or None
            out["ga4_funnel_by_date"] = dict(sorted(by_date.items())) or None
            out["ga4_funnel_note"] = (
                "仅 /inquiry（不含 /inquiry.html 与 es/ru 旧路径）；窗口内含 2026-11-09 "
                "GTM 自构建测试事件，真实期口径见 "
                "08-execution/refresh/2026-11-16-cro-funnel-reconciliation.md")
    except Exception as e:  # noqa: BLE001
        out.setdefault("errors", []).append("GA4 漏斗口径失败: %s" % str(e)[:160])
    if raw.get("ga4_error"):
        out["ga4_error"] = raw["ga4_error"]
        out["auth"]["ga4"] = "failed"
    elif events:
        out["auth"]["ga4"] = "ok"
    else:
        out["auth"]["ga4"] = "no_rows"

    # --- 28 天环比（页面维度，重算；不用 gsc_pull 的查询词维度 compare）---
    cmp_rows = gp.gsc([], _iso(c_start), _iso(c_end), 1000, at)
    cmp_tot = totals(cmp_rows)
    out["compare"] = {
        "window": {"start": _iso(c_start), "end": _iso(c_end), "days": days},
        **{k: cmp_tot[k] for k in ("clicks", "impressions", "ctr", "avg_position_weighted")},
        "change_pct": diff_stats(
            {k: out[k] for k in ("clicks", "impressions", "ctr", "avg_position_weighted")},
            cmp_tot),
        "note": "环比按无维度总量重算（与 headline 同口径）；gsc_pull.py 的 compare "
                "字段是查询词维度，按 §3 口径不用于 KPI。",
    }

    # --- 衍生指标①：有曝光但 0 点击（展示 ≥ 40）---
    zero = [p for p in pages
            if (p.get("impressions") or 0) >= 40 and (p.get("clicks") or 0) == 0]
    zero.sort(key=lambda p: -(p.get("impressions") or 0))
    out["derived"] = {
        "zero_click_pages_ge40": {
            "threshold_impressions": 40,
            "count": len(zero),
            "impressions_at_stake": sum(p.get("impressions") or 0 for p in zero),
            "list": [{"page": p["page"], "impressions": p["impressions"],
                      "position": p["position"]} for p in zero],
        },
    }

    # --- 衍生指标③：按页面龄分层（回答「页均展示为什么掉」）---
    try:
        co, cache = cohort_block(pages, day, days, want_cache=True)
        out["derived"]["cohort"] = co
        os.makedirs(os.path.dirname(AGE_CACHE), exist_ok=True)
        json.dump(cache, open(AGE_CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:  # noqa: BLE001
        out.setdefault("errors", []).append("cohort 计算失败: %s" % str(e)[:160])

    # --- 衍生指标②：本周 vs 上周（任务书字面窗口）---
    # 2026-12-14：末端那天常「有数未定稿」，先退到 effective_end-1 再取 7 天，
    # 与 weekly_five.py 同口径（否则周点击会被低估，12-05..11 只有 14 vs 真实的 18）。
    if effective_end:
        wk_end = min(end, effective_end - dt.timedelta(days=1))
        wk_start = wk_end - dt.timedelta(days=6)
        pw_end = wk_start - dt.timedelta(days=1)
        pw_start = pw_end - dt.timedelta(days=6)
    wk = totals(gp.gsc([], _iso(wk_start), _iso(wk_end), 1000, at))
    pw = totals(gp.gsc([], _iso(pw_start), _iso(pw_end), 1000, at))
    wow = {
        "current": {"window": {"start": _iso(wk_start), "end": _iso(wk_end)}, **wk},
        "previous": {"window": {"start": _iso(pw_start), "end": _iso(pw_end)}, **pw},
        "change_pct": diff_stats(wk, pw),
        "ctr_pp": round((wk["ctr"] or 0) - (pw["ctr"] or 0), 2),
        "avg_position_delta": round((wk["avg_position_weighted"] or 0)
                                    - (pw["avg_position_weighted"] or 0), 2),
    }

    # 只用已 finalize 的日期做同口径 7 天对比（避免把「缺失日」读成「下跌」）
    comp = None
    if effective_end:
        ce, cs = effective_end, effective_end - dt.timedelta(days=6)
        pe, ps = cs - dt.timedelta(days=1), cs - dt.timedelta(days=7)
        c7 = totals(gp.gsc([], _iso(cs), _iso(ce), 1000, at))
        p7 = totals(gp.gsc([], _iso(ps), _iso(pe), 1000, at))
        comp = {
            "current": {"window": {"start": _iso(cs), "end": _iso(ce)}, **c7},
            "previous": {"window": {"start": _iso(ps), "end": _iso(pe)}, **p7},
            "change_pct": diff_stats(c7, p7),
            "ctr_pp": round((c7["ctr"] or 0) - (p7["ctr"] or 0), 2),
            "avg_position_delta": round((c7["avg_position_weighted"] or 0)
                                        - (p7["avg_position_weighted"] or 0), 2),
            "note": "只用 API 已 finalize 的日期，同口径 7v7；周环比判读以本块为准。",
        }
    if comp:
        try:
            c_rows = gp.shape(gp.gsc(["page"], _iso(cs), _iso(ce), 1000, at), ["page"])
            p_rows = gp.shape(gp.gsc(["page"], _iso(ps), _iso(pe), 1000, at), ["page"])
            out["derived"]["position_quality"] = position_quality(c_rows, p_rows)
            out["derived"]["position_quality"]["windows"] = {
                "recent": {"start": _iso(cs), "end": _iso(ce)},
                "prior": {"start": _iso(ps), "end": _iso(pe)},
            }
        except Exception as e:  # noqa: BLE001
            out.setdefault("errors", []).append("position_quality 计算失败: %s" % str(e)[:160])

    out["derived"]["week_over_week"] = {
        "as_requested": wow,
        "comparable_finalized": comp,
        "note": ("as_requested 的窗口末端含 GSC 未 finalize 的日期，点击/展示会被系统性低估；"
                 "判读改用 comparable_finalized。"),
    }

    # --- 周序列（W19「周趋势」/ W1 消费）：周一~周日，最近 8 周（含本周未完整）---
    if effective_end:
        try:
            weeks = []
            cur_monday = monday_of(day)
            for i in range(8):
                ws = cur_monday - dt.timedelta(weeks=i)
                we = ws + dt.timedelta(days=6)
                # 还没到数据边界（GSC T+2 延迟）的「未来周」不写进序列：
                # 否则消费方（build_site_dashboard）会把 0 当成「本周归零」。
                if ws > effective_end:
                    continue
                # 2026-11-28：周窗口不能越过看板窗口末端（T+2）。否则 API 会把
                # 11-26/11-27 这类未定稿日也拉进来，最新一周被高估
                # （实测 11-23 周：截至 11-25 是 1,145 曝光，拉到 11-29 变 1,854）。
                wq_end = min(we, end)
                wsum = totals(gp.gsc([], _iso(ws), _iso(wq_end), 1000, at))
                weeks.append({
                    "week_start": _iso(ws), "week_end": _iso(we),
                    "complete": we <= effective_end,
                    **wsum,
                })
            out["weekly_series"] = list(reversed(weeks))
        except Exception as e:  # noqa: BLE001
            out.setdefault("errors", []).append("周序列拉取失败: %s" % str(e)[:160])

    # --- 收录覆盖（W19 指标卡「收录/URL」）；只信 scope=full 的全量审计 ---
    try:
        latest, d, rows = _pick_audit()
        if latest:
            insp = int(d.get("inspected") or len(rows) or 0)
            passed = int((d.get("verdict_dist") or {}).get("PASS") or
                         sum(1 for r in rows if r.get("verdict") == "PASS"))
            out["indexing"] = {
                "source": os.path.basename(latest),
                "audited_at": d.get("generated_at"),
                "inspected": insp,
                "indexed": passed,
                "indexed_pct": round(passed / insp * 100, 1) if insp else None,
                "sitemap_urls": d.get("sitemap_urls"),
                "coverage_dist": d.get("coverage_dist"),
                "note": "GSC URL Inspection 全量审计（scope=full），不是当日实时；"
                        "未收录页要么等 Google 抓取，要么靠外链/内链加速。",
            }
    except Exception as e:  # noqa: BLE001
        out.setdefault("errors", []).append("收录数据读取失败: %s" % str(e)[:160])

    # --- 询盘（口径铁律：只认 D1；失败降级但不冒充 0）---
    try:
        sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
        import d1_query as d1  # noqa: E402
        rows = d1.query("SELECT COUNT(*) AS n,"
                        " SUM(CASE WHEN consent=1 THEN 1 ELSE 0 END) AS c1,"
                        " SUM(CASE WHEN consent=0 THEN 1 ELSE 0 END) AS c0"
                        " FROM submissions")
        r = (rows or [{}])[0]
        out["inquiries_d1"] = {"available": True, "total": r.get("n") or 0,
                               "consent_1": r.get("c1") or 0,
                               "consent_0": r.get("c0") or 0}
    except (Exception, SystemExit) as e:  # noqa: BLE001
        # 2026-11-27：d1_query 在认证失效时抛 SystemExit（不是 Exception），
        # 不接住的话整个看板文件都写不出来 —— 一个次要指标拖垮主产出。
        out["inquiries_d1"] = {"available": False,
                               "error": "%s: %s" % (type(e).__name__, str(e)[:200]),
                               "retry_suggestion": ("wrangler OAuth 过期需人工 `npx wrangler login`；"
                                                    "或在 Cloudflare 建含 Account>D1>Read 的 token 存到 .secrets/cf_token"),
                               "note": "D1 不可读时询盘数未知，不能当 0 报。"}

    # 向后兼容总字段：W19/W1 的「询盘」一项（D1 / GA4 / Brevo 分列，不合并）
    d1_ok = bool((out.get("inquiries_d1") or {}).get("available"))
    out["inquiries"] = {
        "d1_total": (out["inquiries_d1"].get("total") if d1_ok else None),
        "ga4_form_submit": events.get("form_submit"),
        "ga4_generate_lead": events.get("generate_lead"),
        "brevo": {"available": False,
                  "reason": "BREVO_API_KEY 只存在于 Worker secret，本地不可读；"
                            "Brevo 数字需人工在后台核对，不并入本文件"},
        "note": "询盘唯一真实口径 = D1 submissions；GA4 事件含内部测试，仅链路观测；"
                "Brevo 与 D1 分列，不合并。",
    }

    # --- AI 可见度：GA4 引荐 / 外部 GEO 引用 / Google 原生 GSC GenAI 分层 ---
    try:
        import ai_visibility as aiv
        import hashlib as _hashlib

        # The standard raw snapshot is reusable only when its timestamp is fresh
        # and it already contains the native GenAI node. A date-window match
        # alone is not sufficient: the same file can otherwise be reused forever.
        ai_snapshot = dict(raw) if isinstance(raw, dict) else {}
        snapshot_clock = aiv.snapshot_freshness(ai_snapshot, max_age_hours=36)
        genai_node = ai_snapshot.get("generative_ai")
        snapshot_has_genai = isinstance(genai_node, dict)
        refresh_genai = (not snapshot_has_genai or snapshot_clock.get("status") != "fresh")
        ai_snapshot_path = raw_path if (snapshot_has_genai and not refresh_genai) else None

        if refresh_genai:
            method_meta = ai_snapshot.get("method")
            if not isinstance(method_meta, dict):
                method_meta = {}
            report_data_state = method_meta.get("data_state")
            if report_data_state not in ("all", "final"):
                report_data_state = "all"
            try:
                genai_node = gp.collect_generative_ai(
                    _iso(start), _iso(end), at,
                    data_state=report_data_state,
                    report_tz=gp.GSC_REPORT_TZ,
                )
            except Exception as exc:  # noqa: BLE001
                genai_node = {
                    "available": False, "status": "unavailable",
                    "scope": "generativeAi",
                    "property": "sc-domain:anaricharge.com",
                    "window": {"start": _iso(start), "end": _iso(end)},
                    "data_state": "all",
                    **gp.gsc_report_time_fields(),
                    "error": "%s: %s" % (type(exc).__name__, str(exc)[:240]),
                }

            ai_snapshot.update({
                "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "property": "sc-domain:anaricharge.com",
                "window": {"start": _iso(start), "end": _iso(end)},
                "method": {
                    **method_meta,
                    "data_state": genai_node.get("data_state", report_data_state),
                    "report_timezone": gp.GSC_REPORT_TZ,
                },
                "generative_ai": genai_node,
            })
            # Keep the original standard GSC file untouched. The AI-only
            # snapshot is a separate, hashable evidence artifact.
            ai_snapshot_path = os.path.join(
                DAILY, "gsc-generative-ai-%s.json" % day.strftime("%Y%m%d")
            )
            try:
                os.makedirs(DAILY, exist_ok=True)
                with open(ai_snapshot_path, "w", encoding="utf-8") as handle:
                    json.dump(ai_snapshot, handle, ensure_ascii=False, indent=2)
            except Exception as exc:  # noqa: BLE001
                out["ai_visibility_snapshot_storage"] = {
                    "status": "write_failed",
                    "error": "%s: %s" % (type(exc).__name__, str(exc)[:160]),
                }
                ai_snapshot_path = None

        av = aiv.collect(
            start, end,
            gsc_snapshot_path=ai_snapshot_path,
            gsc_snapshot_data=ai_snapshot,
        )
        out["ai_visibility"] = av

        if ai_snapshot_path and os.path.isfile(ai_snapshot_path):
            with open(ai_snapshot_path, "rb") as handle:
                snapshot_hash = _hashlib.sha256(handle.read()).hexdigest()
            out["ai_visibility_snapshot"] = {
                "path": os.path.relpath(ai_snapshot_path, WS),
                "sha256": snapshot_hash,
                "generated_at": ai_snapshot.get("generated_at"),
                "window": ai_snapshot.get("window"),
                "genai_status": genai_node.get("status") if isinstance(genai_node, dict) else None,
                "freshness": aiv.snapshot_freshness(ai_snapshot, max_age_hours=36),
            }

        try:
            os.makedirs(DAILY, exist_ok=True)
            json.dump(av, open(os.path.join(DAILY, "ai-visibility-%s.json" % day.strftime("%Y%m%d")),
                               "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        except Exception:  # noqa: BLE001
            pass
    except Exception as e:  # noqa: BLE001
        out.setdefault("errors", []).append("AI 可见度统计失败: %s" % str(e)[:160])

    out["notes"] = [
        "本文件由 scripts/metrics/daily_dashboard.py 生成，可重复执行（幂等）。",
        "KPI 口径：GSC 页面维度 / 无维度总量；查询词维度仅作选题参考（AGENTS.md §3）。",
        "GSC 未 finalize 的日期不返回数据，不视为 0 流量。",
    ]
    if raw_note:
        out["notes"].append("原始数据来源：" + raw_note)
    return strip_none(out)


def main():
    ap = argparse.ArgumentParser()
    from zoneinfo import ZoneInfo
    pt_today = dt.datetime.now(ZoneInfo("America/Los_Angeles")).date()
    ap.add_argument("--day", default=pt_today.isoformat(),
                    help="运行日（GSC 属性时区 America/Los_Angeles）")
    ap.add_argument("--days", type=int, default=28)
    ap.add_argument("--lag-days", type=int, default=2,
                    help="窗口末端相对运行日后退天数（默认 2 = T+2 定稿）")
    ap.add_argument("--end", default=None,
                    help="显式指定窗口末端（YYYY-MM-DD，属性时区口径）；给了就不再用 day-lag")
    a = ap.parse_args()

    day = dt.date.fromisoformat(a.day)
    raw_path = os.path.join(DAILY, "gsc-%s.json" % day.strftime("%Y%m%d"))
    os.makedirs(DAILY, exist_ok=True)

    dash = build(day, a.days, raw_path, a.lag_days, a.end)
    out_path = os.path.join(DAILY, "dashboard-%s.json" % _iso(day))
    json.dump(dash, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("WROTE", out_path)

    if not dash.get("numbers_produced", True):
        print("AUTH FAILED:", dash.get("error"))
        print("retry:", "; ".join(dash.get("retry_suggestion") or []))
        return 1

    print("window: %s..%s (effective data end: %s)"
          % (dash["window"]["start"], dash["window"]["end"],
             dash.get("effective_data_end")))
    print("clicks=%s impressions=%s ctr=%s%% pos=%s pages=%s"
          % (dash["clicks"], dash["impressions"], dash["ctr"],
             dash["avg_position_weighted"], dash["pages_with_impressions"]))
    print("compare(prev 28d):", json.dumps(dash["compare"]["change_pct"], ensure_ascii=False))
    d = dash["derived"]
    print("zero_click_pages_ge40:", d["zero_click_pages_ge40"]["count"])
    co = d.get("cohort")
    if co:
        m = co.get("mature_ge14d") or {}; nw = co.get("new_lt14d") or {}
        print("cohort: 成熟页(>=14d) %s 页 / 页均 %s 次每月 | 新页(<14d) %s 页 / 页均 %s | 新页占比 %s%%"
              % (m.get("pages"), m.get("impr_per_page_month"), nw.get("pages"),
                 nw.get("impr_per_page_month"), co.get("share_new_pages_pct")))
        bi = co.get("by_index_status") or {}
        if bi:
            print("cohort(按收录): 已收录 %s 页 / 页均 %s | 未收录 %s 页 / 页均 %s"
                  % (bi["indexed"]["pages"], bi["indexed"].get("impr_per_page_month"),
                     bi["not_indexed"]["pages"], bi["not_indexed"].get("impr_per_page_month")))
    wow = d["week_over_week"]
    print("WoW(as requested):", json.dumps(wow["as_requested"]["change_pct"], ensure_ascii=False))
    if wow.get("comparable_finalized"):
        print("WoW(finalized):", json.dumps(
            wow["comparable_finalized"]["change_pct"], ensure_ascii=False))
    ws = dash.get("weekly_series") or []
    pq = (dash.get("derived") or {}).get("position_quality") or {}
    if pq.get("cohorts"):
        c = pq["cohorts"]; b = (c.get("both") or {})
        dec = pq.get("decomposition_both") or {}
        blog = (pq.get("prefixes") or {}).get("/blog/") or {}
        print("position_quality: both %s 页 / 中位 %s / 加权 %s | 分解 Δ%s = 自身 %s + mix %s | /blog/ Δ%s（中位 %s→%s）"
              % (b.get("pages"), b.get("median_position"), b.get("weighted_position"),
                 dec.get("delta"), dec.get("own_position_change"), dec.get("impression_mix_effect"),
                 blog.get("delta"), blog.get("median_position_prior"), blog.get("median_position_recent")))
    print("weekly_series:", "%d weeks（%s..%s）" % (
        len(ws), ws[0]["week_start"] if ws else "-", ws[-1]["week_end"] if ws else "-"))
    print("inquiries_d1:", json.dumps(dash.get("inquiries_d1"), ensure_ascii=False))
    av = dash.get("ai_visibility") or {}
    if av:
        h = av.get("headline") or {}
        print("AI 可见度: GA4 AI 引荐 %s sessions | GEO 引用率 %s%% | GSC 生成式 AI %s"
              % (h.get("ai_referral_sessions"), h.get("geo_citation_rate_pct"),
                 h.get("gsc_generative_ai")))

    print("inquiries:", json.dumps(dash.get("inquiries"), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
