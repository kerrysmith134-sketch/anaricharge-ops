#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rule_verification.py — 把「实验/判定的结论」写回 rules.json

## 为什么
runbook P4 要求：任何判定之后必须把「这次验证确认/推翻了哪条规则」写进 rules.json。
否则 ③（用真实数据验证）就只是「跑过一次」，不会改变下一次的行为——
规则永远停在「文档里这么写」，没人知道它**在实践中是否成立**。

## 用法
  # 记录一次验证（verdict=confirmed|refuted|inconclusive|tested）
  #   tested = 只被合成数据/自测覆盖，**不等于真实数据确认**
  python3 scripts/knowledge/rule_verification.py set <rule_id> \
      --verdict confirmed --evidence "reports/2026-12-28-verdict.md" \
      --note "主判 7 点击 ≥6，标题补丁有效"

  # 看哪些规则被验证过/没过
  python3 scripts/knowledge/rule_verification.py list

退出码：0 正常 / 2 规则 id 不存在
"""
import argparse, datetime as dt, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
P = os.path.join(WS, "knowledge/rules.json")
OK = ("confirmed", "refuted", "inconclusive", "tested")  # tested = 仅合成/自测覆盖，未经真实数据


def load():
    return json.load(open(P, encoding="utf-8"))


def save(d):
    d["updated_at"] = dt.datetime.now().isoformat(timespec="seconds")
    json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["set", "list"])
    ap.add_argument("rule_id", nargs="?")
    ap.add_argument("--verdict", choices=OK)
    ap.add_argument("--evidence", default="")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    d = load()
    rules = d["rules"]

    if a.cmd == "list":
        done = [r for r in rules if r.get("verification")]
        print(f"  规则 {len(rules)} 条 · 已验证 {len(done)} 条")
        for r in rules:
            v = r.get("verification")
            if v:
                print(f"   {r['id']:<34} {v.get('verdict'):<13} {str(v.get('note'))[:60]}")
            else:
                print(f"   {r['id']:<34} —（未验证）")
        return 0

    if not a.rule_id or not a.verdict:
        print("  ❌ set 需要 <rule_id> 与 --verdict"); return 2
    hit = [r for r in rules if r["id"] == a.rule_id]
    if not hit:
        print(f"  ❌ 规则不存在：{a.rule_id}"); return 2
    hit[0]["verification"] = {"verdict": a.verdict,
                              "evidence": a.evidence,
                              "note": a.note,
                              "at": dt.datetime.now().isoformat(timespec="seconds")}
    save(d)
    back = json.load(open(P, encoding="utf-8"))
    got = [r for r in back["rules"] if r["id"] == a.rule_id][0].get("verification") or {}
    # 回读校验：不靠打印 ✅
    assert got.get("verdict") == a.verdict, "回读不一致"
    print(f"  ✅ {a.rule_id} → {a.verdict}（回读校验通过）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
