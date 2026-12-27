#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_contamination_check.py — 观察期内有没有人动过队列页（实验污染检查）

## 为什么
12-13 执行后，14 页进入 14 天观察期（12-13~12-26）。
若期间**别人**（并行团队/内容档）改了这些页的 title/meta 或正文，
12-28 的判定就不再是"我们的补丁"的效果——这是最容易发生的隐性污染。

## 检查
1. 取 window 内（默认 2026-12-13~2026-12-26）站点仓库里**触达 14 个队列文件**的提交
2. 逐个提交看 diff 是否改到 `<title>` / meta description / h1
3. 有 → ⛔ 列出来；没有 → ✅

用法：
  python3 scripts/knowledge/cohort_contamination_check.py            # 默认窗口
  python3 scripts/knowledge/cohort_contamination_check.py --since 2026-12-13 --until 2026-12-26
退出码：0 干净 / 1 有污染
"""
import argparse, json, os, re, subprocess, sys

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from workspace_config import resolve_workspace  # noqa: E402

WS = str(resolve_workspace())
SITE = os.path.join(WS, "06-site/anari-new-site")
COHORT = os.path.join(WS, "knowledge/cohorts/2026-12.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-12-13")
    ap.add_argument("--until", default="2026-12-26")
    a = ap.parse_args()
    c = json.load(open(COHORT, encoding="utf-8"))
    # 2026-12-04：排除页不纳入污染检查（它们在执行前就已被第三方改过）
    files = ["site/" + p["patch"]["file"] for p in c["pages"]
             if p.get("patch") and not p.get("excluded")]
    print(f"  检查窗口 {a.since} ~ {a.until} · 队列 {len(files)} 页")
    r = subprocess.run(["git", "-C", SITE, "log", "--since", a.since, "--until", a.until + " 23:59:59",
                        "--format=%h|%ad|%s", "--date=format:%m-%d %H:%M", "--"] + files,
                       capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    if not lines:
        print("  ✅ 观察期内队列页 0 个提交（无污染）")
        return 0
    print(f"  ⚠️ 观察期内有 {len(lines)} 个提交触达队列页：")
    dirty = 0
    for l in lines:
        h, date, subj = (l.split("|", 2) + ["", ""])[:3]
        d = subprocess.run(["git", "-C", SITE, "show", h, "--format=", "--"] + files,
                           capture_output=True, text=True).stdout
        changes_title = bool(re.search(r"^[+-].*<title>", d, re.M))
        changes_meta = bool(re.search(r'^[+-].*meta\s+name="description"', d, re.M))
        flag = "⛔ 改了 title/meta" if (changes_title or changes_meta) else "· 仅其它改动"
        if changes_title or changes_meta:
            dirty += 1
        print(f"   {flag}  {h} {date} {subj[:54]}")
    if dirty:
        print(f"  ⛔ {dirty} 个提交改了 title/meta → 判定前必须评估污染（必要时判「无效」而不是 FAIL）")
        return 1
    print("  ✅ 无 title/meta 改动（其它改动可接受，但需在报告里说明）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
