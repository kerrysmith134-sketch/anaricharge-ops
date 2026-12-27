#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gsc_resubmit_sitemap.py — 在 GSC 里「重新提交 sitemap」（浏览器自动化，已登录态）

为什么需要：新语言/批量页上线后，Google 靠 sitemap 被动发现太慢（53 个 pt 页按 5 条/日的
requestIndexing 要 11 天）。W13 已证实：GSC 重提 sitemap 后 Google 几秒~几小时就重读
（2026-11-09 实测 30 秒 lastDownloaded 更新；11-13 实测 1.4 秒）。
本脚本把那次人工点击固化下来。

做法：把站点 sitemap 重新填进 GSC「Sitemaps」页的输入框并点 SUBMIT，然后轮询列表里的
`Last read` 是否变成今天（Google 抓到后会更新）。

用法：
  python3 scripts/tools/gsc_resubmit_sitemap.py                # 只读检查，不提交
  python3 scripts/tools/gsc_resubmit_sitemap.py --wait 120     # 只读检查（等待参数仅用于提交后的验证）
  python3 scripts/tools/gsc_resubmit_sitemap.py --submit --wait 120  # 明确提交并最多等待 120 秒验证
默认只读。只有显式传入 --submit 才会提交；退出码 0 仅表示目标 sitemap 的 Last read 日期确实发生变化，2 表示已提交但未能核实，1 表示失败。
"""
import argparse
import datetime
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

PROPERTY_TZ = ZoneInfo("America/Los_Angeles")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsc_request_indexing as g  # 复用 call / ev / js / activate_chrome

HOME = ("https://search.google.com/search-console/sitemaps"
        "?resource_id=sc-domain%3Aanaricharge.com&hl=en")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                   "08-execution", "index")


def rows_text():
    t = g.js("""(() => {
      const rows=[...document.querySelectorAll('tr,[role=row]')]
        .map(r=>(r.innerText||'').replace(/\\s+/g,' ').trim())
        .filter(s=>/sitemap/i.test(s));
      return JSON.stringify(rows);
    })()""")
    return t or "[]"


def property_today(now=None):
    """Use the Search Console property's timezone, not the operator host timezone."""
    now = now or datetime.datetime.now(PROPERTY_TZ)
    return now.astimezone(PROPERTY_TZ).date()


def row_for_sitemap(rows_json, sitemap):
    """Return the exact sitemap row from the UI's JSON-encoded row list."""
    try:
        rows = json.loads(rows_json or "[]")
    except (TypeError, ValueError):
        return ""
    if not isinstance(rows, list):
        return ""
    target = (sitemap or "").strip().rstrip("/")
    for row in rows:
        value = str(row)
        # GSC renders the sitemap URL as a distinct text token in the row.
        # Substring matching would let sitemap.xml match sitemap.xml.gz.
        if target and target in value.split():
            return value
    return ""


def classify_submission(before, after, body, sitemap, today_str):
    """Only a changed Last read value on the requested sitemap proves re-fetch."""
    before_row = row_for_sitemap(before, sitemap)
    after_row = row_for_sitemap(after, sitemap)
    if today_str in after_row and today_str not in before_row:
        return "last_read_updated"
    if today_str in before_row and today_str in after_row:
        return "last_read_already_today"
    if "already submitted" in (body or "").lower():
        return "submission_accepted_unverified"
    return "unknown"


def wait_input(timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        ok = g.js("""(() => {
          const i=document.querySelector('input[aria-label="Enter sitemap URL"]');
          if(!i) return false; i.setAttribute('data-sm','1'); return true;
        })()""")
        if ok:
            return True
        time.sleep(3)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sitemap", default="https://www.anaricharge.com/sitemap.xml")
    ap.add_argument("--wait", type=int, default=90, help="等 Last read 更新的最长秒数")
    ap.add_argument("--verify-only", action="store_true", help="只读：打印 sitemap 行（Last read / Status / Discovered），不提交")
    ap.add_argument("--submit", action="store_true", help="明确授权：向 Google Search Console 提交 sitemap")
    a = ap.parse_args()
    if a.wait < 0:
        ap.error("--wait must be zero or greater")
    if a.verify_only and a.submit:
        ap.error("--verify-only and --submit cannot be used together")

    g.activate_chrome()
    try:
        g.call("navigate", {"url": HOME, "newTab": True}, timeout=60)
    except Exception:  # noqa: BLE001
        pass
    if not wait_input(45):
        print("❌ 没等到 sitemap 输入框（页面未加载或登录态失效）")
        return 1

    before = rows_text()
    print("提交前：", before[:300])
    if not a.submit:
        print("（只读模式：未提交。需要明确操作时才传入 --submit。）")
        return 0

    # 填 URL（GSC 接受相对路径或完整 URL；用完整 URL 与已有行一致）
    g.call("fill", {"selector": 'input[aria-label="Enter sitemap URL"]', "value": a.sitemap})
    time.sleep(0.8)
    clicked = g.ev("""const btns=[...document.querySelectorAll('[role=button],button')]
      .filter(b=>b.offsetParent!==null && /^\\s*SUBMIT\\s*$/i.test((b.innerText||'').trim()));
      if(!btns.length) return 'nf'; const b=btns[btns.length-1]; b.click(); return 'clicked';""")
    print("点击 SUBMIT：", clicked)
    if clicked != "clicked":
        print("❌ 找不到 SUBMIT 按钮")
        return 1

    # 等 Google 接收：先看是否出现成功提示/列表变化，再看 Last read 是否变成今天
    today = property_today()
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    today_str = "%s %d, %d" % (months[today.month - 1], today.day, today.year)
    status, waited = "unknown", 0
    body = ""
    end = time.time() + a.wait
    while time.time() < end:
        time.sleep(6)
        waited += 6
        txt = g.js("""({txt:(document.body.innerText||'').slice(0,1500)})""") or {}
        body = txt.get("txt") or ""
        if "already submitted" in body.lower():
            print("Google 提示 sitemap 已存在；继续等待目标 sitemap 的 Last read 变化。")
        cur = rows_text()
        status = classify_submission(before, cur, body, a.sitemap, today_str)
        if status == "last_read_updated":
            break
    cur = rows_text()
    print("提交后：", cur[:400])
    status = classify_submission(before, cur, body, a.sitemap, today_str)

    os.makedirs(OUT, exist_ok=True)
    shot = os.path.join(OUT, "sitemap-resubmit-%s.jpg" % today.isoformat())
    try:
        g.call("screenshot", {"format": "jpeg", "quality": 70, "path": shot})
    except Exception as e:  # noqa: BLE001
        print("截图失败（不影响结论）：", e)
        shot = ""

    log = os.path.join(OUT, "sitemap-resubmits.log")
    with open(log, "a", encoding="utf-8") as f:
        f.write("%s\tsubmit=%s\tstatus=%s\twaited=%ss\ttoday=%s\tbefore=%s\tafter=%s\n" % (
            datetime.datetime.now().isoformat(timespec="seconds"), clicked, status, waited,
            today_str, before[:200], cur[:200]))
    print("状态：%s（等了 %ss）· 日志 %s" % (status, waited, log))
    try:
        g.call("close_tab", {}, timeout=20)
    except Exception:  # noqa: BLE001
        pass
    if status == "last_read_updated":
        return 0
    if status in ("last_read_already_today", "submission_accepted_unverified"):
        print("⚠️ 提交可能已被接受，但目标 sitemap 的 Last read 未证明发生变化；需人工复核。")
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
