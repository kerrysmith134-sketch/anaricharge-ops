#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""email_domain_check.py — 只查 DNS MX 的「必然退信」筛查（不连 SMTP、不发信）

## 为什么（卡 hygiene_checks_not_deliverability）
list_hygiene 只查格式/去重/抑制，查不出「域名根本没有邮件服务器」这类必然退信。
实测 20% 退信 → 需要一层 DNS 级筛查。

## 边界（必须说清）
- 只做 **MX 记录存在性**：无 MX 的域 = 必然退信（能抓一类）
- **不能**判断"地址不存在"（很多域有 MX 但账户已删）→ 那需要 SMTP 探活或验证服务
- 不连接任何邮件服务器，不触发探针，不暴露我们的 IP 声誉

## 用法
  python3 scripts/outbound/email_domain_check.py            # 先用 list_hygiene 的 56 地址
  python3 scripts/outbound/email_domain_check.py --json
"""
import argparse, json, os, subprocess, sys
from collections import defaultdict

WS = "/Users/kerrychu/anari-charge-website"
OUT = os.path.join(WS, "ops/email-domain-check.json")
FILES = [
    ("prospect-pool", os.path.join(WS, "08-execution", "marketing-outbound", "prospect-pool.jsonl")),
    ("leads-ready", os.path.join(WS, "08-execution", "marketing-outbound", "leads-ready-20261107.json")),
]


def emails():
    out = []
    for label, path in FILES:
        if not os.path.exists(path):
            continue
        raw = open(path, encoding="utf-8").read()
        # jsonl 或 json 都尝试
        recs = []
        try:
            recs = [json.loads(l) for l in raw.splitlines() if l.strip()]
        except Exception:  # noqa: BLE001
            try:
                d = json.loads(raw)
                recs = d if isinstance(d, list) else d.get("records") or []
            except Exception:  # noqa: BLE001
                recs = []
        for r in recs:
            if not isinstance(r, dict):
                continue
            for k in ("email", "EMAIL", "Email", "contact_email"):
                v = r.get(k)
                if isinstance(v, str) and "@" in v:
                    out.append((label, v.strip().lower()))
                    break

    # 2026-12-02 补：同时把 list_hygiene 已扫到的地址并进来（它是 56 个地址的权威来源）
    hyg = os.path.join(WS, "ops/list-hygiene.json")
    if os.path.exists(hyg):
        try:
            h = json.load(open(hyg, encoding="utf-8"))
            for k in ("duplicates", "stale", "suppressed_but_active"):
                for r in h.get(k) or []:
                    e = (r or {}).get("email")
                    if isinstance(e, str) and "@" in e:
                        out.append(("list-hygiene/" + k, e.strip().lower()))
        except Exception:  # noqa: BLE001
            pass
    return out


def has_mx(domain):
    try:
        r = subprocess.run(["dig", "+short", "MX", domain], capture_output=True, text=True, timeout=10)
        return bool(r.stdout.strip())
    except Exception:  # noqa: BLE001
        return None          # 未知（DNS 失败）


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    pairs = emails()
    if not pairs:
        print("  没找到可检查的邮箱（检查 FILES 路径）")
        return 0
    by_dom = defaultdict(list)
    for label, e in pairs:
        by_dom[e.split("@", 1)[1]].append((label, e))
    print(f"  邮箱 {len(pairs)} 个 · 域名 {len(by_dom)} 个 · 仅查 MX（不连 SMTP）")
    no_mx, unknown = [], []
    for dom in sorted(by_dom):
        ok = has_mx(dom)
        if ok is False:
            no_mx.append((dom, len(by_dom[dom])))
        elif ok is None:
            unknown.append(dom)
    result = {"emails": len(pairs), "domains": len(by_dom),
              "no_mx": no_mx, "unknown": unknown}
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        if no_mx:
            print(f"\n  ❌ 无 MX（必然退信）域名 {len(no_mx)} 个，涉及地址 {sum(n for _, n in no_mx)}：")
            for d, n in no_mx:
                print(f"   {d}（{n} 个地址）")
        else:
            print("  ✅ 没有「无 MX」的域名")
        if unknown:
            print(f"  ⚠️ DNS 查询失败 {len(unknown)} 个域名（需重试）：{unknown[:5]}")
        print("\n  边界：有 MX 不代表地址存在；账户级验证需 SMTP 探活或第三方服务。")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  已写 {os.path.relpath(OUT, WS)}")
    return 1 if no_mx else 0


if __name__ == "__main__":
    sys.exit(main())
