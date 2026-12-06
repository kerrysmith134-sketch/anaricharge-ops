#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""experiments_registry.py — 实验登记表的校验与一览

## 为什么
到 2026-12-06 已经有 4 个实验（12-13 队列、第二批 CTR、GEO 内链、GEO 引用地图），
它们的预注册/阈值/窗口/判定日散在 4 份 md 里。**没有一个地方能一眼看出"哪个实验还缺什么"**。

## 做什么
- 校验每条实验的必填字段与前置文件存在性
- 打印一览表（含窗口、判定日、状态）
- `--due`：只列 14 天内要执行/判定的

用法：python3 scripts/knowledge/experiments_registry.py [--due]
退出码：0 合法 / 1 有问题
"""
import argparse, datetime as dt, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
REG = os.path.join(WS, "knowledge/experiments/registry.json")
REQ = ("id", "kind", "metric", "status", "status_note")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--due", action="store_true", help="只列 14 天内要执行/判定的")
    a = ap.parse_args()

    reg = json.load(open(REG, encoding="utf-8"))
    exps = reg.get("experiments") or []
    bad = []
    for e in exps:
        miss = [k for k in REQ if k not in e]
        if miss:
            bad.append((e.get("id", "?"), f"缺字段 {miss}"))
        for k in ("prereg", "judge_rules"):
            p = e.get(k)
            if p and not os.path.exists(os.path.join(WS, p)):
                bad.append((e.get("id", "?"), f"{k} 文件不存在：{p}"))
    # 2026-12-06：有明确判定日的实验，必须登记判定工具与判定卡（防"判定当天临时手算"）
    for e in exps:
        jd = e.get("judge_on")
        if isinstance(jd, str) and jd[:4].isdigit() and e.get("status") in ("ready", "planned", "running"):
            for k in ("judge_tool", "judge_card"):
                v = e.get(k)
                if not v:
                    bad.append((e.get("id", "?"), f"有判定日 {jd} 但缺 {k}"))
                elif not os.path.exists(os.path.join(WS, v)):
                    bad.append((e.get("id", "?"), f"{k} 文件不存在：{v}"))

    print(f"  实验 {len(exps)} 个 · 问题 {len(bad)} 处")
    for i, why in bad:
        print(f"   ✗ {i}: {why}")

    print(f"\n  {'id':<26} {'状态':<8} {'窗口':<24} {'执行':<12} {'判定':<12}")
    for e in exps:
        w = e.get("window") or {}
        win = f"{w.get('start','?')}~{w.get('end','?')}"
        print(f"  {e['id']:<26} {e['status']:<8} {win[:23]:<24} "
              f"{str(e.get('execute_on','?'))[:11]:<12} {str(e.get('judge_on','?'))[:11]:<12}")

    if a.due:
        today = dt.date.today()
        soon = []
        for e in exps:
            for k in ("execute_on", "judge_on"):
                v = e.get(k)
                try:
                    d = dt.date.fromisoformat(v)
                except Exception:  # noqa: BLE001
                    continue
                delta = (d - today).days
                if -3 <= delta <= 14:
                    soon.append((delta, e["id"], k, v))
        soon.sort()
        print("\n  14 天内：")
        if not soon:
            print("   （无）")
        for delta, i, k, v in soon:
            print(f"   {delta:>+3}d  {i:<26} {k:<9} {v}")

    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
