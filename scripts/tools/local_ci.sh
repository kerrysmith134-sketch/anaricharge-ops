#!/usr/bin/env bash
# local_ci.sh — 本地 CI（GitHub Actions 被 billing 阻塞时的替代门禁）
#
# 背景（2026-12-15）：GitHub Actions 在 Private 站点仓因 account payments/spending limit
# 直接被拒（annotation: "The job was not started because recent account payments have failed..."），
# runner 空、steps=0。用户明确：**不充值，用本地 CI 替代**。
#
# 本脚本 = GitHub workflows 的本地等价物：
#   站点仓: .github/workflows/site-gates.yml 的 7 步 + 执行位 + lint
#           (= scripts/tools/verify-gates.sh，它已覆盖并更多)
#           + tests/lead-capture-worker.test.js（若存在，PR #59 起）
#   运营仓: .github/workflows/ops-seo-tests.yml 的 unittest
#           + .github/workflows/brevo-crm-regression.yml 的测试脚本
#
# 用法:
#   bash scripts/tools/local_ci.sh              # 两仓都跑
#   bash scripts/tools/local_ci.sh --site-only
#   bash scripts/tools/local_ci.sh --ops-only
#   SITE_DIR=/path/to/worktree bash scripts/tools/local_ci.sh --site-only   # 验 PR worktree
# 退出码: 0 全绿 / 1 有失败
# 报告: 08-execution/tech/local-ci/<timestamp>.md
set -u
OPS="$(cd "$(dirname "$0")/../.." && pwd)"
SITE="${SITE_DIR:-$OPS/06-site/anari-new-site}"
OUT="$OPS/08-execution/tech/local-ci"
MODE="all"
[ "${1:-}" = "--site-only" ] && MODE=site
[ "${1:-}" = "--ops-only" ] && MODE=ops
mkdir -p "$OUT"
STAMP="$(date +%Y%m%d-%H%M%S)"
REPORT="$OUT/$STAMP.md"
fail=0
{
  echo "# 本地 CI · $STAMP"
  echo
  echo "- ops HEAD: \`$(git -C "$OPS" rev-parse --short HEAD 2>/dev/null || echo n/a)\` · dirty $(git -C "$OPS" status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
  echo "- site HEAD: \`$(git -C "$SITE" rev-parse --short HEAD 2>/dev/null || echo n/a)\` · dirty $(git -C "$SITE" status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
  echo
  echo "| 门禁 | 结果 | 末行 |"
  echo "|---|---|---|"
} > "$REPORT"

run() { # name, tail_n, cmd...
  local name="$1"; local tailn="$2"; shift 2
  local out rc tail_line
  out="$("$@" 2>&1)"; rc=$?
  tail_line="$(printf '%s' "$out" | tail -1 | cut -c1-150)"
  if [ "$rc" -eq 0 ]; then
    echo "| $name | ✅ pass | \`$tail_line\` |" >> "$REPORT"
  else
    echo "| $name | ❌ FAIL (exit $rc) | \`$tail_line\` |" >> "$REPORT"
    fail=1
  fi
  printf '\n### %s (exit %s)\n```\n%s\n```\n' "$name" "$rc" "$(printf '%s' "$out" | tail -"$tailn")" >> "$REPORT"
  printf '  %-46s %s\n' "$name" "$( [ "$rc" -eq 0 ] && echo pass || echo FAIL )"
}

if [ "$MODE" != "site" ]; then
  cd "$OPS"
  # 2026-12-15：compileall 会往 ~/Library/Caches 写 pyc —— 沙箱下 PermissionError。改 py_compile（写工作区内 __pycache__）
  export PYTHONPYCACHEPREFIX="$(mktemp -d)"   # 不然 macOS python 写 ~/Library/Caches 被沙箱拒
  run "ops: py_compile" 4 python3 -m py_compile \
    scripts/preflight_daily.py \
    scripts/gsc_pull.py \
    scripts/metrics/growth_trend.py \
    scripts/ops/workflow_run.py \
    scripts/metrics/brevo_crm.py \
    scripts/metrics/lead_lifecycle.py \
    scripts/metrics/mission_contract.py \
    scripts/knowledge/gsc_page_queries.py \
    scripts/knowledge/attribution_ledger.py \
    scripts/metrics/keyword_commercial_bridge.py \
    scripts/metrics/response_evidence.py \
    scripts/metrics/lead_response_sla.py \
    scripts/metrics/lead_chain_audit.py
  run "ops: unittest (growth/workflow/brevo/lead/mission)" 12 \
    python3 -m unittest scripts.metrics.test_growth_trend scripts.ops.test_workflow_run scripts.metrics.test_brevo_crm scripts.metrics.test_lead_lifecycle scripts.metrics.test_mission_contract
  if [ -d tests ]; then
    run "ops: supplemental regression tests" 20 python3 -m unittest discover -s tests -p 'test_*.py'
  fi
fi

if [ "$MODE" != "ops" ]; then
  cd "$SITE"
  run "site: verify-gates.sh (7 道 + lint)" 40 bash scripts/tools/verify-gates.sh --quiet
  if [ -f tests/lead-capture-worker.test.js ]; then
    run "site: lead-capture-worker tests" 6 node --test tests/lead-capture-worker.test.js
  fi
fi

{
  echo
  echo "## 结论"
  echo
  if [ $fail -eq 0 ]; then echo "**全绿**（0 失败）"; else echo "**有失败项**（见上表 ❌）"; fi
} >> "$REPORT"
tail -3 "$REPORT"
echo "REPORT=$REPORT"
exit $fail
