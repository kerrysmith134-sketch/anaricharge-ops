#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cohort_contamination_check.py — 观察期内有没有人动过队列页（实验污染检查）

## 为什么
12-13 执行后，14 页进入 14 天观察期（12-13~12-26）。
若期间**别人**（并行团队/内容档）改了这些页的 title/meta 或正文，
12-28 的判定就不再是"我们的补丁"的效果——这是最容易发生的隐性污染。

## 检查
1. 取 window 内（默认 2026-12-13~2026-12-26）站点仓库里**触达 14 个队列文件**的提交
2. 逐个提交看 diff 是否改到 `<title>` / meta description / og:title / h1
3. 有 → ⛔ 列出来；没有 → ✅

用法：
  python3 scripts/knowledge/cohort_contamination_check.py            # 默认窗口
  python3 scripts/knowledge/cohort_contamination_check.py --since 2026-12-13 --until 2026-12-26
退出码：0 干净 / 1 有污染 / 2 无法验证（路径、远端、浅克隆、脏工作树或 Git 失败）
"""
import argparse, datetime as dt, json, os, re, subprocess, sys

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from workspace_config import resolve_workspace  # noqa: E402

WS = str(resolve_workspace())
SITE = os.path.join(WS, "06-site/anari-new-site")
COHORT = os.path.join(WS, "knowledge/cohorts/2026-12.json")


def git_boundary(day, end_of_day=False):
    """Return an explicit America/Los_Angeles boundary independent of host TZ."""
    from zoneinfo import ZoneInfo
    value = dt.date.fromisoformat(day)
    clock = dt.time(23, 59, 59) if end_of_day else dt.time(0, 0, 0)
    return dt.datetime.combine(value, clock, tzinfo=ZoneInfo("America/Los_Angeles")).isoformat()


def site_repo_preflight(site):
    """Return a blocking reason unless this is the expected, complete, clean site checkout."""
    if not os.path.isdir(site):
        return f"site workspace missing: {site}"
    rev = subprocess.run(
        ["git", "-C", site, "rev-parse", "--is-inside-work-tree"],
        capture_output=True, text=True,
    )
    if rev.returncode != 0 or rev.stdout.strip() != "true":
        return "site path is not an accessible Git worktree"
    remote = subprocess.run(
        ["git", "-C", site, "remote", "get-url", "origin"],
        capture_output=True, text=True,
    )
    remote_url = (remote.stdout or "").strip().lower().replace(":", "/").rstrip("/")
    if remote_url.endswith(".git"):
        remote_url = remote_url[:-4]
    if remote.returncode != 0 or not remote_url.endswith("/kerrysmith134-sketch/anaricharge-website"):
        return f"origin remote is not the expected AnariCharge website repository: {remote_url[:180]}"
    shallow = subprocess.run(
        ["git", "-C", site, "rev-parse", "--is-shallow-repository"],
        capture_output=True, text=True,
    )
    if shallow.returncode != 0 or shallow.stdout.strip() != "false":
        return "site Git history is shallow or cannot be verified"
    status = subprocess.run(
        ["git", "-C", site, "status", "--porcelain", "--untracked-files=all"],
        capture_output=True, text=True,
    )
    if status.returncode != 0:
        return "site Git working-tree status cannot be verified"
    if (status.stdout or "").strip():
        return "site Git working tree is dirty; uncommitted changes make contamination UNKNOWN"
    return None


def remote_default_branch_preflight(site):
    """Require the local checkout to contain the remote default-branch tip.

    A clean, full-history clone can still be stale. Without this check, a scan
    could report zero commits while missing newer commits already on GitHub.
    """
    remote_head = subprocess.run(
        ["git", "-C", site, "ls-remote", "origin", "HEAD"],
        capture_output=True, text=True, timeout=30,
    )
    if remote_head.returncode != 0:
        return "cannot verify remote default-branch HEAD: " + (remote_head.stderr or "").strip()[:240]
    fields = (remote_head.stdout or "").strip().split()
    if len(fields) < 2 or fields[1] != "HEAD" or not re.fullmatch(r"[0-9a-fA-F]{40}", fields[0]):
        return "remote default-branch HEAD response is missing or malformed"
    sha = fields[0].lower()
    present = subprocess.run(
        ["git", "-C", site, "cat-file", "-e", f"{sha}^{{commit}}"],
        capture_output=True, text=True, timeout=30,
    )
    if present.returncode != 0:
        return "remote default-branch HEAD is absent from the local object database; fetch the website repository"
    ancestor = subprocess.run(
        ["git", "-C", site, "merge-base", "--is-ancestor", sha, "HEAD"],
        capture_output=True, text=True, timeout=30,
    )
    if ancestor.returncode != 0:
        return "local HEAD does not contain the current remote default-branch HEAD"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-12-13")
    ap.add_argument("--until", default="2026-12-26")
    a = ap.parse_args()

    if not os.path.isfile(COHORT):
        print(f"  ⛔ 队列文件不存在：{COHORT}；污染状态 UNKNOWN")
        return 2
    preflight_error = site_repo_preflight(SITE)
    if preflight_error:
        print(f"  ⛔ {preflight_error}；污染状态 UNKNOWN")
        return 2
    freshness_error = remote_default_branch_preflight(SITE)
    if freshness_error:
        print(f"  ⛔ {freshness_error}；污染状态 UNKNOWN")
        return 2
    try:
        if dt.date.fromisoformat(a.since) > dt.date.fromisoformat(a.until):
            print("  ⛔ 检查窗口无效：since 晚于 until")
            return 2
    except ValueError:
        print("  ⛔ 日期必须为 YYYY-MM-DD；污染状态 UNKNOWN")
        return 2

    c = json.load(open(COHORT, encoding="utf-8"))
    files = ["site/" + p["patch"]["file"] for p in c.get("pages", [])
             if p.get("patch") and not p.get("excluded")]
    if not files:
        print("  ⛔ 队列没有可检查的 patch 文件；污染状态 UNKNOWN")
        return 2

    since = git_boundary(a.since)
    until = git_boundary(a.until, end_of_day=True)
    print(f"  检查窗口 {a.since} ~ {a.until}（America/Los_Angeles）· 队列 {len(files)} 页")
    r = subprocess.run(
        ["git", "-C", SITE, "log", f"--since={since}", f"--until={until}",
         "--format=%h|%ad|%s", "--date=format:%m-%d %H:%M", "--"] + files,
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        print(f"  ⛔ git log 失败；污染状态 UNKNOWN：{r.stderr.strip()[:500]}")
        return 2

    lines = [line for line in r.stdout.splitlines() if line.strip()]
    if not lines:
        print("  ✅ 观察期内队列页 0 个提交（无污染）")
        return 0

    print(f"  ⚠️ 观察期内有 {len(lines)} 个提交触达队列页：")
    dirty = 0
    for line in lines:
        h, date, subj = (line.split("|", 2) + ["", ""])[:3]
        show = subprocess.run(
            ["git", "-C", SITE, "show", h, "--format=", "--"] + files,
            capture_output=True, text=True,
        )
        if show.returncode != 0:
            print(f"  ⛔ git show {h} 失败；污染状态 UNKNOWN：{show.stderr.strip()[:300]}")
            return 2
        diff = show.stdout
        changes_title = bool(re.search(r"^[+-].*<title\b", diff, re.M | re.I))
        changes_meta = bool(re.search(
            r"""^[+-].*<meta\b[^>]*name=["']description["']""", diff, re.M | re.I
        ))
        changes_og = bool(re.search(
            r"""^[+-].*<meta\b[^>]*property=["']og:title["']""", diff, re.M | re.I
        ))
        changes_h1 = bool(re.search(r"^[+-].*<h1\b", diff, re.M | re.I))
        contaminated = changes_title or changes_meta or changes_og or changes_h1
        flag = "⛔ 改了 title/meta/og/h1" if contaminated else "· 仅其它改动"
        dirty += int(contaminated)
        print(f"  {flag} · {h} {date} {subj[:65]}")
    if dirty:
        print(f"  ⛔ {dirty} 个提交改了 title/meta/og/h1 → 判定前必须评估污染")
        return 1
    print("  ✅ 无 title/meta/og/h1 改动（其它改动可接受，但需在报告里说明）")
    return 0

if __name__ == "__main__":
    sys.exit(main())
