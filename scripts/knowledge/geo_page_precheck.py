#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_page_precheck.py — 给某个页面做 GEO 前置检查（先看需求，再谈优化）

## 为什么（2026-12-06 教训）
花了几小时在「为什么 /cost/30-kw 不被 AI 引用」：试过内链、档位常见度、页面结构，全错。
最后在 GSC 里发现：**该页 11 个周窗口累计展示 = 0**（40/60 kW 有 3–4）。
→ 没有搜索需求时，AI 检索阶段就进不了候选池，改页面/加内链都是白费。

## 检查项
1. **GSC 展示**（28 天 + 所有周窗口累计）→ 需求是否成立
2. **GSC 点击 / 平均位次**
3. sitemap 是否收录（本地文件）
4. 线上 HTTP 状态
5. 页内自检：canonical 自指 / robots index / 字数 / h2 / 表 / FAQ
6. 已有被引采样（读 geo-repeat-samples.jsonl）：k/n

## 用法
  python3 scripts/knowledge/geo_page_precheck.py --page /cost/30-kw-dc-fast-charging-station
退出码：0（信息性；需求为 0 时给醒目提示）
"""
import argparse, glob, io, json, os, re, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site/site")
DOMAIN = "https://www.anaricharge.com"


def gsc_stats(page):
    url = DOMAIN + page
    imp28 = clk28 = None
    pos28 = None
    daily = sorted(glob.glob(os.path.join(WS, "08-execution/daily/gsc-2*.json")), key=os.path.getmtime)
    if daily:
        d = json.load(open(daily[-1], encoding="utf-8"))
        for r in (d.get("pages") or []):
            if r["page"].rstrip("/") == url.rstrip("/"):
                imp28, clk28, pos28 = r["impressions"], r["clicks"], r["position"]
    impw = 0
    wk = glob.glob(os.path.join(WS, "08-execution/daily/gsc-wk-*.json"))
    for f in wk:
        d = json.load(open(f, encoding="utf-8"))
        for r in (d.get("pages") or []):
            if r["page"].rstrip("/") == url.rstrip("/"):
                impw += r["impressions"]
    return imp28, clk28, pos28, impw, len(wk)


def local_page(page):
    p = os.path.join(SITE, page.strip("/"))
    for cand in (p + ".html", os.path.join(p, "index.html")):
        if os.path.exists(cand):
            return cand
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", required=True, help="例如 /cost/30-kw-dc-fast-charging-station")
    a = ap.parse_args()
    page = a.page if a.page.startswith("/") else "/" + a.page

    print(f"  GEO 前置检查 · {page}\n")
    imp28, clk28, pos28, impw, nwk = gsc_stats(page)
    if imp28 is None:
        print(f"  ⚠️ 需求（GSC 28 天）：**该页未出现在最新 28 天数据里**")
    else:
        print(f"  需求（GSC 28 天）：展示 {imp28} · 点击 {clk28} · 均位 {pos28:.1f}")
    print(f"  需求（{nwk} 个周窗口累计展示）：**{impw}**")
    if impw == 0:
        print("  ⛔ **零展示 → 先解决「有没有需求」，不要改页面/加内链**：")
        print("     - 换更主流的功率段/查询（如 60/120/240 kW）")
        print("     - 或先做能带来排名的基础 SEO，再谈 GEO")

    f = local_page(page)
    if f:
        t = io.open(f, encoding="utf-8").read()
        head = t[:5000]
        can = re.search(r'<link rel="canonical" href="([^"]+)"', head)
        rob = re.search(r'<meta name="robots" content="([^"]+)"', head)
        txt = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>|<[^>]+>", " ", t)
        print(f"\n  页面自检：字数 {len(txt.split())} · h2 {t.count('<h2')} · 表 {t.count('<table')} · "
              f"FAQ {t.count('FAQPage')}")
        print(f"  canonical 自指：{'✅' if can and can.group(1).rstrip('/') == (DOMAIN + page).rstrip('/') else '❌ ' + (can.group(1) if can else '无')}")
        print(f"  robots：{'✅ index,follow' if rob and 'index' in rob.group(1) else '⚠️ ' + (rob.group(1) if rob else '无')}")
    else:
        print("  ❌ 本地找不到该页文件")

    sm = os.path.join(SITE, "sitemap.xml")
    if os.path.exists(sm):
        txt = io.open(sm, encoding="utf-8").read()
        print(f"  sitemap 收录：{'✅' if page in txt else '❌'}")

    code = "000"
    for _ in range(2):   # 2026-12-06：偶发 000（瞬时网络/连接失败）→ 重试一次再下结论
        try:
            code = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "20", "-w", "%{http_code}",
                                   DOMAIN + page], capture_output=True, text=True).stdout.strip()
        except Exception:  # noqa: BLE001
            code = "000"
        if code not in ("000", ""):
            break
    try:
        print(f"  线上状态：{code}" + ("（两次都失败，非页面问题，稍后重查）" if code in ("000", "") else ""))
    except Exception:  # noqa: BLE001
        print("  线上状态：curl 不可用")

    smp = os.path.join(WS, "knowledge/experiments/geo-repeat-samples.jsonl")
    if os.path.exists(smp):
        rows = [json.loads(l) for l in open(smp, encoding="utf-8") if l.strip()]
        rows = [r for r in rows if r.get("page") == page]
        valid = [r for r in rows if r["verdict"] in ("cited", "not_cited")]
        cited = sum(1 for r in valid if r["verdict"] == "cited")
        if valid:
            print(f"\n  被引采样：**{cited}/{len(valid)}**"
                  + ("（n<8，不足以下结论）" if len(valid) < 8 else ""))
        else:
            print("\n  被引采样：无")
    return 0


if __name__ == "__main__":
    sys.exit(main())
