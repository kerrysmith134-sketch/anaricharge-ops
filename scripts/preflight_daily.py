#!/usr/bin/env python3
"""preflight_daily.py — 每日自动档位的「起飞前检查」。

## 为什么需要
2026-11-08 是这套系统第一个真正的无人值守日（6 个每日档位首跑）。
档位失败最怕的不是报错，而是**静默失败**：脚本跑完但没产出，第二天才发现。
所以把每个档位的**关键路径先手动跑一遍**，能跑的现在就跑，不能跑的就检查输入是否就绪。

## 检查项（对应档位）
| 档位 | 关键路径 |
|---|---|
| 08:53 看板刷新 R6 | GSC API 拉数（含 GA4） |
| 15:41 社区 R5 | Quora 搜索（浏览器） |
| 16:30 社媒 P6 | 内容源页面存在 |
| 21:30 每日总结 | north-star JSON 可生成 + 队列可读 |
| 22:17 表单监控 R6 | D1 计数 + Worker 健康 + 三语询盘页 200 |

## 用法
  python3 scripts/preflight_daily.py            # 全部
  python3 scripts/preflight_daily.py --no-browser   # 跳过浏览器项
退出码：有阻塞（FAIL）返回 1；只有警告返回 0。
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from zoneinfo import ZoneInfo

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_WS_ENV = "ANARICHARGE_SITE_WORKSPACE"


def site_workspace_from_env(environ=None):
    environ = os.environ if environ is None else environ
    value = (environ.get(SITE_WS_ENV) or "").strip()
    return os.path.abspath(os.path.expanduser(value)) if value else None


UA = {"User-Agent": "AnariGrowthOps-Preflight/1.0"}


def sh(cmd, timeout=180, env=None):
    r = subprocess.run(cmd, shell=True, cwd=WS, env=env, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def http(url, timeout=25, method="GET"):
    try:
        req = urllib.request.Request(url, headers=UA, method=method)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:  # noqa: BLE001
        return 0


def worker_public_health_state(status):
    """Classify unauthenticated probe results without treating auth as health."""
    if status == 200:
        return "healthy"
    if status in (401, 403):
        return "unverified"
    return "unhealthy"


def gsc_preflight_window(now=None, property_tz="America/Los_Angeles"):
    """Return seven complete GSC days ending three days before property-local today."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=dt.timezone.utc)
    property_today = now.astimezone(ZoneInfo(property_tz)).date()
    end_date = property_today - dt.timedelta(days=3)
    return end_date - dt.timedelta(days=6), end_date


def gsc_result_is_healthy(return_code, payload):
    """Reject stale, auth-failed, and partial GSC outputs as a successful preflight."""
    return (return_code == 0 and isinstance(payload, dict)
            and payload.get("auth") == "ok" and not payload.get("gsc_error"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    rows = []

    def add(name, ok, detail, blocking=True):
        rows.append({"name": name, "ok": ok, "detail": detail,
                     "blocking": blocking})

    # 1) 看板刷新：按 GSC 属性时区取 T-3，避免跨 UTC/属性时区日期边界错位。
    start_date, end_date = gsc_preflight_window()
    fd, gsc_out = tempfile.mkstemp(prefix="preflight-gsc-", suffix=".json")
    os.close(fd)
    gsc_cmd = ("python3 scripts/gsc_pull.py --start %s --end %s --out %s"
               % (start_date.isoformat(), end_date.isoformat(), gsc_out))
    code, out = sh(gsc_cmd, timeout=240)
    payload = None
    try:
        with open(gsc_out, encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, ValueError):
        pass
    ok = gsc_result_is_healthy(code, payload)
    tail = [l for l in out.splitlines() if l.strip()][-1][:70] if out.strip() else ""
    if not ok and isinstance(payload, dict):
        tail = str(payload.get("gsc_error") or payload.get("auth") or tail)[:70]
    add("08:53 看板刷新 · GSC API", ok, tail or "无有效 GSC 结果")
    try:
        os.unlink(gsc_out)
    except OSError:
        pass

    # 2) 每日总结：north-star 可生成
    code, out = sh("python3 scripts/metrics/north_star.py", timeout=240)
    today = subprocess.run("date +%Y-%m-%d", shell=True, capture_output=True, text=True).stdout.strip()
    path = os.path.join(WS, "08-execution", "dashboard", "north-star-%s.json" % today)
    ok = code == 0 and os.path.exists(path)
    gap = ""
    if ok:
        try:
            d = json.load(open(path, encoding="utf-8"))
            gap = "gap.rows=%d behind=%d" % (len(d.get("gap", {}).get("rows") or []),
                                             len(d.get("gap", {}).get("behind") or []))
        except Exception:  # noqa: BLE001
            gap = "JSON 解析失败"
    add("21:30 每日总结 · north-star", ok, gap or path)

    # 3) 队列可读
    code, out = sh("python3 scripts/community/approval.py status", timeout=60)
    add("21:30 每日总结 · 审批队列", code == 0, (out.strip().splitlines() or [""])[-1][:60])

    # 4) 表单监控：D1 + Worker + 三语页面
    site_ws = site_workspace_from_env()
    if site_ws and os.path.isdir(site_ws):
        d1_env = os.environ.copy()
        d1_env[SITE_WS_ENV] = site_ws
        code, out = sh("python3 scripts/metrics/d1_query.py counts", timeout=120, env=d1_env)
        add("22:17 表单监控 · D1 计数", code == 0,
            (out.strip().splitlines() or [""])[-1][:60])
    else:
        add("22:17 表单监控 · D1 计数", False,
            "未配置有效的 ANARICHARGE_SITE_WORKSPACE；D1 状态未验证", blocking=False)
    wh = http("https://api.anaricharge.com/health")
    # An unauthenticated 403 proves only that access is restricted, not that the
    # Worker is healthy. Auth responses are unverified/non-blocking until an
    # authenticated probe exists; network and server failures remain blocking.
    worker_state = worker_public_health_state(wh)
    worker_detail = {
        "healthy": "HTTP 200（公开健康探测通过）",
        "unverified": "HTTP %s（鉴权响应，健康状态未知）" % wh,
        "unhealthy": "HTTP %s（公开探测失败）" % wh,
    }[worker_state]
    add("22:17 表单监控 · Worker", worker_state == "healthy", worker_detail,
        blocking=worker_state == "unhealthy")
    bad = [u for u in ("/inquiry", "/ru/inquiry", "/es/inquiry")
           if http("https://www.anaricharge.com" + u) != 200]
    add("22:17 表单监控 · 三语询盘页", not bad, "全部 200" if not bad else "异常: " + ", ".join(bad))

    # 5) 社媒内容源
    base = (os.path.join(site_ws, "06-site", "anari-new-site", "site") if site_ws else "")
    if base and os.path.isdir(base):
        counts = {}
        for d in ("blog", "cases", "data"):
            p = os.path.join(base, d)
            counts[d] = len([f for f in os.listdir(p) if f.endswith(".html")]) if os.path.isdir(p) else 0
        add("16:30 社媒 P6 · 内容源", sum(counts.values()) >= 30,
            "blog %d / cases %d / data %d" % (counts["blog"], counts["cases"], counts["data"]))
    else:
        add("16:30 社媒 P6 · 内容源", False,
            "网站工作区未配置或目录不存在；内容源状态未验证", blocking=False)

    # 6) 社区档位：浏览器搜索（可选）
    if a.no_browser:
        add("15:41 社区 R5 · Quora 搜索", True, "已跳过（--no-browser）", blocking=False)
    else:
        code, out = sh("python3 scripts/browser/ops.py quora-search "
                       "\"ev charging station franchise\" --limit 3", timeout=240)
        ok = code == 0 and '"url"' in out
        add("15:41 社区 R5 · Quora 搜索", ok, "返回结果" if ok else out[-70:])
        sh("python3 scripts/browser/wb.py hygiene", timeout=60)

    # 输出
    print("=" * 78)
    print("每日档位起飞前检查")
    print("=" * 78)
    fails = 0
    for r in rows:
        icon = "✅" if r["ok"] else ("❌" if r["blocking"] else "⚠️")
        print(f"  {icon} {r['name']:34s} {r['detail']}")
        if not r["ok"] and r["blocking"]:
            fails += 1
    print("=" * 78)
    print(("✅ 全部就绪，明天可以无人值守运行" if fails == 0
           else "❌ %d 项阻塞，需先修" % fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
