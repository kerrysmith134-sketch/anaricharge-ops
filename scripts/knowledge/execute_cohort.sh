#!/usr/bin/env bash
# execute_cohort.sh — 12-13 解冻后「一条命令」执行队列补丁并发布
#
# 设计原则
# 1. 默认 dry-run：只做检查，不写任何文件
# 2. 冻结期硬拒绝：FREEZE.json active=true 时直接退出（防误操作）
# 3. 顺序固定：检查 → 应用 → 构建 → 门禁 → 发布 → 部署复核 → 执行证据
# 4. 任一步失败立即停止，不继续（避免半成品上线）
#
# 用法
#   bash scripts/knowledge/execute_cohort.sh                 # dry-run（安全）
#   bash scripts/knowledge/execute_cohort.sh --apply         # 真执行
#   bash scripts/knowledge/execute_cohort.sh --apply --yes    # 跳过交互确认
set -uo pipefail
# 2026-12-06：node 常在 nvm 下、不在定时任务 PATH → 2026-12-06 彩排发现 tests/site.test.js 会因 spawn node 失败
# 报 "null !== 0"（看起来像测试坏，实际是 PATH）。这里补兜底，避免 12-13 链在第 3-4 步假失败。
if ! command -v node >/dev/null 2>&1; then
  for n in "$HOME"/.nvm/versions/node/*/bin; do
    [ -x "$n/node" ] && PATH="$n:$PATH" && break
  done
fi

WS="/Users/kerrychu/anari-charge-website"
cd "$WS" || exit 2
SITE="$WS/06-site/anari-new-site"
APPLY=0; YES=0
for a in "$@"; do
  case "$a" in
    --apply) APPLY=1 ;;
    --yes) YES=1 ;;
    *) echo "  未知参数: $a"; exit 2 ;;
  esac
done

step() { printf "\n\033[1m%s\033[0m\n" "$1"; }
fail() { printf "\n  ❌ %s\n" "$1"; exit 1; }

step "0/7 冻结检查"
if [ "$APPLY" -eq 0 ]; then
  echo "  （dry-run：冻结期内允许检查，不做任何写入）"
  WAS_FROZEN=1
fi
COHORT_APPLY="$APPLY" python3 - <<'PY' || { [ "$APPLY" -eq 0 ] && echo "  ⚠️ 冻结期内只允许 dry-run，检查继续" || fail "冻结检查失败"; }
import json, datetime as dt, sys
d=json.load(open("ops/FREEZE.json",encoding="utf-8"))
import os
# 2026-12-04：允许用 FREEZE_TODAY 覆盖"今天"，仅为演练冻结闸（默认取真实日期）。
# 但 --apply 时禁止使用——演练开关不能绕开生产冻结（2026-12-04 事故）。
if os.environ.get("FREEZE_TODAY") and os.environ.get("COHORT_APPLY") == "1":
    print("  ⛔ 检测到 FREEZE_TODAY + --apply：演练开关不允许用于生产执行。")
    sys.exit(1)
end=dt.date.fromisoformat(d["end"])
today=dt.date.fromisoformat(os.environ.get("FREEZE_TODAY") or dt.date.today().isoformat())
print(f"  冻结区间 {d['start']} ~ {d['end']} · active={d.get('active')} · 今天 {today}")
if d.get("active") and today <= end:
    print(f"  ⛔ 仍在冻结期内（解冻 {d['end']} 次日），拒绝执行。")
    sys.exit(1)
print("  ✅ 已过冻结期")
PY

step "0.5/7 站点工作区必须干净（防把别人的未提交改动一起发布）"
if [ "$APPLY" -eq 1 ]; then
  DIRTY=$(git -C "$SITE" status --porcelain -- site/ | wc -l | tr -d " ")
  if [ "$DIRTY" != "0" ]; then
    git -C "$SITE" status --porcelain -- site/ | head -5 | sed "s/^/     /"
    fail "站点 site/ 有 $DIRTY 个未提交改动——可能是并行团队在写。等其提交或人工确认后再执行"
  fi
  echo "  ✅ site/ 干净"
else
  echo "  （dry-run：跳过）"
fi

step "1/7 补丁 dry-run（校验旧值可精确匹配）"
python3 scripts/knowledge/apply_cohort.py || fail "dry-run 未通过（某些页旧值已变，需人工核对）"

if [ "$APPLY" -eq 0 ]; then
  step "dry-run 结束（未写任何文件）"
  echo "  确认无误后加 --apply 真执行。"
  exit 0
fi

if [ "$YES" -eq 0 ]; then
  printf "\n  即将写入 %s 下的页面并发布。确认执行？(yes/no) " "$SITE/site"
  read -r ans
  [ "$ans" = "yes" ] || { echo "  已取消"; exit 0; }
fi

step "2/7 应用补丁（自动备份）"
python3 scripts/knowledge/apply_cohort.py --apply --i-know-this-is-prod || fail "应用失败"   # 本脚本是 12-13 的受控生产执行入口（含冻结闸+人工确认），故显式放行

step "2.5/7 更新 dateModified（改过的 11 页必须 bump）"
# 2026-12-04 加：npm run build 只跑 add-date-modified --write（仅补缺失日期），
# **不会** bump 已存在日期。改过 title 却不 bump dateModified →
# ① 页面自述日期与新标题不符 ② sitemap lastmod 不变 ③ 搜索引擎没有"这页变了"信号。
EXPECT_BUMP=$(python3 -c "import json;c=json.load(open('knowledge/cohorts/2026-12.json',encoding='utf-8'));print(len([p for p in c['pages'] if p.get('patch') and not p.get('excluded')]))")
BUMP_OUT=$( cd "$SITE" && node scripts/add-date-modified.js --bump-changed --write ) || fail "dateModified 更新失败"
echo "$BUMP_OUT" | tail -3
BUMP_N=$(echo "$BUMP_OUT" | grep -oE 'bump WRITE: [0-9]+ 页' | grep -oE '[0-9]+' | head -1)
if [ -z "$BUMP_N" ] || [ "$BUMP_N" -lt "$EXPECT_BUMP" ]; then
  fail "dateModified 只 bump 了 ${BUMP_N:-0} 页（应 $EXPECT_BUMP 页）——apply 是否真的改了文件？sitemap 的 lastmod 会不对"
fi
echo "  ✅ bump $BUMP_N/$EXPECT_BUMP 页"

step "3/7 构建（会同步 .md 镜像与 sitemap）"
( cd "$SITE" && npm run build ) || fail "构建失败"

step "4/7 五道门禁（test / validate / facts / 入链 / ci-static）"
( cd "$SITE" \
  && node --test tests/site.test.js \
  && node validate.js \
  && node scripts/check-facts.js \
  && node scripts/audit-inbound-links.js --min 3 \
  && python3 scripts/tools/ci-static-checks.py --site site ) || fail "门禁未通过，**不要发布**"

step "5/7 发布（publish.sh：分支检查 + 门禁 + 提交 + 推送 + 线上 200）"
MSG="fix(seo): 零点击队列 11 页——标题/描述改为回答真问题（meta/og/twitter 同步）

按 knowledge/cohorts/2026-12.json 的预校验补丁执行（原 14 页；2026-12-04 因并行改动排除 3 页 = 11 页）：
- 位次 4–15 且 CTR <1% 的零点击页
- 每页同步 title / og:title / twitter:title / meta / og:description / twitter:description
- 由 apply_cohort.py 生成，改前校验旧值、改后自验，备份在 /tmp/cohort-backup-*

判定：窗口 2026-12-13~12-26，主判 7 页 ≥6 点击 = PASS；5 = 数据不足（统计力 55%）；判定日 2026-12-28"
SCOPE="site/" bash "$SITE/scripts/tools/publish.sh" "$MSG" site/ || fail "发布失败"

step "6/7 部署一致性复核"
bash "$SITE/scripts/tools/deploy-sync-check.sh" || fail "线上与本地不一致（部署未完成）"

step "6.5/7 IndexNow 重提（title 改了要让搜索引擎知道；失败不阻塞执行）"
# 2026-12-02 加：队列页都是改 title，发布后要重提 URL，否则新标题靠自然重抓。
# build-indexnow.js 默认 dry-run，--submit 才真提交；且设计为永不阻塞（网络错只告警）。
( cd "$SITE" && node scripts/build-indexnow.js --submit )

step "6.6/7 线上标题核对（11 页必须已是新标题；防止「以为改了、其实没上线」）"
python3 scripts/knowledge/cohort_live_check.py --expect new || fail "线上标题与补丁不一致——先查部署/缓存，不要进入观察期" || echo "  ⚠️ IndexNow 提交未完成（不阻塞，可稍后手动 npm run indexnow:submit）"

step "7/7 执行证据"
python3 scripts/knowledge/execution_audit.py | tail -5

printf "\n  ✅ 执行完成。下一步：12-15 跑 cohort_verify.py 出判定。\n"
