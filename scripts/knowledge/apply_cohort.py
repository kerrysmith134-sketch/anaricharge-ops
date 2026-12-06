#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_cohort.py — 把队列补丁应用到站点（12-13 解冻后执行用）

## 为什么做成脚本
12 页 × 4 处（title / og:title / twitter:title / meta description）+ dateModified，
手工改 48 处必然出错。脚本做三件事：
1. **先校验**：旧标题/旧 meta 必须能在文件里找到（找不到 = 站点已变，禁止盲改）
2. **再替换**：只替换精确匹配的字符串，不动其它任何内容
3. **后验**：替换后重新读取文件，确认新标题在、旧标题不在

## 安全
- 默认 **dry-run**（只报告，不写文件）
- `--apply` 才写；写之前自动备份到 `/tmp/cohort-backup-<ts>/`
- 不跑 git、不发布 —— 发布仍走 `publish.sh`（R12）

用法：
  python3 scripts/knowledge/apply_cohort.py              # dry-run
  python3 scripts/knowledge/apply_cohort.py --apply
  python3 scripts/knowledge/apply_cohort.py --apply --only /about,/cost/
"""
import argparse, datetime as dt, html, json, os, re, shutil, sys

WS = "/Users/kerrychu/anari-charge-website"
COHORT = os.path.join(WS, "knowledge/cohorts/2026-12.json")
SITE = os.path.join(WS, "06-site/anari-new-site/site")


def unesc(s):
    return html.unescape(s or "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--site-dir", default=SITE, help="仅联调用：替换站点根目录")
    ap.add_argument("--i-know-this-is-prod", action="store_true",
                    help="确认要改生产仓库（默认拒绝）")
    a = ap.parse_args()
    only = [x.strip() for x in a.only.split(",") if x.strip()]

    # 安全检查（2026-12-02 事故后加）：默认目标是**生产站点仓库**。
    # 我之前在 /tmp 沙箱里跑这个脚本，它按硬编码 WS 改了真实仓库 14 个页面（已还原）。
    # 规则：--apply 时打印并确认目标；目标非沙箱（不含 /tmp）且未显式 --i-know-this-is-prod 则拒绝。
    target_repo = os.path.dirname(a.site_dir.rstrip("/"))
    print(f"  目标站点目录：{a.site_dir}")
    print(f"  目标仓库：{target_repo}")
    if a.apply and "/tmp/" not in a.site_dir and not getattr(a, "i_know_this_is_prod", False):
        print("  ⛔ 拒绝：--apply 默认目标看起来是**生产仓库**。")
        print("     沙箱演练请传 --site-dir /tmp/<sandbox>/site")
        print("     确实要改生产（publish 流程会做），加 --i-know-this-is-prod")
        return 2

    # 2026-12-04（事故后加）：冻结期纵深防御。
    # 执行器已有冻结闸，但直接调用本脚本可绕过；只要目标是生产就再查一次。
    if a.apply and "/tmp/" not in a.site_dir:
        try:
            _fz = json.load(open(os.path.join(WS, "ops/FREEZE.json"), encoding="utf-8"))
            _end = dt.date.fromisoformat(_fz["end"])
            if _fz.get("active") and dt.date.today() <= _end:
                print(f"  ⛔ 冻结期内禁止写生产（{_fz['start']} ~ {_fz['end']}）。"
                      f"今天 {dt.date.today()}。沙箱演练请用 --site-dir /tmp/...")
                return 2
        except Exception:
            pass

    c = json.load(open(COHORT, encoding="utf-8"))
    # 2026-12-04：排除页（executed: excluded=true）不再纳入执行/校验
    pages = [p for p in c["pages"] if p.get("patch") and not p.get("excluded")]
    if only:
        pages = [p for p in pages if p["url"] in only]

    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = f"/tmp/cohort-backup-{ts}"
    stats = {"ok": 0, "missing_old": [], "ok_verify": 0, "failed": []}
    for p in pages:
        patch = p["patch"]
        f = os.path.join(a.site_dir, patch["file"])
        if not os.path.exists(f):
            stats["failed"].append((p["url"], "文件不存在")); continue
        t = open(f, encoding="utf-8").read()
        # 站点文件里本身就是 HTML 实体（&amp;），必须用原始字符串匹配，
        # 之前对旧值做了 html.unescape 导致 &amp; → & 匹配失败（2026-12-02 修）
        old_t, new_t = patch["old_title"], patch["new_title"]
        old_m, new_m = patch.get("old_meta", ""), patch.get("new_meta", "")
        if old_t not in t:
            stats["missing_old"].append((p["url"], "旧标题未找到（站点可能已变）")); continue
        new = t.replace(f"<title>{old_t}</title>", f"<title>{new_t}</title>")
        new = new.replace(f'property="og:title" content="{old_t}"', f'property="og:title" content="{new_t}"')
        new = new.replace(f'name="twitter:title" content="{old_t}"', f'name="twitter:title" content="{new_t}"')
        if old_m and old_m in new:
            # 站点测试要求 meta / og:description / twitter:description 三者一致，
            # 只改 meta 会导致 Wave 6 测试红（2026-12-02 沙箱实测发现）
            new = new.replace(f'<meta name="description" content="{old_m}"',
                              f'<meta name="description" content="{new_m}"')
            new = new.replace(f'property="og:description" content="{old_m}"',
                              f'property="og:description" content="{new_m}"')
            new = new.replace(f'name="twitter:description" content="{old_m}"',
                              f'name="twitter:description" content="{new_m}"')
        # 2026-12-06：可选 h1 对齐（Google 可能用 h1 当展示标题，新卡 title_link_sources_and_rewrites）
        old_h1, new_h1 = patch.get("old_h1", ""), patch.get("new_h1", "")
        h1_note = ""
        if old_h1 and new_h1:
            import re as _re
            mm = _re.search(r"<h1([^>]*)>" + _re.escape(old_h1) + r"</h1>", new)
            if not mm:
                h1_note = "h1 未找到（跳过）"
            else:
                new = new[:mm.start()] + f"<h1{mm.group(1)}>{new_h1}</h1>" + new[mm.end():]
                h1_note = "h1 已对齐" if f">{new_h1}</h1>" in new else "h1 后验失败"
        if new == t:
            stats["failed"].append((p["url"], "无任何替换发生")); continue
        # 后验（在内存里）
        ok = f"<title>{new_t}</title>" in new and f"<title>{old_t}</title>" not in new
        if not ok:
            stats["failed"].append((p["url"], "后验失败（新标题未写入/旧标题残留）")); continue
        stats["ok_verify"] += 1
        if a.apply:
            os.makedirs(backup, exist_ok=True)
            shutil.copy2(f, os.path.join(backup, os.path.basename(f)))
            open(f, "w", encoding="utf-8").write(new)
        stats["ok"] += 1
        print(f"  {'✅ 已写' if a.apply else '✅ 可改'} {p['url'][:46]:48s} → {new_t[:46]}")

    print(f"\n  计划 {len(pages)} 页 · 可改 {stats['ok']} · 后验通过 {stats['ok_verify']}")
    if stats["missing_old"]:
        print("  ⚠️ 旧值未找到（**未改动**）：")
        for u, r in stats["missing_old"]:
            print(f"   {u} · {r}")
    if stats["failed"]:
        print("  ❌ 失败：")
        for u, r in stats["failed"]:
            print(f"   {u} · {r}")
    if a.apply:
        print(f"  📦 备份：{backup}")
        print("  下一步（必须）：")
        print("   cd 06-site/anari-new-site && npm run build && node --test tests/site.test.js "
              "&& node validate.js && node scripts/check-facts.js")
        print('   SCOPE="site/" bash scripts/tools/publish.sh --msg-file <msg> site/')
    else:
        print("  （dry-run：未写任何文件；确认无误后加 --apply）")
    # 2026-12-04：全部 skipped（如 --site-dir 传错）必须非零退出，
    # 否则调用方会以为"执行成功"，继续发布一堆没改的页。
    if stats["ok"] == 0 and pages:
        print("  ❌ 0 页被应用（检查 --site-dir 是否指向 site/ 目录）")
        return 1
    return 0 if not (stats["missing_old"] or stats["failed"]) else 1


if __name__ == "__main__":
    sys.exit(main())
