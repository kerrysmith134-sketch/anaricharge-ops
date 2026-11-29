#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gl_log.py — deploy-guard 台账统一写入（2026-11-29）

## 为什么单独抽出来
之前 deploy-guard.sh 在三处内联写 JSON，字段不统一：
同步时记 `action=noop`，部署时记 `action=deploy/deploy_failed`，
**没有 `state` 与 `synced` 字段** → 看台账的人无法一眼判断「这次到底同步没同步」，
实际被误读成「落后 / noop」（2026-11-29 用户指出）。

现在统一为四种 state：
  synced               线上已同步（无需动作）
  synced_remote_ahead  线上已同步，但远端有未拉取提交（需 pull 后确认）
  deployed             检测到落后 → 自动部署 → 复核已同步
  deploy_failed        自动部署后仍不一致（需人处理）
  behind_not_deployed  --check 模式，只检测不部署

用法（由 deploy-guard.sh 调用，也可手工补写）：
  STATE=deployed SYNCED=true BEHIND=2 DETAIL="..." python3 scripts/tools/gl_log.py
"""
import datetime as dt, json, os

LOG = "/Users/kerrychu/anari-charge-website/08-execution/tech/deploy-guard.jsonl"
ALLOWED = {"synced", "synced_remote_ahead", "deployed", "deploy_failed", "behind_not_deployed"}


def main():
    state = os.environ.get("STATE", "").strip()
    if state not in ALLOWED:
        raise SystemExit(f"STATE 必须是 {sorted(ALLOWED)} 之一，收到: {state!r}")
    synced = os.environ.get("SYNCED", "").lower() in ("1", "true", "yes")
    try:
        behind = int(os.environ.get("BEHIND", "0") or 0)
    except ValueError:
        behind = 0
    rec = {
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "state": state,
        "synced": synced,
        "behind_remote": behind,
        "detail": (os.environ.get("DETAIL", "") or "").strip()[:300],
    }
    for extra in ("before", "after", "deploy_tail"):
        key = extra.upper()
        if os.environ.get(key):
            rec[extra] = os.environ[key].strip()[:300]
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"logged {state}")


if __name__ == "__main__":
    main()
