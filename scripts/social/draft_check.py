#!/usr/bin/env python3
"""draft_check.py — 发布前检查「这条稿子有没有依据」。

为什么要它（S3）：Depost 给建议时会标「参考了你哪几篇」；我们过去每周都在重新猜角度。
约定：**dispatch 与 pack 必须写两行**——
  主题族：可用率 / 可靠性
  依据：11-28 可用率帖 341 曝光 + /blog/ev-charger-uptime-sla-measurement
没有这两行，就等于「这一条是拍脑袋写的」，应该有成本。

用法：
  python3 scripts/social/draft_check.py 08-execution/social/2026-12-06-dispatch.md
  python3 scripts/social/draft_check.py --all-today        # 检查今天所有 dispatch / pack
  python3 scripts/social/draft_check.py --len 280 file.md  # 额外检查 280 字符摘要是否超长
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

WS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SOCIAL = os.path.join(WS, "08-execution", "social")


TEMPLATE_MARKERS = [
    "three things decide", "the first is", "in conclusion", "it is worth noting",
    "here is what", "let me break", "firstly", "secondly", "key takeaways",
]


def check_first_person(txt):
    """r/electricvehicles 的窄口径自查：禁清单、禁模板句、必须有具体数字与身份披露。"""
    errs = []
    low = txt.lower()
    for m in TEMPLATE_MARKERS:
        if m in low:
            errs.append(("template-phrase:" + m, ""))
    if re.search(r"(?m)^\s*(?:\d[).]|[-·•])\s+", txt):
        errs.append(("uses-list", ""))
    if not re.search(r"\d+\s*(?:kW|%|°C|C\b|hours?|h\b|years?)", txt):
        errs.append(("no-concrete-number", ""))
    if "manufacturer" not in low:
        errs.append(("no-disclosure", ""))
    return errs


def check(path, maxlen=None, first_person=False):
    if not os.path.exists(path):
        return [("missing", path)]
    txt = open(path, encoding="utf-8").read()
    errs = []
    # 队列文件（approval.py new 建的 q-*.md）用 meta 行代替 主题族/依据；只要求 meta 可解析
    first = txt.splitlines()[0] if txt.splitlines() else ""
    if os.path.basename(path).startswith("q-"):
        try:
            meta = json.loads(first)
            if meta.get("question_url"):
                return []
        except Exception:  # noqa: BLE001
            pass
    if not re.search(r"主题族[:：]\s*\S", txt):
        errs.append(("no-topic-family", path))
    if not re.search(r"依据[:：]\s*\S", txt):
        errs.append(("no-basis", path))
    if first_person:
        # 只检查正文：约定用两条 --- 包住可直接发布的文本；没有分隔符时退回整份文件
        parts = txt.split("\n---\n")
        body = parts[1] if len(parts) >= 3 else (parts[1] if len(parts) == 2 else txt)
        errs.extend(check_first_person(body))
    if maxlen:
        # 只量「280 字符摘要」那一节里的引用块（整份文件里还有别的引用块，比如评论版本）
        m = re.search(r"^#{1,6}[^\n]*(?:280|单点摘要)[^\n]*\n(.+?)(?=^#{1,6}\s|\Z)", txt, flags=re.M | re.S)
        if m:
            block = re.search(r"(?:^> .+\n?)+", m.group(1), flags=re.M)
            if block:
                plain = re.sub(r"^> ", "", block.group(0), flags=re.M).strip()
                if len(plain) > maxlen:
                    errs.append(("over-%d-chars:%d" % (maxlen, len(plain)), path))
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--all-today", action="store_true")
    ap.add_argument("--len", type=int, default=None)
    ap.add_argument("--reddit-first-person", action="store_true",
                    help="按 r/electricvehicles 窄口径自查（禁清单/模板句，要求具体数字与身份披露）")
    a = ap.parse_args()

    files = list(a.files)
    if a.all_today:
        today = str(dt.date.today())
        for d in (SOCIAL, os.path.join(SOCIAL, "packs")):
            if not os.path.isdir(d):
                continue
            for f in sorted(os.listdir(d)):
                skip = ("BENCHMARK", "PLAYBOOK", "SUBS", "TEMPLATE")
                if a.reddit_first_person and "reddit" not in f.lower():
                    continue
                if f.startswith(today) and f.endswith(".md") and not any(k in f for k in skip):
                    files.append(os.path.join(d, f))
    if not files:
        print("没有要检查的文件"); return 2

    bad = 0
    for f in files:
        errs = check(f, a.len, a.reddit_first_person)
        if errs:
            bad += 1
            for code, _ in errs:
                print("❌ %-60s %s" % (os.path.basename(f), code))
        else:
            print("✅ %-60s 主题族/依据 齐全" % os.path.basename(f))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
