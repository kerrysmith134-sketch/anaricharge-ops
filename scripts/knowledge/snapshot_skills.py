#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""snapshot_skills.py — 把 .agents/skills/*/SKILL.md 快照进 ops 仓库（可回滚、可 diff）

## 为什么（2026-12-06 发现）
本仓 `.gitignore` 排除了 `.agents/`，而 **21 个技能文件是这套机制的产出物之一**——
它们只在磁盘上，没有版本历史。改坏了无法回滚，也无法看"上个月技能长什么样"。

## 做法
- 只快照 SKILL.md（不含资源文件），保留相对路径
- 同时写 `INDEX.json`：每个技能的 sha256 + 字节数 + 快照时间
- 月度循环里跑一次（`monthly_due.py` 会提示），也可手动
- **不删除历史快照**；同一天重复跑会覆盖当天目录

用法：
  python3 scripts/knowledge/snapshot_skills.py            # 写到 knowledge/snapshots/skills/<今天>/
  python3 scripts/knowledge/snapshot_skills.py --check    # 只比对：与最近快照相比哪些变了
"""
import argparse, datetime as dt, hashlib, json, os, shutil, sys

WS = "/Users/kerrychu/anari-charge-website"
SRC = os.path.join(WS, ".agents/skills")
DEST_ROOT = os.path.join(WS, "knowledge/snapshots/skills")


def files():
    out = []
    for name in sorted(os.listdir(SRC)):
        p = os.path.join(SRC, name, "SKILL.md")
        if os.path.isfile(p):
            out.append((name, p))
    return out


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def latest_snapshot():
    if not os.path.isdir(DEST_ROOT):
        return None
    snaps = sorted(d for d in os.listdir(DEST_ROOT) if d[:4].isdigit())
    return os.path.join(DEST_ROOT, snaps[-1]) if snaps else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    cur = {n: {"sha": sha(p), "bytes": os.path.getsize(p)} for n, p in files()}
    print(f"  当前技能文件 {len(cur)} 个")

    snap = latest_snapshot()
    if snap:
        idx = os.path.join(snap, "INDEX.json")
        if os.path.exists(idx):
            old = json.load(open(idx, encoding="utf-8")).get("skills", {})
            changed = [n for n in cur if n in old and old[n]["sha"] != cur[n]["sha"]]
            added = [n for n in cur if n not in old]
            removed = [n for n in old if n not in cur]
            same = len(cur) - len(changed) - len(added)
            print(f"  与最近快照 {os.path.basename(snap)} 相比：变动 {len(changed)} · 新增 {len(added)} · "
                  f"删除 {len(removed)} · 未变 {same}")
            for n in changed[:8]:
                print(f"     ~ {n}")
            for n in added[:5]:
                print(f"     + {n}")
            for n in removed[:5]:
                print(f"     - {n}")
        else:
            print("  最近快照缺 INDEX.json")
    else:
        print("  尚无历史快照")

    if a.check:
        return 0

    day = dt.date.today().isoformat()
    dest = os.path.join(DEST_ROOT, day)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest, exist_ok=True)
    for n, p in files():
        d = os.path.join(dest, n)
        os.makedirs(d, exist_ok=True)
        shutil.copy2(p, os.path.join(d, "SKILL.md"))
        # 2026-12-06：SKILL.md 里会引用 references/*.md；只快照 SKILL.md 会导致
        # 「快照里的相对链接失效」（实测 12 处）。references 合计仅 ~870KB/33 技能 → 一并复制。
        ref = os.path.join(os.path.dirname(p), "references")
        if os.path.isdir(ref):
            shutil.copytree(ref, os.path.join(d, "references"), dirs_exist_ok=True)
    json.dump({"snapshot_at": dt.datetime.now().isoformat(timespec="seconds"),
               "count": len(cur), "skills": cur},
              open(os.path.join(dest, "INDEX.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    # 回读校验：每个文件都能在快照里找到且字节数一致
    bad = [n for n in cur if not os.path.exists(os.path.join(dest, n, "SKILL.md"))
           or os.path.getsize(os.path.join(dest, n, "SKILL.md")) != cur[n]["bytes"]]
    if bad:
        print(f"  ❌ 回读不一致：{bad[:5]}"); return 1
    print(f"  ✅ 快照已写 {dest}（{len(cur)} 个文件，回读校验通过）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
