#!/usr/bin/env bash
# weekly_checks.sh — 知识库周检（不改内容，只检查；每周跑一次）
#
# 与 cycle.py 的区别：
#   cycle.py  = 月度「摄取→蒸馏→提案→应用」的生产流程
#   weekly    = 每周体检：一致性 / 时效 / 口径 / 来源链接 / 判定窗口
#
# 用法：bash scripts/knowledge/weekly_checks.sh [--quick]
#   --quick 跳过网络检查（来源链接），其余照跑
set -uo pipefail
cd /Users/kerrychu/anari-charge-website || exit 2
FAIL=0
COUNT=0
run() {
  COUNT=$((COUNT+1))
  local name="$1"; shift
  if timeout 600 "$@" >/tmp/wk.log 2>&1; then
    printf "  ✅ %s\n" "$name"
  else
    printf "  ❌ %s\n" "$name"; tail -3 /tmp/wk.log | sed 's/^/       /'
    FAIL=$((FAIL+1))
  fi
}

echo "== 知识库周检 $(date +%F) =="
run "七项一致性审计" python3 scripts/knowledge/audit.py
run "故障注入自检" python3 scripts/knowledge/selftest.py
run "旧信念冲突扫描" python3 scripts/knowledge/conflict_scan.py --strict
run "知识时效" python3 scripts/knowledge/freshness.py
run "数据口径体检" python3 scripts/knowledge/kpi_preflight.py
run "判定窗口守卫" python3 scripts/knowledge/cohort_verify.py
run "守卫反例自测（4 道）" python3 scripts/knowledge/guards_selftest.py
run "判定链反向自测" python3 scripts/knowledge/cohort_gate_selftest.py
run "判定日期一致性" python3 scripts/knowledge/date_consistency.py
run "月度事项清单（信息）" python3 scripts/knowledge/monthly_due.py
run "本月目标校准" python3 scripts/knowledge/targets_check.py
run "过期指令扫描" python3 scripts/knowledge/stale_dates_check.py --strict
run "Guild 记分卡" python3 scripts/team/guild_scorecard.py
run "退役建议（优胜劣汰）" python3 scripts/team/retire_suggest.py --dry
run "迭代即推（运营仓/站点仓）" python3 scripts/tools/push_guard.py --strict
run "KPI 文档口径同步" python3 scripts/knowledge/kpi_doc_sync.py
run "知识库链接（全量 md）" python3 scripts/knowledge/md_links_check.py
run "文档计数一致性" python3 scripts/knowledge/doc_counts_check.py
run "索引审计口径（full）" python3 scripts/knowledge/index_scope_check.py --strict
run "来源核对覆盖（信息）" python3 scripts/knowledge/verify_coverage.py
run "站点仓库干净（冻结期）" python3 scripts/knowledge/site_repo_guard.py
run "状态文件新鲜度（信息）" python3 scripts/knowledge/status_freshness.py
run "反馈通道（未关闭项）" python3 scripts/knowledge/feedback.py list
run "GEO 采样节奏" python3 scripts/knowledge/geo_cadence.py
run "GEO 台账完整性" python3 scripts/knowledge/geo_ledger_check.py
run "技能数字限定词（信息）" python3 scripts/knowledge/skill_numbers_audit.py
run "目标证据快照（信息）" python3 scripts/knowledge/objective_status.py
run "规则→实现覆盖" python3 scripts/knowledge/rules_coverage_check.py --strict
run "队列补丁门禁" python3 scripts/knowledge/cohort_patch_check.py
run "草案门禁（自测）" python3 scripts/knowledge/draft_check.py --selftest
run "第二批草案门禁" python3 scripts/knowledge/draft_check.py --file knowledge/experiments/2026-12-batch2-drafts.md
run "归因台账一致性" python3 scripts/knowledge/attribution_ledger.py check
run "实验登记表校验" python3 scripts/knowledge/experiments_registry.py
run "第二批判定逻辑（反例自测）" python3 scripts/knowledge/batch2_logic_selftest.py
run "询盘成功页两态（脚本级）" python3 scripts/knowledge/inquiry_banner_selftest.py
run "规则验证覆盖（信息）" python3 scripts/knowledge/rule_verification.py list
run "排期 tier 台账完整性" python3 scripts/knowledge/tier_registry_check.py --strict
run "文档链接存在性" python3 scripts/knowledge/docs_links_check.py --strict
run "队列数字一致性" python3 scripts/knowledge/cohort_consistency_check.py --strict
run "队列补丁可应用性（11 页）" python3 scripts/knowledge/apply_cohort.py
run "D1 漏斗基线（样本守卫）" python3 scripts/knowledge/funnel_baseline.py
run "询盘同意率（改版后）" python3 scripts/knowledge/consent_rate.py
run "来源文件一致性" python3 scripts/knowledge/sources_consistency.py
run "技能绑定完整性" python3 scripts/knowledge/skill_binding_check.py
# 2026-12-04：网络检查不再"想起来才跑"。若上次全量超过 7 天（或从未跑过），
# 即使传了 --quick 也强制跑一次，并记录时间戳。防死链长期潜伏。
STATE=knowledge/.last-full-checks
DAYS_SINCE=99
if [ -f "$STATE" ]; then
  DAYS_SINCE=$(( ( $(date +%s) - $(date -j -f "%Y-%m-%d" "$(cat "$STATE")" +%s 2>/dev/null || echo 0) ) / 86400 ))
fi
if [ "${1:-}" != "--quick" ] || [ "$DAYS_SINCE" -ge 7 ]; then
  [ "${1:-}" = "--quick" ] && echo "  ℹ️ 上次全量检查 ${DAYS_SINCE} 天前 → 本次强制跑网络检查"
  run "来源链接（全量）" python3 scripts/knowledge/source_links_check.py --all
  date +%F > "$STATE"
else
  # 2026-12-06：跳过的检查也计入"项数"，否则 --quick=33 / 全量=34 来回跳，文档核对永远失败
  COUNT=$((COUNT+1))
  echo "  ⏭  来源链接检查（${DAYS_SINCE} 天前跑过全量；--quick 跳过）"
fi

echo
echo "$COUNT" > 08-execution/tech/weekly-count.txt 2>/dev/null || true
echo "  （本次共 $COUNT 项）"

if [ "$FAIL" -eq 0 ]; then
  echo "  ✅ 周检全部通过"
else
  echo "  ❌ $FAIL 项未通过——按上面提示处理（不要跳过）"
fi
exit $([ "$FAIL" -eq 0 ] && echo 0 || echo 1)
