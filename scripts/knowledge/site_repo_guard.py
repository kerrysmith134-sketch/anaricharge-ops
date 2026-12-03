#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""site_repo_guard.py — 站点仓库「冻结期内必须干净」守卫

## 为什么（2026-12-02 事故）
我在 /tmp 沙箱演练 apply_cohort，脚本硬编码路径改了**生产仓库 14 个页面**。
当时仍在冻结期，这些未提交改动可能被后续 git add -A 带进发布。

## 规则
- 冻结期（ops/FREEZE.json active=true）内：站点仓库 `git status --porcelain` 必须为空
- 非冻结期：只打印状态，不判失败（执行日会有短暂 dirty 窗口）

用法：python3 scripts/knowledge/site_repo_guard.py
退出码：0 干净或非冻结期 / 1 冻结期内有未提交改动
"""
import json, os, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site")


def main():
    freeze = {}
    fp = os.path.join(WS, "ops/FREEZE.json")
    if os.path.exists(fp):
        try:
            freeze = json.load(open(fp, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            freeze = {}
    active = bool(freeze.get("active"))
    st = subprocess.run(["git", "-C", SITE, "status", "--porcelain"], capture_output=True, text=True).stdout
    dirty = [l for l in st.splitlines() if l.strip()]
    head = subprocess.run(["git", "-C", SITE, "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    behind = subprocess.run(["git", "-C", SITE, "rev-list", "--count", "HEAD..origin/main"],
                            capture_output=True, text=True).stdout.strip()
    print(f"  站点仓库 HEAD={head} · 未提交 {len(dirty)} 个 · 落后上游 {behind or '?'}")
    print(f"  冻结：{freeze.get('start')} ~ {freeze.get('end')} · active={active}")
    if dirty:
        for l in dirty[:10]:
            print(f"   · {l}")
        if active:
            print("  ⛔ 冻结期内站点仓库有未提交改动——这是 2026-12-02 事故的形态，必须还原或说明")
            print("     若这些文件是**并行团队正在写**（看 mtime 是否几分钟内），"
                  "等他们提交后再跑；**不要替他们 commit**（R12/R14）")
            for l in dirty[:3]:
                f = l.split()[-1]
                try:
                    import os as _os, datetime as _dt
                    mt = _dt.datetime.fromtimestamp(_os.path.getmtime(os.path.join(SITE, f)))
                    print(f"     · {f} · mtime {mt:%H:%M}")
                except Exception:
                    pass
            return 1
        print("  ⚠️ 非冻结期，允许存在改动（执行/发布窗口），仅提示")
    else:
        print("  ✅ 站点仓库干净")
    return 0


if __name__ == "__main__":
    sys.exit(main())
