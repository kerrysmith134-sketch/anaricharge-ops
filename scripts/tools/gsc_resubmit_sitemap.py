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
  python3 scripts/tools/gsc_resubmit_sitemap.py                # 提交 https://www.anaricharge.com/sitemap.xml
  python3 scripts/tools/gsc_resubmit_sitemap.py --wait 120     # 最多等 120 秒看 Last read 是否更新
退出码：0 提交成功且（若等到）Last read 更新 / 1 失败
"""
import argparse
import datetime
import os
import sys
import time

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
    a = ap.parse_args()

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
    if a.verify_only:
        print("（--verify-only：不提交）")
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
    today = datetime.date.today()
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    today_str = "%s %d, %d" % (months[today.month - 1], today.day, today.year)
    status, waited = "unknown", 0
    end = time.time() + a.wait
    while time.time() < end:
        time.sleep(6)
        waited += 6
        txt = g.js("""({txt:(document.body.innerText||'').slice(0,1500)})""") or {}
        body = txt.get("txt") or ""
        if "/sitemap already submitted/i.test(body)" or "already submitted" in body.lower():
            cur = rows_text()
            print("Google 提示 sitemap 已存在（会重新抓取）。等待 Last read…")
        cur = rows_text()
        if today_str in cur:
            status = "last_read_updated"
            break
        if "success" in body.lower() and waited >= 12:
            status = "submitted_success_text"
    cur = rows_text()
    print("提交后：", cur[:400])
    if today_str in cur:
        status = "last_read_updated"

    shot = os.path.join(OUT, "sitemap-resubmit-%s.jpg" % today.isoformat())
    try:
        g.call("screenshot", {"format": "jpeg", "quality": 70, "path": shot})
    except Exception as e:  # noqa: BLE001
        print("截图失败（不影响结论）：", e)
        shot = ""

    os.makedirs(OUT, exist_ok=True)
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
    return 0 if status != "unknown" else 1


if __name__ == "__main__":
    sys.exit(main())
