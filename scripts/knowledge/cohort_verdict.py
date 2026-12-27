#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_verdict.py — 按既定规则出队列判定（PASS / FAIL / INSUFFICIENT）

## 为什么要单独一个脚本
12-28 判定时最怕「临场改口径」。所以把 `knowledge/cohorts/2026-12.json` 里
已经写死的规则（primary 组、阈值、分段、分组）实现成机械判定：输入数据，输出结论，不改规则。

## 规则（全部从 cohort JSON 读，不在这里硬编码）
- success_criteria.cohort_clicks_min：主判点击阈值（从 cohort JSON 读取；当前 ≥6）
- brand_query_group：单独报告，不参与 PASS/FAIL
- question_evidence：known / impressions_only 分组诊断
- 位置分段：4–7 / 8–15 / 其他

## 判定含义
| 结论 | 含义 |
|---|---|
| PASS | primary 组点击 ≥ 阈值 且 位次未恶化超限 |
| FAIL | 有执行证据但未达标（可回滚） |
| INSUFFICIENT | 观察期不满 / 无数据 / 无执行证据（不能怪技能） |

用法：
  python3 scripts/knowledge/cohort_verdict.py --gsc <gsc.json>        # 用指定数据判定
  python3 scripts/knowledge/cohort_verdict.py --dry                    # 只看规则与当前状态
"""
import argparse, datetime as dt, json, os, sys

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from workspace_config import resolve_workspace  # noqa: E402

WS = str(resolve_workspace())
COHORT = os.path.join(WS, "knowledge/cohorts/2026-12.json")


def test_bypasses_enabled(environ=None):
    """Unsafe verdict bypasses are disabled unless an explicit test-only opt-in is set."""
    import os as _os
    env = _os.environ if environ is None else environ
    return env.get("ANARI_ENABLE_TEST_VERDICT_BYPASSES") == "1"


def validate_test_bypass_flags(ignore_contamination, ignore_execution, environ=None):
    """Return a CLI error when synthetic-data bypasses are requested without opt-in."""
    if (ignore_contamination or ignore_execution) and not test_bypasses_enabled(environ):
        return (
            "--ignore-contamination/--ignore-execution are test-only; "
            "set ANARI_ENABLE_TEST_VERDICT_BYPASSES=1 only for synthetic test data"
        )
    return None


def ctr(clicks, imp):
    return (clicks / imp) if imp else 0.0


def summarize(pages, cur):
    imp = clicks = 0
    for p in pages:
        c = cur.get(p["url"]) or {}
        imp += c.get("impressions", 0)
        clicks += c.get("clicks", 0)
    return {"pages": len(pages), "impressions": imp, "clicks": clicks, "ctr": ctr(clicks, imp)}


def validate_gsc_evidence(data, expected_start, expected_end, directional=False):
    """Return a blocking reason unless the GSC file matches the preregistered evidence contract."""
    if data.get("auth") != "ok":
        return "GSC authentication is not verified"
    if data.get("gsc_error"):
        return "GSC pull contains an API error: " + str(data["gsc_error"])[:180]
    if data.get("property") != "sc-domain:anaricharge.com":
        return "GSC property does not match sc-domain:anaricharge.com"
    method = data.get("method") or {}
    if method.get("property_tz") != "America/Los_Angeles":
        return "GSC property timezone must be America/Los_Angeles"
    if method.get("data_state") != "all":
        return "GSC dataState must be all for the preregistered experiment"
    scope = method.get("scope", data.get("scope"))
    if scope not in (None, "overall"):
        return "GSC scope must be overall, not a generative-AI subset"
    search_type = method.get("search_type", data.get("search_type"))
    if search_type not in (None, "web"):
        return "GSC search type must be web"
    window = data.get("window") or {}
    start, end = window.get("start"), window.get("end")
    if not start or not end:
        return "GSC window metadata is missing"
    try:
        requested_end_date = dt.date.fromisoformat(end)
    except ValueError:
        return "GSC window end date is invalid"
    if directional:
        try:
            days = (requested_end_date - dt.date.fromisoformat(start)).days + 1
        except ValueError:
            return "GSC window dates are invalid"
        if start != expected_start or end > expected_end or days < 5:
            return "directional GSC window must start at the preregistered start and end within the 14-day window"
    elif start != expected_start or end != expected_end:
        return (
            f"GSC window must exactly match {expected_start}~{expected_end}; "
            f"received {start}~{end}"
        )
    pulled_at = method.get("pulled_at_property_tz")
    if not pulled_at:
        return "GSC pull timestamp in property timezone is missing"
    try:
        pulled_at_dt = dt.datetime.fromisoformat(pulled_at)
    except (TypeError, ValueError):
        return "GSC pull timestamp is invalid"
    if pulled_at_dt.tzinfo is None or pulled_at_dt.utcoffset() is None:
        return "GSC pull timestamp must be timezone-aware"
    if pulled_at_dt.date() < requested_end_date + dt.timedelta(days=2):
        return "GSC pull must occur at least T+2 after the requested end date"
    first_incomplete = method.get("first_incomplete_date")
    if first_incomplete:
        try:
            first_incomplete_date = dt.date.fromisoformat(first_incomplete)
        except (TypeError, ValueError):
            return "GSC first_incomplete_date is not a valid ISO date"
        if first_incomplete_date <= requested_end_date:
            return (
                f"GSC contains incomplete data from {first_incomplete}, "
                f"which overlaps the requested end date {end}"
            )
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsc", default="")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--exclude", action="append", default=[],
                    help="判定时排除的页面（如 product-spec 不可判页）；仍会打印含它的总数")
    ap.add_argument("--directional", action="store_true", help="未到判定日时只看方向（不带 PASS/FAIL）")
    ap.add_argument("--force", action="store_true", help="未到判定日强行出结论（会在输出标注预览）")
    ap.add_argument("--ignore-contamination", action="store_true",
                    help="测试用：仅跳过主判页数不足检查；不会跳过窗口污染检查")
    ap.add_argument("--ignore-execution", action="store_true",
                    help="测试用：跳过执行证据检查（仅合成数据演练）")
    ap.add_argument("--acknowledge-contamination", action="store_true",
                    help="人工确认并在报告披露窗口内的 title/meta/og/h1 污染")
    a = ap.parse_args()

    bypass_error = validate_test_bypass_flags(
        a.ignore_contamination, a.ignore_execution
    )
    if bypass_error:
        ap.error(bypass_error)

    if not os.path.isfile(COHORT):
        print(f"  ⛔ 队列文件不存在：{COHORT}；不能判定")
        return 2
    if a.gsc and not os.path.isabs(a.gsc):
        a.gsc = os.path.join(WS, a.gsc)
    if a.gsc and not os.path.isfile(a.gsc):
        print(f"  ⛔ GSC 数据文件不存在：{a.gsc}；不能判定")
        return 2

    c = json.load(open(COHORT, encoding="utf-8"))
    # 2026-12-02 加：判定窗口守卫（预注册要求「窗口不缩」）。
    # 之前只有 cohort_verify 有守卫，cohort_verdict 会在第 2 天就出 PASS/FAIL。
    sched = c.get("verdict_schedule") or {}
    verdict_day = sched.get("verdict_14d")
    if verdict_day and a.gsc and not (getattr(a, "force", False) or getattr(a, "directional", False)):
        from zoneinfo import ZoneInfo
        today = dt.datetime.now(ZoneInfo("America/Los_Angeles")).date()
        if today < dt.date.fromisoformat(verdict_day):
            print(f"  ⛔ 未到判定日：{verdict_day}（今天 {today}，还差 {(dt.date.fromisoformat(verdict_day)-today).days} 天）")
            print("     预注册规定「窗口不缩」——提前判定会让结论无效。")
            print("     只看方向请用 --directional；确需预览请加 --force（不会改口径但会标注）。")
            return 0
    pg = c["primary_group"]
    # 2026-12-04：阈值单一真源 = success_criteria.cohort_clicks_min（primary_group.criteria 同步写）
    thr = c.get("success_criteria", {}).get("cohort_clicks_min") or pg["criteria"]["clicks_min_14d"]
    if a.dry or not a.gsc:
        print("  规则（读自 cohort JSON）：")
        print(f"   primary: {pg['count']} 页 · 阈值 ≥{thr} 点击（14 天）")
        print(f"   brand 组 {c['brand_query_group']['count']} 页 · 不参与判定")
        print(f"   分段：4–7 / 8–15 / 其他 · 分组诊断：known / impressions_only")
        print(f"\n  待判定页：{pg['pages']}")
        return 0

    d = json.load(open(a.gsc, encoding="utf-8"))
    _wen = (c.get("window") or {}).get("window_end")
    _wst = (c.get("window") or {}).get("starts_at")
    if not _wen or not _wst:
        print("  ⛔ cohort preregistration is missing its exact observation window")
        return 2
    reason = validate_gsc_evidence(
        d, _wst, _wen, directional=getattr(a, "directional", False)
    )
    if reason:
        print(f"  ⛔ GSC evidence rejected: {reason}")
        return 2
    if getattr(a, "directional", False):
        actual_end = (d.get("window") or {}).get("end")
        print(f"  📐 方向读数：{_wst}~{actual_end}（非完整 14 天窗口）——**不是判定**，只作趋势参考")
    cur = {r["page"].replace("https://www.anaricharge.com", ""): r
           for r in d.get("pages", []) if r.get("page")}
    # 兼容带 / 前缀的键
    cur = {k if k.startswith("/") else "/" + k: v for k, v in cur.items()}

    primary = [p for p in c["pages"] if p["url"] in pg["pages"]]
    # 2026-12-05：支持排除「不可判页」（如 /products/fora 的 top 查询是我们自己功率区间串、
    # 无购买意图）。排除后仍在下面打印「含不可判页」的总数，避免分母悄悄变化。
    _all_primary = list(primary)
    if getattr(a, "exclude", None):
        primary = [p for p in primary if p["url"] not in set(a.exclude)]
    brand = [p for p in c["pages"] if p["url"] in c["brand_query_group"]["pages"]]
    s_pri, s_brd = summarize(primary, cur), summarize(brand, cur)

    print("  == primary（主判）==")
    print(f"   页 {s_pri['pages']} · 展示 {s_pri['impressions']} · 点击 {s_pri['clicks']} · CTR {s_pri['ctr']*100:.2f}%")
    print(f"   阈值 ≥{thr} 点击 → {'达标' if s_pri['clicks'] >= thr else '未达标'}")
    if getattr(a, "exclude", None):
        _all = summarize(_all_primary, cur)
        print(f"   （含不可判页的原始口径：页 {_all['pages']} · 展示 {_all['impressions']} · 点击 {_all['clicks']}）"
              f" → 报数写「{_all['pages']} 页队列 / {s_pri['pages']} 页可判」")
    print("\n  == brand（单独报告，不判定）==")
    print(f"   页 {s_brd['pages']} · 展示 {s_brd['impressions']} · 点击 {s_brd['clicks']} · CTR {s_brd['ctr']*100:.2f}%")

    print("\n  == 分段（4–7 / 8–15）==")
    for label, lo, hi in (("4–7", 4, 7), ("8–15", 8, 15)):
        grp = [p for p in primary if lo <= (p.get("position") or 99) <= hi]
        s = summarize(grp, cur)
        print(f"   {label}: 页 {s['pages']} · 展示 {s['impressions']} · 点击 {s['clicks']} · CTR {s['ctr']*100:.2f}%")

    # 2026-12-04（第 263 轮）：预注册五之三写明「剔除后主判 <5 页 → 只能写数据不足」。
    # 规则进代码：主判页不足 5 时不出 PASS/FAIL。
    # 2026-12-05（第 307 轮）：上面的 len(primary) 是**队列定义**的页数（7），
    # 数据文件里缺页时它不会变，闸形同虚设（实测 2/7 有数据仍判 FAIL）。
    # 真正的判据应是「数据文件里覆盖到的主判页数」。
    _with_data = [p for p in primary if p["url"] in cur]
    if len(_with_data) < 5:
        print(f"\n  ⛔ 主判页在数据文件里只有 {len(_with_data)} 页（<5）→ 只能写「数据不足」，不出 PASS/FAIL。")
        print("     常见原因：gsc_pull 窗口不足 / 页面被 GSC 归到其它 URL（尾斜杠、语言前缀）/ 文件残缺。")
        print("     先核对数据文件覆盖，再重跑；--ignore-contamination 不能跳过本闸。")
        return 0

    # 2026-12-05（第 308 轮）：预注册写「位次恶化 >3 位即使点击达标也要警觉 / 暂停第二批」，
    # 但代码从未实现（只在 docstring 与 doc 里）。cohort JSON 里存着每页 baseline position。
    _degrade_max = float(c["success_criteria"].get("position_degrade_max", 3.0))
    _deg = []
    for _p in primary:
        _base = _p.get("position")
        _now = (cur.get(_p["url"]) or {}).get("position")
        if _base and _now:
            _deg.append((_p["url"], round(_now - _base, 2)))
    if _deg:
        _worst = max(_deg, key=lambda x: x[1])
        _bad = [x for x in _deg if x[1] > _degrade_max]
        print(f"\n  == 位次恶化检查（阈值 {_degrade_max} 位）==")
        print(f"   最差：{_worst[0]} {_worst[1]:+.2f} 位 · 超阈 {len(_bad)}/{len(_deg)} 页")
        if _bad:
            for _u, _d in _bad[:5]:
                print(f"     · {_u} {_d:+.2f}")
            print("   ⚠️ 有页位次恶化超阈 → 即使点击达标也不判 PASS，改判「短期波动/需延长观察」。")
            print("   （预注册五之三 + 回滚计划：恶化 >3 位要警觉）")
            return 0


    if len(primary) < 5:
        print(f"\n  ⛔ 主判只剩 {len(primary)} 页（<5）→ 按预注册**只能写「数据不足」**，不出 PASS/FAIL。")
        print("     先看 cohort JSON 的 excluded_pages 与窗口内变更登记，确认剔除是否合理。")
        if not getattr(a, "ignore_contamination", False):
            return 0

    print("\n  == 分组诊断（已知问题 vs 仅展示证据）==")
    for t in ("known", "impressions_only"):
        grp = [p for p in primary if p["question_evidence"]["type"] == t]
        s = summarize(grp, cur)
        print(f"   {t}: 页 {s['pages']} · 展示 {s['impressions']} · 点击 {s['clicks']} · CTR {s['ctr']*100:.2f}%")

    # 2026-12-04（第 262 轮）：先查窗口内污染。预注册写明「窗口内被第三方改过 title/meta
    # 的页 → 从主判剔除」，但脚本原来完全不知道有没有污染。
    try:
        import subprocess as _sp2
        _wst = (c.get("window") or {}).get("starts_at")
        _wen = (c.get("window") or {}).get("window_end")
        if _wst and _wen:
            _cc_result = _sp2.run(
                ["python3", os.path.join(SCRIPT_DIR, "knowledge/cohort_contamination_check.py"),
                 "--since", _wst, "--until", _wen],
                cwd=WS, capture_output=True, text=True, timeout=180,
            )
            _cc = (_cc_result.stdout or "") + (_cc_result.stderr or "")
            if _cc_result.returncode not in (0, 1):
                print("  ⛔ 污染检查不可验证；本次不出 PASS/FAIL。")
                print(_cc[-1000:])
                return 2
            _dirty_lines = [
                line for line in _cc.splitlines()
                if line.strip().startswith("⛔ 改了 title/meta/og/h1")
            ]
            _dirty = len(_dirty_lines)
            if (_cc_result.returncode == 1 and _dirty == 0) or (_cc_result.returncode == 0 and _dirty > 0):
                print("  ⛔ 污染检查退出码与结果内容不一致；污染状态 UNKNOWN")
                print(_cc[-1000:])
                return 2
            print("\n  == 窗口内变更登记 ==")
            if _dirty:
                print(f"   ⛔ 有 {_dirty} 个提交改过 title/meta/og/h1 —— 按预注册需**先评估污染**")
                for _l in _dirty_lines:
                    print("     " + _l.strip()[:110])
                if not getattr(a, "acknowledge_contamination", False):
                    print("     未提供 --acknowledge-contamination；本次不出 PASS/FAIL")
                    return 0
                print("     （已人工确认污染；报告必须披露具体页面与提交）")
            else:
                print("   ✅ 窗口内无 title/meta/og/h1 改动（其它改动需在报告里说明）")
    except Exception as _e2:
        print(f"  ⛔ 污染检查运行失败（{str(_e2)[:120]}）——本次不出 PASS/FAIL")
        return 2

    # 2026-12-04（第 261 轮）：先验执行证据。预注册写明「没执行就不能判失败」，
    # 但脚本原来直接出 PASS/FAIL —— 规则只在文档里。
    try:
        import subprocess as _sp
        _ea_result = _sp.run(
            ["python3", os.path.join(SCRIPT_DIR, "knowledge/execution_audit.py")],
            cwd=WS, capture_output=True, text=True, timeout=180,
        )
        _ea = (_ea_result.stdout or "") + (_ea_result.stderr or "")
        if _ea_result.returncode != 0:
            print("  ⛔ 执行证据审计运行失败；本次不出 PASS/FAIL。")
            print(_ea[-1000:])
            return 2
        import re as _re
        _m = _re.search(r"队列补丁已落地：([0-9]+)/([0-9]+) 页", _ea)
        if not _m:
            print("  ⛔ 执行证据输出无法解析；本次不出 PASS/FAIL。")
            print(_ea[-1000:])
            return 2
        _executed, _expected = int(_m.group(1)), int(_m.group(2))
        print("\n  == 执行证据 ==")
        print(f"   队列补丁落地 {_executed}/{_expected} 页")
        if _expected <= 0:
            print("  ⛔ 执行证据分母为 0；本次不出 PASS/FAIL。")
            return 2
        if _executed != _expected:
            if getattr(a, "ignore_execution", False):
                print(f"  （测试模式：忽略执行证据 {_executed}/{_expected}，仅演练判定逻辑）")
            else:
                print(f"  ⛔ 执行证据不完整（{_executed}/{_expected}）：**本次不出 PASS/FAIL**。")
                return 0
    except Exception as _e:
        print(f"  ⛔ 执行证据审计失败（{str(_e)[:120]}）——本次不出 PASS/FAIL")
        return 2

    # 2026-12-04：若判定落在「阈值下一档」且统计力不足（7 页/396 曝光，假阴 45%），
    # 按预注册五之三判「数据不足」，不判 PASS。
    underpowered_band = thr - 1
    if s_pri["clicks"] >= thr:
        verdict = "PASS"
    elif s_pri["clicks"] == underpowered_band:
        verdict = "INSUFFICIENT"
    else:
        verdict = "FAIL"
    if getattr(a, "directional", False):
        print(f"\n  📐 方向读数（非判定；正式判定日 {verdict_day}）：primary 点击 {s_pri['clicks']} / 阈值 {thr}")
        return 0
    from zoneinfo import ZoneInfo
    property_today = dt.datetime.now(ZoneInfo("America/Los_Angeles")).date()
    if verdict_day and property_today < dt.date.fromisoformat(verdict_day):
        print(f"\n  ⚠️ 预览模式（未到 {verdict_day}，属性日期 {property_today}）：下面结论**不可作为判定**")
    print(f"\n  判定：**{verdict}**（primary 点击 {s_pri['clicks']} / 阈值 {thr}）")
    if verdict == "INSUFFICIENT":
        print("   → **数据不足**：点击落在阈值下一档；7 页/396 曝光下假阴 45%，"
              "不能判「公式无效」。若要结论，延长窗口到 21 天（见预注册五之三）")
    if verdict == "FAIL":
        print("   → 先看分组诊断：known 组动、impressions_only 组不动 ⇒ 措辞问题；两组都不动 ⇒ 本次未测出效果")
        print("   → 统计力仅约 55%；FAIL 不等于「公式无效」，不得据此宣称因果无效")
        print("   → 回滚前先跑 execution_audit.py 确认「确实执行过」")
    return 0


if __name__ == "__main__":
    sys.exit(main())
