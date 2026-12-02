#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""submit_failure_buckets.py — 把 submit_failure 分成「前端校验拦截」与「服务端/链路故障」

## 为什么要分桶（知识卡 submit_failure_before_cro）
`submit_failure` 在 `invalid` 事件触发时就上报，**包含我们代码已经挽回的案例**
（inquiry-steps.js 会切回第一步并提示）。它计的是"被拦次数"，不是"流失"。
而服务端拒绝/超时发生在站外回跳，浏览器不可观测 → 只能从 D1 的事件字段间接判断。

## 分桶规则
- `detail` 是字段名（project_type / email / message…）→ **前端校验拦截**
- `detail` 为空且同一时刻有 submit_attempt → 可疑（可能是链路）
- 其余（含 detail=server / network / timeout 等）→ **服务端/链路**

## 用法
  python3 scripts/metrics/submit_failure_buckets.py
  python3 scripts/metrics/submit_failure_buckets.py --days 30
"""
import argparse, datetime as dt, json, os, subprocess, sys

WS = "/Users/kerrychu/anari-charge-website"
CLIENT_FIELDS = {"project_type", "email", "message", "name", "country", "company", "consent"}


def d1(sql):
    r = subprocess.run(["python3", "scripts/metrics/d1_query.py", "sql", sql],
                       cwd=WS, capture_output=True, text=True, timeout=300)
    out = r.stdout.strip().splitlines()
    rows = []
    for line in out:
        line = line.strip()
        if line.startswith("{"):
            try:
                rows.append(json.loads(line))
            except Exception:  # noqa: BLE001
                pass
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    since = (dt.datetime.utcnow() - dt.timedelta(days=a.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = d1(f"SELECT created_at, name, detail FROM site_events "
              f"WHERE name IN ('submit_failure','submit_attempt','generate_lead') "
              f"AND created_at >= '{since}' ORDER BY created_at")
    fails = [r for r in rows if r.get("name") == "submit_failure"]
    att = [r for r in rows if r.get("name") == "submit_attempt"]
    leads = [r for r in rows if r.get("name") == "generate_lead"]
    client = [f for f in fails if (f.get("detail") or "") in CLIENT_FIELDS]
    server = [f for f in fails if f not in client and (f.get("detail") or "")]
    empty = [f for f in fails if not (f.get("detail") or "")]
    print(f"  区间：近 {a.days} 天（{since} 起）· D1 site_events")
    print(f"  submit_attempt {len(att)} · generate_lead {len(leads)} · submit_failure {len(fails)}")
    print(f"\n  分桶：")
    print(f"   前端校验拦截（detail=字段名）：{len(client)}")
    for f in client[:6]:
        print(f"      {f['created_at'][:19]} · detail={f['detail']}")
    print(f"   服务端/链路（detail 非字段名）：{len(server)}")
    for f in server[:6]:
        print(f"      {f['created_at'][:19]} · detail={f['detail']}")
    print(f"   空 detail（无法判定）：{len(empty)}")
    for f in empty[:6]:
        print(f"      {f['created_at'][:19]} · detail=（空）")
    print("\n  判读：")
    if server:
        print("   ⚠️ 存在服务端/链路失败 → 先修链路再做 CRO（卡 submit_failure_before_cro）")
    else:
        print("   ✅ 未发现服务端失败 → 无需排链路修复；前端拦截次数只说明「被拦」，不代表流失")
    if fails and not att:
        print("   ⚠️ 有失败但零 attempt：可能是脚本/埋点问题，需人工核对")
    print(f"\n  ⚠️ 注意：D1 事件表与 GA4 计数不一致（2026-12-02 实测 D1 2 行 vs GA4 6 次）")
    print("     → 事件计数以 GA4 为准，D1 只作证据定位")
    return 0


if __name__ == "__main__":
    sys.exit(main())
