#!/usr/bin/env python3
"""geo_ai_layer.py — GEO 的 AI 引擎层测量（Perplexity / AI 答案）。

## 为什么单独一层
2026-11-07 的 GEO 基线只有 `search_proxy` 层（搜索引擎结果里我们是否出现），
**AI 引擎层从来没测过**——而 GEO 的目标恰恰是"AI 回答里是否引用我们"。
两层会不一致：搜索引擎结果页看的是排名，AI 答案看的是"被当成来源引用"。

## 做法
对 query-set 里的查询，真跑 AI 引擎（浏览器带真实会话），
读回答文本 + 引用链接，判断 anaricharge.com 是否被引用，记录引用来源域名（=该抢的位置）。

## 用法
  python3 scripts/metrics/geo_ai_layer.py --per-cluster 1        # 每簇 1 条（基线）
  python3 scripts/metrics/geo_ai_layer.py --ids Q01,Q06,Q11     # 指定
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse

WS = "/Users/kerrychu/anari-charge-website"
QS = os.path.join(WS, "08-execution", "geo", "query-set.json")
OUT = os.path.join(WS, "08-execution", "geo", "geo-citations-ai.json")
RUNS = os.path.join(WS, "08-execution", "geo", "geo-ai-runs.jsonl")
OURS = ("anaricharge.com", "anari energy")
# 我们的数据集 DOI。GEO 的判据不是"品牌被提及"，而是"数据集/页面被列为来源"。
DOI = "10.5281/zenodo.24039549"
DOI_RECORD = "24039549"

# 读回答与链接。Perplexity 的 sources 比正文晚渲染：命中阈值后再等 3 秒并合并链接，
# 否则会把"已引用但来源还没画出"记成 0（2026-11-26 Q16 首轮就差点漏掉）。
READ_JS = """
// 2026-12-05：范围收紧到 <main>。此前用 document.body.innerText，抓到的正文里混进了
// 浏览器/扩展注入的界面文本（「新建会话 / 队友 / 项目」），导致 1,181 字假样本。
// 同时给出 generating 标志：Perplexity 生成中会显示「进行中」，此时不算有效回答。
const m=document.querySelector('main');
const t=(m?m.innerText:'');
const links=[...(m||document).querySelectorAll('a[href^="http"]')].map(a=>a.href)
  .filter(h=>!/perplexity\\.ai|google\\.com|apple\\.com|chrome/i.test(h));
return JSON.stringify({len:t.length, links:[...new Set(links)].slice(0,40),
                       generating: /进行中|Generating|Pro Search/.test(t),
                       txt:t.slice(0,6000)});
"""

sys.path.insert(0, os.path.join(WS, "scripts", "browser"))
from wb import WB, cleanup_all  # noqa: E402


def load_queries():
    d = json.load(open(QS, encoding="utf-8"))
    return d.get("queries") or d


def pick(args, queries):
    if args.ids:
        want = {x.strip() for x in args.ids.split(",") if x.strip()}
        return [q for q in queries if q.get("id") in want]
    if args.per_cluster:
        seen, out = set(), []
        for q in queries:
            c = q.get("cluster")
            if c in seen:
                continue
            seen.add(c)
            out.append(q)
            if len(out) >= args.per_cluster * len({x.get("cluster") for x in queries}):
                break
        return out
    return queries


def ask(wb, query_text, wait=90):   # 2026-12-05：Perplexity Pro 生成常 30-60s，45s 太短
    """在 Perplexity 里跑一条查询，返回 (answer_text, links[])。"""
    url = "https://www.perplexity.ai/search?q=" + urllib.parse.quote(query_text)
    wb.nav(url, new_tab=True)   # 2026-12-05：新标签页，避免读到用户当前页（DSH）
    # 2026-12-05：抓错标签页防线（第二版）。实测 60/90 kW 两条连续拿到 1,181 字，
    # 正文竟是 DSH 自己的界面（创建新队友/项目/会话）→ 抓到应用页而非 Perplexity。
    # 修法：① 用新标签页打开（不碰用户的 DSH 标签）；② 用 wb.js 读 title/url 校验；
    # ③ 正文含应用界面标记 → 判无效（无效抓取 ≠ 低置信）。
    time.sleep(3)
    try:
        _meta = wb.js("({t:document.title,u:location.href})") or {}
    except Exception:  # noqa: BLE001
        _meta = {}
    _t = str(_meta.get("t") or "") if isinstance(_meta, dict) else ""
    _u = str(_meta.get("u") or "") if isinstance(_meta, dict) else ""
    if _t and "perplexity" not in _t.lower() and "perplexity" not in _u.lower():
        wb.nav(url, new_tab=True)
        time.sleep(8)
        try:
            _meta = wb.js("({t:document.title,u:location.href})") or {}
        except Exception:  # noqa: BLE001
            _meta = {}
        _t = str(_meta.get("t") or "") if isinstance(_meta, dict) else ""
        if _t and "perplexity" not in _t.lower():
            print(f"  ⚠️ 抓取目标不是 Perplexity（title={_t[:40]!r}）→ 本条记为无效")
            return "", []
    t0 = time.time()
    # 等回答出现（有 <a href="http 且正文变长）
    while time.time() - t0 < wait:
        time.sleep(4)
        st = wb.eval(READ_JS)
        try:
            st = json.loads(st)
        except Exception:  # noqa: BLE001
            continue
        if st.get("len", 0) > 300 and st.get("links") and not st.get("generating"):
            time.sleep(3)                      # 等 sources 渲染完
            st2 = json.loads(wb.eval(READ_JS))
            merged = list(dict.fromkeys((st.get("links") or []) + (st2.get("links") or [])))
            _txt = st2.get("txt") or st.get("txt", "")
            if any(m in _txt for m in ("创建新队友", "没有可显示的队友", "为您工作的持久型智能体")):
                print("  ⚠️ 抓到的正文是应用界面（非 Perplexity 回答）→ 本条记为无效")
                return "", []
            return _txt, merged
    try:
        st = json.loads(wb.eval(READ_JS))
        _txt = st.get("txt", "")
        if any(m in _txt for m in ("创建新队友", "没有可显示的队友", "为您工作的持久型智能体")):
            print("  ⚠️ 抓到的正文是应用界面（非 Perplexity 回答）→ 本条记为无效")
            return "", []
        return _txt, st.get("links", [])
    except Exception:  # noqa: BLE001
        return "", []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-cluster", type=int, default=0)
    ap.add_argument("--ids", default="")
    ap.add_argument("--engine", default="perplexity")
    ap.add_argument("--query", action="append", default=[],
                    help="探测用：直接给查询文本（可重复），自动记为 extra 样本")
    ap.add_argument("--extra", action="store_true",
                    help="8 周协议已完成后的额外复测（记为额外样本，不进 8 周口径）")
    ap.add_argument("--force", action="store_true",
                    help="跳过采样节奏守卫（会破坏 8 周节奏，仅调试用）")
    ap.add_argument("--dry", action="store_true",
                    help="只测不写（容量演练用；不污染 geo-citations-ai.json 与 runs.jsonl）")
    ap.add_argument("--save-answers", action="store_true",
                    help="把回答正文存进 row.answer（吸收分析需要；默认关）")
    a = ap.parse_args()

    if getattr(a, "query", None):
        # 2026-12-05：支持任意探测查询（实验用；记为 extra 样本，不进 8 周协议）
        queries = [{"id": f"probe{i+1}", "cluster": "probe", "q": q} for i, q in enumerate(a.query)]
        a.extra = True
    else:
        queries = pick(a, load_queries())
    print(f"将测 {len(queries)} 条查询（引擎 {a.engine}）")

    # 2026-12-05：采样节奏守卫。8 周协议要求每次间隔 ≥6.5 天；
    # 提前采样会让「每 7 天 1 次」变成空话，且中位数没有统计意义。
    if not getattr(a, "force", False):
        try:
            import subprocess as _sp
            _cad = _sp.run(["python3", "scripts/knowledge/geo_cadence.py"],
                           cwd=WS, capture_output=True, text=True, timeout=60).stdout
            # 2026-12-05：8 次协议已完成后再跑会污染「8 周样本」序列（第 9 次会让
            # "每 7 天 1 次共 8 次"的口径失效）。协议完成后默认不再采样，需显式 --extra。
            if ("已完成" in _cad or "进入判定" in _cad) and not getattr(a, "extra", False):
                print("  ⛔ GEO 8 周协议已完成（8/8）——本次不采样，避免把第 9 次混进协议序列。")
                for _l in _cad.strip().splitlines()[-2:]:
                    print("     " + _l.strip())
                print("     若确需额外复测（如窄页实验），加 --extra（会记为额外样本，不进 8 周口径）")
                return 0
            if "还不该采" in _cad:
                print("  ⛔ 采样节奏未到（距上次 <6.5 天）——本次不采样。")
                for _l in _cad.strip().splitlines()[-3:]:
                    print("     " + _l.strip())
                print("     到点后再跑；确需提前采请加 --force（会破坏 8 周节奏，不推荐）")
                return 0
        except Exception:
            pass
    # 2026-12-05：脚本化路径已知不可靠（Perplexity 只渲染侧栏；Google 被扩展面板遮挡）。
    # 打印人工兜底清单，确保排期档在脚本失败时也能给出**可执行**的下一步。
    print("\n  ⚠️ 若本脚本失败（历史上 3 次：侧栏/扩展遮挡/快照报错），请走人工：")
    print("     1) knowledge/data/geo-answers-2026-12-08.md 顶部「最小可完成版」9 条（约 15 分钟）")
    print("     2) python3 scripts/knowledge/geo_manual_ingest.py --dry  → 再跑不带 --dry")
    print("     3) python3 scripts/knowledge/geo_ledger_check.py")
    wb = WB(session="geo")
    try:
        rows = []
        for q in queries:
            txt, links = ask(wb, q["q"])
            low = (txt or "").lower()
            # 三个判据必须分开记：11-17 把"提及"当"被引用"，报出虚假的 4/4。
            mentioned = any(o in low for o in OURS)
            our_sources = [l for l in links
                           if any(o in (l or "").lower()
                                  for o in ("anaricharge", "anari energy", "anariev"))]
            cited_in_sources = bool(our_sources)
            doi_cited = any(
                DOI in (l or "") or DOI_RECORD in (l or "") for l in links) or DOI in low
            cited = bool(mentioned or cited_in_sources)
            # 回答里出现的来源域名（=该抢的位置）
            domains = []
            for l in links:
                m = re.match(r"https?://([^/]+)", l)
                if m:
                    domains.append(m.group(1).replace("www.", ""))
            rival = [d for d in dict.fromkeys(domains) if not any(o in d for o in ("anaricharge", "anariev"))]
            row = {"id": q.get("id"), "cluster": q.get("cluster"), "q": q["q"],
                   "engine": a.engine, "cited": bool(cited),
                   "mentioned": bool(mentioned),
                   "cited_in_sources": bool(cited_in_sources),
                   "our_sources": our_sources[:5],
                   "doi_cited": bool(doi_cited),
                   "answer_chars": len(txt or ""),
                     "answer": ((txt or "")[:6000] if getattr(a, "save_answers", False) else ""),
                   "sources": rival[:12],
                   "checked_at": dt.datetime.now().isoformat(timespec="seconds")}
            # 2026-12-05：低置信度标记（来源空 或 回答<1500 字 → 疑似未完整渲染，不算「真的没引」）
            row["low_confidence"] = bool(not row["sources"] or row["answer_chars"] < 1500)
            rows.append(row)
            print(f"  {'✅' if cited_in_sources else '❌'} {row['id']} [{row['cluster']}] {q['q'][:52]} "
                  f"| 回答 {row['answer_chars']} 字 | 来源 {len(rival)} 个"
                  f" | 列入来源 {'✅' if cited_in_sources else '❌'} · 提及 {'✅' if mentioned else '❌'}"
                  f" · DOI {'✅' if doi_cited else '❌'}"
                  + (f" | 我们: {', '.join(our_sources[:2])}" if our_sources else "")
                  + (f" | 前3: {', '.join(rival[:3])}" if rival else "")
                  + (" | ⚠️低置信（疑似未完整渲染）" if row.get("low_confidence") else ""))

        # 2026-12-05：低置信行（疑似未完整渲染）重试，最多 2 次、逐次加等。
        # 实测同一查询可能返回 1,146 字/0 来源（页面没渲染完）——不重试就会记成「未被引」。
        for r in [x for x in rows if x.get("low_confidence")]:
            for _try in range(2):
                time.sleep(6 * (_try + 1))
                txt2, links2 = ask(wb, r["q"])
                if not (len(txt2 or "") > r["answer_chars"] and len(links2) > 0):
                    continue
                low2 = (txt2 or "").lower()
                r["mentioned"] = any(o in low2 for o in OURS)
                r["our_sources"] = [l for l in links2 if any(
                    o in (l or "").lower() for o in ("anaricharge", "anari energy", "anariev"))][:5]
                r["cited_in_sources"] = bool(r["our_sources"])
                r["cited"] = bool(r["mentioned"] or r["cited_in_sources"])
                doms2 = [m.group(1).replace("www.", "") for m in
                         (re.match(r"https?://([^/]+)", l) for l in links2) if m]
                r["sources"] = [d for d in dict.fromkeys(doms2)
                                if not any(o in d for o in ("anaricharge", "anariev"))][:12]
                r["answer_chars"] = len(txt2 or "")
                r["low_confidence"] = bool(not r["sources"] or r["answer_chars"] < 1500)
                r["retried"] = _try + 1
                print(f"  🔁 {r['id']} 第{_try+1}次重试：{r['answer_chars']} 字 / {len(r['sources'])} 来源")
                break

        old = []
        if os.path.exists(OUT):
            try:
                old = (json.load(open(OUT, encoding="utf-8")).get("rows") or [])
            except Exception:  # noqa: BLE001
                old = []
        old_ids = {(r.get("id"), r.get("engine")) for r in rows}
        merged = rows + [r for r in old if (r.get("id"), r.get("engine")) not in old_ids]
        payload = {"layer": "ai_engine", "engine": a.engine,
                   "checked_at": dt.datetime.now().isoformat(timespec="seconds"),
                   "rows": merged}
        if getattr(a, "dry", False):
            print("\n  [dry] 不写 geo-citations-ai.json / runs.jsonl（容量演练）")
        else:
            json.dump(payload, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        # 每轮一行的追加台账：旧文件只保留"每个查询最后一次"，会抹掉趋势。
        snap = {"checked_at": payload["checked_at"], "engine": a.engine,
                "panel": [r["id"] for r in rows],
                "checked": len(rows),
                "cited_in_sources": sum(1 for r in rows if r["cited_in_sources"]),
                "mentioned": sum(1 for r in rows if r["mentioned"]),
                "doi_cited": sum(1 for r in rows if r["doi_cited"])}
        if not getattr(a, "dry", False):
            with open(RUNS, "a", encoding="utf-8") as f:
                f.write(json.dumps(snap, ensure_ascii=False) + "\n")
        # 2026-12-05：低置信（疑似未完整渲染）不计入被引率分母——未知 ≠ 0。
        valid = [r for r in rows if not r.get("low_confidence")]
        low = [r for r in rows if r.get("low_confidence")]
        n = len(valid)
        c = sum(1 for r in valid if r["cited_in_sources"])
        m = sum(1 for r in valid if r["mentioned"])
        print(f"\n本轮：有效 {n} 条（低置信 {len(low)} 条已排除）→ 列入来源 {c}/{n} · 提及 {m}/{n}")
        if low:
            print(f"   ⚠️ 低置信查询（不算 0，需人工补测）：{[r['id'] for r in low]}")
        print(f"  写入 {OUT} 与 {RUNS}")
        # 2026-12-05：同步写一份「采样台账」行（与 geo_manual_ingest 同结构），
        # 否则 geo_cadence/geo_ledger_check 读的是 history.jsonl，自动跑完仍显示 7/8。
        HIST = (os.environ.get("GEO_HIST") or
                os.path.join(WS, "08-execution/geo/geo-citations-ai-history.jsonl"))
        rec = {"checked_at": dt.datetime.now().isoformat(timespec="seconds"),
               "engine": a.engine, "mode": "auto",
               "extra": bool(getattr(a, "extra", False)),
               "checked": len(rows),
               "cited": sum(1 for r in rows if r.get("cited_in_sources")),
               "mentioned": sum(1 for r in rows if r.get("mentioned")),
               "low_confidence": len([r for r in rows if r.get("low_confidence")]),
               "per_query": [{"q": r["q"], "cluster": r.get("cluster"),
                              "cited": bool(r.get("cited_in_sources")),
                              "mentioned": bool(r.get("mentioned")),
                              "low_confidence": bool(r.get("low_confidence")),
                              "sources": (r.get("sources") or [])[:3]} for r in rows]}
        if getattr(a, "dry", False):
            print("  [dry] 不写采样台账 history.jsonl")
        else:
            with open(HIST, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"  已追加采样台账：history.jsonl（第 {len(rows)} 条查询，per_query 含 {len(rows)} 项）")

    finally:
        try:
            cleanup_all(verbose=False)
        except Exception:  # noqa: BLE001
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
