#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only D1 credential and live SELECT 1 health check.

No token values are printed. Workspace may be supplied with --workspace or
ANARICHARGE_SITE_WORKSPACE; the legacy Mac path remains a compatibility default.
"""
import argparse
import datetime as dt
import json
import os
import sys

DEFAULT_WS = os.path.abspath(os.environ.get("ANARICHARGE_SITE_WORKSPACE", "/Users/kerrychu/anari-charge-website"))
WS = DEFAULT_WS
OAUTH_CFG = ""
TOKEN_FILES = []


def configure_workspace(path):
    global WS, OAUTH_CFG, TOKEN_FILES
    WS = os.path.abspath(os.path.expanduser(path))
    os.environ["ANARICHARGE_SITE_WORKSPACE"] = WS
    OAUTH_CFG = os.path.join(WS, ".tools", "home", "Library", "Preferences",
                             ".wrangler", "config", "default.toml")
    TOKEN_FILES = [
        os.path.join(WS, ".secrets", "cf_d1_token"),
        os.path.join(WS, ".secrets", "cf_token"),
    ]


configure_workspace(DEFAULT_WS)


def oauth_state():
    """Return (status, expiration_iso, minutes_left), never token material."""
    exp = None
    try:
        with open(OAUTH_CFG, encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith("expiration_time"):
                    exp = line.split("=", 1)[1].strip().strip('"')
                    break
    except OSError:
        return "missing", None, None
    if not exp:
        return "missing", None, None
    try:
        when = dt.datetime.fromisoformat(exp.replace("Z", "+00:00"))
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
        left = (when - dt.datetime.now(dt.timezone.utc)).total_seconds() / 60.0
    except (TypeError, ValueError):
        return "unparsable", None, None
    return ("valid" if left > 5 else "expired"), exp, round(left, 1)


def token_state():
    """Return token presence metadata only; never return or print token contents."""
    for path in TOKEN_FILES:
        try:
            with open(path, encoding="utf-8") as f:
                value = f.read().strip()
            if len(value) >= 40:
                return "present", path, len(value)
        except OSError:
            continue
    return "missing", None, 0


def can_query(via):
    """Run an actual read-only SELECT 1 through the sibling d1_query module."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    try:
        import d1_query as d1q
    except Exception as exc:  # noqa: BLE001
        return "d1_query unavailable: %s" % type(exc).__name__
    try:
        rows = d1q.query("SELECT 1 AS ok", via=via)
        return None if rows and rows[0].get("ok") == 1 else "SELECT 1 returned no confirmed row"
    except SystemExit:
        return "D1 query exited non-zero"
    except Exception as exc:  # noqa: BLE001
        return "%s" % type(exc).__name__


def classify_health(oauth, live_error):
    if live_error is None and oauth == "valid":
        return "OK", 0
    if live_error is None:
        return "DEGRADED", 1
    return "DOWN", 2


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only Cloudflare D1 live health check.")
    parser.add_argument("--workspace", default=DEFAULT_WS,
                        help="website checkout containing .tools/.secrets; defaults to ANARICHARGE_SITE_WORKSPACE")
    parser.add_argument("--json", action="store_true", help="emit machine-readable status without token material")
    args = parser.parse_args(argv)
    configure_workspace(args.workspace)
    oauth, expiration, minutes_left = oauth_state()
    token_status, token_path, token_length = token_state()

    if oauth == "valid":
        live_error = can_query("wrangler")
    elif token_status == "present":
        live_error = can_query("api")
    else:
        live_error = "no usable D1 credential found"

    level, code = classify_health(oauth, live_error)
    if args.json:
        print(json.dumps({
            "level": level,
            "oauth": oauth,
            "oauth_expiration": expiration,
            "oauth_minutes_left": minutes_left,
            "token": token_status,
            "token_path": os.path.basename(token_path) if token_path else None,
            "token_length": token_length,
            "live_read_ok": live_error is None,
            "live_error_type": live_error,
        }, ensure_ascii=False, indent=2))
    else:
        print("d1-auth: %s · oauth=%s · d1-token=%s · live-read=%s" %
              (level, oauth, token_status, "ok" if live_error is None else "failed"))
    return code


if __name__ == "__main__":
    sys.exit(main())
