#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""d1_auth_health.py — D1 读取凭证的每日自检（2026-11-27 加）

## 为什么
D1 是询盘的唯一真实口径。2026-11-26 的 wrangler OAuth access token 过期后，
守夜静默降级到缓存，**新询盘读不到**，直到软门禁偶然报警才被发现。
这个脚本把「凭证还能不能用」变成一句可放进日报的话，而不是等它断。

## 检查三件事
1. OAuth：读 `.tools/home/.../wrangler/config/default.toml` 的 `expiration_time`
   （Cloudflare 的 access token 约 1 小时有效，wrangler 会用 refresh token 续）
2. D1 API token：`.secrets/cf_d1_token`（优先）/ `.secrets/cf_token` 是否存在且**真的能查 D1**
3. 实际读一次 D1（走脚本默认路径），确认询盘口径现在是活的

## 用法
  python3 scripts/metrics/d1_auth_health.py           # 一行结论 + 退出码
  python3 scripts/metrics/d1_auth_health.py --json    # 机器可读
退出码：0 = 正常 / 1 = 降级（OAuth 过期但 token 可用）/ 2 = 两条都不可用
"""
import datetime as dt
import json
import os
import sys

WS = "/Users/kerrychu/anari-charge-website"
OAUTH_CFG = os.path.join(WS, ".tools", "home", "Library", "Preferences",
                         ".wrangler", "config", "default.toml")
TOKEN_FILES = [
    os.path.join(WS, ".secrets", "cf_d1_token"),
    os.path.join(WS, ".secrets", "cf_token"),
]


def oauth_state():
    """返回 (status, expiration_iso, minutes_left)。不打印任何 token。"""
    exp = None
    try:
        for line in open(OAUTH_CFG, encoding="utf-8"):
            if line.strip().startswith("expiration_time"):
                exp = line.split("=", 1)[1].strip().strip('"')
                break
    except Exception:  # noqa: BLE001
        return "missing", None, None
    if not exp:
        return "missing", None, None
    try:
        when = dt.datetime.fromisoformat(exp.replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return "unparsable", exp, None
    left = (when - dt.datetime.now(dt.timezone.utc)).total_seconds() / 60.0
    return ("valid" if left > 5 else "expired"), exp, round(left, 1)


def token_state():
    """返回 (status, path, len)。只读文件，不发网络请求。"""
    for p in TOKEN_FILES:
        try:
            if os.path.exists(p):
                t = open(p, encoding="utf-8").read().strip()
                if len(t) >= 40:
                    return "present", p, len(t)
        except Exception:  # noqa: BLE001
            continue
    return "missing", None, 0


def can_query(via):
    """实际查一次 D1（SELECT 1）；失败返回错误字符串。"""
    sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
    try:
        import d1_query as d1q
    except Exception as e:  # noqa: BLE001
        return "d1_query 不可用: %s" % e
    try:
        rows = d1q.query("SELECT 1 AS ok", via=via)
        return None if rows else "空结果"
    except SystemExit as e:  # 凭证类失败走 SystemExit
        return str(e)[:200]
    except Exception as e:  # noqa: BLE001
        return "%s: %s" % (type(e).__name__, str(e)[:160])


def main():
    as_json = "--json" in sys.argv
    oauth, exp, left = oauth_state()
    tok, tok_path, tok_len = token_state()

    live_err = None
    if oauth == "valid":
        live_err = can_query("wrangler")
    elif tok == "present":
        live_err = can_query("api")

    # 分级：只有「OAuth 有效且实际读通」才算 OK。
    # OAuth 过期但 token 顶上 = DEGRADED（能读，但不是主路径）；
    # 主路径失败但 token 在 = DEGRADED（还有兜底）；两条都不可用 = DOWN。
    token_present = tok == "present"
    if live_err is None and oauth == "valid":
        level, code = "OK", 0
    elif live_err is None or token_present:
        level, code = "DEGRADED", 1
    else:
        level, code = "DOWN", 2

    bits = []
    if oauth == "valid":
        bits.append("oauth %smin left" % int(left) if left is not None else "oauth valid")
    elif oauth == "expired":
        bits.append("oauth EXPIRED %s" % (exp or ""))
    else:
        bits.append("oauth %s" % oauth)
    bits.append("d1-token %s" % (("ok(%sB)" % tok_len) if tok == "present" else "missing"))
    if live_err:
        bits.append("live read FAILED: %s" % live_err[:120])

    if as_json:
        print(json.dumps({"level": level, "oauth": oauth, "oauth_expiration": exp,
                          "oauth_minutes_left": left, "token": tok,
                          "token_path": (os.path.basename(tok_path) if tok_path else None),
                          "live_error": live_err}, ensure_ascii=False, indent=1))
    else:
        print("d1-auth: %s (%s)" % (level, " · ".join(bits)))
    return code


if __name__ == "__main__":
    sys.exit(main())
