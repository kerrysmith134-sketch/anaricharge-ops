#!/usr/bin/env python3
"""draft_guard.py — 对外草稿的事实/链接守卫（借 overads「数字或链接没给过就扣下」的做法）

检查对象：外联邮件、社媒草稿、投稿稿（md/txt）。
规则：
  R1 数字：草稿里的数字必须能在「事实库（verified）」或「--context 提供的上下文」里找到，
           否则标红（黄名单：年份 2024–2030、列表序号 1–10、时间单位内的常规数除外）。
  R2 链接：只放行白名单域名（自家站/DOI/社媒平台/wa.me），其他域名标红。
  R3 话术：命中禁用词（竞品名、"保证"、未经授权的折扣表述）标红。

用法：
  python3 scripts/outbound/draft_guard.py <file...>
  python3 scripts/outbound/draft_guard.py --dir 08-execution/marketing-outbound 08-execution/community/pending
  python3 scripts/outbound/draft_guard.py --context 08-execution/tech/2026-12-06-x.md <file>
退出码：0 通过 / 1 有违规 / 2 参数或读取错误。
"""
import argparse
import json
import os
import re
import sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FACT_LIB = os.path.join(WS, "06-site/anari-new-site/ops/fact-library.json")
CLAIM_REG = os.path.join(WS, "06-site/anari-new-site/ops/claim-registry.json")

ALLOWED_DOMAINS = {
    "anaricharge.com", "www.anaricharge.com", "zenodo.org", "doi.org", "www.doi.org",
    "linkedin.com", "www.linkedin.com", "quora.com", "www.quora.com",
    "github.com", "wa.me", "mailto",
}
# 竞品/禁用词：不点名竞品（R2）；不承诺未落合同的指标
BANNED_TERMS = ["保证 97", "guarantee", "TESLA", "Tesla", "ABB", "Alpitronic", "Kempower", "BTC Power"]
NUM_RE = re.compile(r"(?<![\w.])(?:[$€£]\s?)?\d[\d,\.]*\s?(?:%|kW|kWh|MW|h|hrs?|hours?|days?|weeks?|months?|years?|countries?|clients?|cities?|sites?|min)?(?![\w])")
URL_RE = re.compile(r"https?://[^\s)>\]\"']+")
YEAR_OR_SMALL = lambda s: (s.isdigit() and (int(s) <= 10 or 2024 <= int(s) <= 2030))


def load_site_data_text():
    """站点 public 数据（cost-bands / findings / data JSON）里的数字属于公开事实，可引用。"""
    out = []
    data_dir = os.path.join(WS, "06-site/anari-new-site/site/data")
    if os.path.isdir(data_dir):
        for f in os.listdir(data_dir):
            if f.endswith((".json", ".html")):
                try:
                    out.append(open(os.path.join(data_dir, f), encoding="utf-8", errors="replace").read())
                except Exception:
                    pass
    return "\n".join(out)


def load_fact_numbers():
    nums = set()
    try:
        d = json.load(open(FACT_LIB, encoding="utf-8"))
        for f in d.get("facts", []):
            if str(f.get("status", "")).lower() not in ("verified", ""):
                continue
            val = str(f.get("value", ""))
            for m in re.findall(r"\d[\d,\.]*", val):
                nums.add(m.rstrip(".").replace(",", ""))
    except Exception as e:  # noqa: BLE001
        print(f"[draft_guard] 事实库不可读：{e}", file=sys.stderr)
    return nums


def norm_num(s):
    s = s.strip().replace(",", "")
    s = re.sub(r"^[\$€£]\s?", "", s)
    m = re.match(r"\d[\d\.]*", s)
    return m.group(0) if m else s


SITE = os.path.join(WS, "06-site/anari-new-site/site")


def auto_context(text):
    """草稿里引用的站内页面 → 自动当上下文（这样'页面上写过的数字'不算凭空编造）。"""
    ctx = ""
    for m in re.finditer(r"(/(?:blog|markets|cost|tools|data|academy|playbooks|products|regulations|cases)/[a-z0-9\-]+/?)", text):
        rel = m.group(1).strip("/")
        for cand in (os.path.join(SITE, rel + ".html"), os.path.join(SITE, rel, "index.html")):
            if os.path.exists(cand):
                ctx += open(cand, encoding="utf-8", errors="replace").read()
                break
    return ctx


def recipient_domains(text):
    """收件人/目标方自己的域名不算外链（投稿页/联系页是合理的）。"""
    doms = set()
    for m in re.finditer(r"@([a-z0-9\-\.]+\.[a-z]{2,})", text, re.I):
        doms.add(m.group(1).lower())
    try:
        pool = json.load(open(os.path.join(WS, "08-execution/channel/integrator-pool.json"), encoding="utf-8"))
        for t in pool.get("targets", []):
            if t.get("domain"):
                doms.add(t["domain"].lower())
    except Exception:
        pass
    return doms


def check_file(path, fact_nums, context_text):
    text = open(path, encoding="utf-8", errors="replace").read()
    context_text = context_text + auto_context(text)
    rcpt = recipient_domains(text)
    violations = []
    # 数字：先去掉"700 words / 900 词"这类投稿字数要求（是格式约束，不是事实声明）
    text_for_numbers = re.sub(r"\d[\d,]*\s*(?:words?|词)", " ", text)
    # 数字
    for m in NUM_RE.finditer(text_for_numbers):
        raw = m.group(0).strip()
        n = norm_num(raw)
        if not n or YEAR_OR_SMALL(n):
            continue
        if n in fact_nums or n in context_text:
            continue
        violations.append({"rule": "R1_number", "value": raw, "pos": m.start(), "hint": "事实库/上下文里没有这个数字"})
    # 链接
    for m in URL_RE.finditer(text):
        url = m.group(0)
        host = re.sub(r"^https?://", "", url).split("/")[0].lower()
        if host.startswith("www."):
            host_bare = host[4:]
        else:
            host_bare = host
        if host in ALLOWED_DOMAINS or host_bare in ALLOWED_DOMAINS:
            continue
        if host_bare in rcpt or any(host_bare.endswith("." + d) for d in rcpt):
            continue
        # 目标站自己的投稿/联系/建议入口是合理的（不是"引用外部来源"）
        if re.search(r"/(contact|submit|write-for-us|contribute|tip|tips|press|advertise|submission|about)/?($|[?#])", url):
            continue
        violations.append({"rule": "R2_link", "value": url, "pos": m.start(), "hint": "域名不在白名单"})
    # 话术
    for t in BANNED_TERMS:
        i = text.find(t)
        if i >= 0:
            violations.append({"rule": "R3_term", "value": t, "pos": i, "hint": "禁用表述（R2 不点名竞品 / 不承诺未落合同指标）"})
    return violations


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--dir", nargs="*", default=[])
    ap.add_argument("--context", nargs="*", default=[])
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    paths = list(a.files)
    for d in a.dir:
        for root, _dirs, fs in os.walk(os.path.join(WS, d) if not os.path.isabs(d) else d):
            for f in fs:
                if f.endswith((".md", ".txt")):
                    paths.append(os.path.join(root, f))
    if not paths:
        print("没有要检查的文件。", file=sys.stderr)
        return 2
    fact_nums = load_fact_numbers()
    context_text = load_site_data_text()
    for c in a.context:
        p = c if os.path.isabs(c) else os.path.join(WS, c)
        if os.path.exists(p):
            context_text += open(p, encoding="utf-8", errors="replace").read()

    results, bad = {}, 0
    for p in paths:
        full = p if os.path.isabs(p) else os.path.join(WS, p)
        try:
            v = check_file(full, fact_nums, context_text)
        except Exception as e:  # noqa: BLE001
            v = [{"rule": "R0_read", "value": str(e)[:120], "pos": 0, "hint": "读取失败"}]
        rel = os.path.relpath(full, WS)
        results[rel] = v
        if v:
            bad += 1
            print(f"❌ {rel} — {len(v)} 处")
            for x in v[:8]:
                print(f"   [{x['rule']}] {x['value']}  ← {x['hint']}")
        else:
            print(f"✅ {rel}")
    if a.json:
        json.dump(results, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n合计：{len(paths)} 个文件，{bad} 个有违规")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
