#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""signal.py — 验证窗口未到期时的「方向性读数」（不是判定）

## 为什么单独做
判定日 12-28 才到期。在那之前如果完全不看数据，就无法尽早发现"改坏了"；
但如果提前下结论，就是在编结果。所以本脚本只输出**方向**，并明确标注
"不是 verdict，不能当验证结论"。

## 口径
- 基线：knowledge/baselines/<date>.json 的 28 天窗口
- 当前：同长度滚动窗口（T+2）
- 比较用**日均**（窗口天数不同时必须换算），并给出样本量提示

用法：python3 scripts/knowledge/signal.py
"""
import datetime as dt, json, os, re, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site")
KB = os.path.join(WS, "knowledge")


def run(args, cwd=WS, timeout=300):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return f"<err {e}>"


def main():
    snaps = sorted(f for f in os.listdir(os.path.join(KB, "baselines")) if f.endswith(".json"))
    base = json.load(open(os.path.join(KB, "baselines", snaps[0]), encoding="utf-8"))
    m = re.search(r"\d{4}-\d{2}-\d{2}", run(["bash", "-lc", "TZ=America/Los_Angeles date +%Y-%m-%d"]))
    today = dt.date.fromisoformat(m.group(0)) if m else dt.date.today()
    end = today - dt.timedelta(days=2)
    start = end - dt.timedelta(days=27)
    out = os.path.join(WS, "08-execution/daily", f"gsc-signal-{end}.json")
    if not os.path.exists(out):
        run(["python3", "scripts/gsc_pull.py", "--start", str(start), "--end", str(end), "--out", out])
    try:
        cur = (json.load(open(out, encoding="utf-8")).get("page_totals") or {})
    except Exception:
        cur = {}

    b = base.get("gsc") or {}
    if not b.get("clicks") or not cur.get("clicks"):
        print("  ❌ 数据不足，无法出方向读数"); return 1
    bc = b["clicks"] / 28.0
    cc = cur["clicks"] / 28.0
    bi = b["impressions"] / 28.0
    ci = cur["impressions"] / 28.0
    print(f"  基线 {base['date']}（{b.get('window')}） → 当前 {start}~{end}\n")
    print(f"  点击/日 : {bc:.2f} → {cc:.2f}  ({(cc/bc-1)*100:+.1f}%)")
    print(f"  展示/日 : {bi:.1f} → {ci:.1f}  ({(ci/bi-1)*100:+.1f}%)")
    print(f"  位次    : {b.get('position')} → {cur.get('avg_position_weighted')}")
    print(f"  询盘/日 : {(base.get('inquiries') or 0)/30:.2f} → 需查 D1（本脚本不判定）")
    print("\n  ⚠️ 这是**方向读数**，不是验证结论。样本极小（日均点击个位数），")
    print("     单周波动可轻易产生 ±30%。判定请等 2026-12-28 跑 verify.py。")
    # 记录到报告
    rep = os.path.join(KB, "reports", "2026-12-early-signal.md")
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    open(rep, "w", encoding="utf-8").write(
        f"# 早期方向读数（非判定）· {today}\n\n"
        f"- 基线：{base['date']}（{b.get('window')}）：点击/日 {bc:.2f} · 展示/日 {bi:.1f} · 位次 {b.get('position')}\n"
        f"- 当前：{start}~{end}：点击/日 {cc:.2f} · 展示/日 {ci:.1f} · 位次 {cur.get('avg_position_weighted')}\n"
        f"- 点击变化 {(cc/bc-1)*100:+.1f}% · 展示变化 {(ci/bi-1)*100:+.1f}%\n\n"
        f"> 方向读数，不是验证结论。样本太小，判定等 2026-12-28。\n")
    print(f"\n  ✅ 已写 {os.path.relpath(rep, WS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
