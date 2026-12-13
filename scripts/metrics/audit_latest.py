#!/usr/bin/env python3
"""audit_latest.py — 唯一的"最新有效全量审计"选择器（2026-12-13 起）

背景：12-12 有两次**部分执行**的审计（inspected=1 / 10）落到了
`08-execution/tech/index-coverage-*.json`，被 north_star / team_board / gsc_alerts
当成"最新全量审计"，收录率一度显示 0.0% / 10.0%。

规则（写死）：
  - 只在 `08-execution/tech/` 顶层 glob（子目录 `invalid-audits/` 不参与）
  - `inspected >= MIN_INSPECTED`（默认 300）才算全量审计
  - 取 mtime 最新的一份；没有任何合格文件时返回 None

用法：
  from audit_latest import latest_valid_audit, audit_metrics
  path = latest_valid_audit()
  m = audit_metrics(path)   # {'inspected','indexed','indexed_pct','sitemap_urls','not_indexed'}
"""
import glob
import json
import os

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TECH = os.path.join(WS, "08-execution", "tech")
MIN_INSPECTED = 300


def _candidates():
    out = []
    for p in glob.glob(os.path.join(TECH, "index-coverage*.json")):
        if os.path.basename(os.path.dirname(p)) != "tech":
            continue
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        if int(d.get("inspected") or 0) >= MIN_INSPECTED:
            out.append((os.path.getmtime(p), p, d))
    return out


def latest_valid_audit(min_inspected=MIN_INSPECTED):
    cand = [c for c in _candidates() if int(c[2].get("inspected") or 0) >= min_inspected]
    if not cand:
        return None
    return max(cand, key=lambda c: c[0])[1]


def audit_metrics(path):
    if not path or not os.path.exists(path):
        return {}
    d = json.load(open(path, encoding="utf-8"))
    inspected = int(d.get("inspected") or 0)
    s = d.get("summary") or {}
    passed = int((d.get("verdict_dist") or {}).get("PASS")
                 or (s.get("by_verdict") or {}).get("PASS") or 0)
    return {
        "file": os.path.basename(path),
        "inspected": inspected,
        "indexed": passed,
        "indexed_pct": round(passed / inspected * 100, 1) if inspected else None,
        "sitemap_urls": d.get("sitemap_urls"),
        "not_indexed": d.get("coverage_dist") or (s.get("by_coverage") or None),
    }
