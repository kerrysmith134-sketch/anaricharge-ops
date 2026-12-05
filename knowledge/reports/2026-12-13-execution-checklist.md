> 一页速查版：[2026-12-13-operator-card.md](2026-12-13-operator-card.md)

# 12-13 执行清单（用户已授权直接执行并发布）

> 授权：2026-12-03 用户确认「直接执行并发布」（记于预注册「五之二」）。

## 执行前（当天早上）
```bash
# 1) 冻结是否已解除（12-12 为最后一天 → 12-13 通过）
python3 -c "import json,datetime as dt;d=json.load(open('ops/FREEZE.json'));print(d['end'], dt.date.today())"

# 2) 站点仓库干净
python3 scripts/knowledge/site_repo_guard.py

# 3) 补丁仍可精确匹配（11/11）
python3 scripts/knowledge/apply_cohort.py

# 4) 基线复核（防止回溯定稿漂移）
python3 scripts/gsc_pull.py --start 2026-11-03 --end 2026-11-30 --out /tmp/gsc-base-verify.json
```

## 执行（一条命令，含 9 个步骤）
```bash
bash scripts/knowledge/execute_cohort.sh --apply --yes   # --yes：用户已预授权，跳过交互确认
```
步骤：冻结闸 → 补丁 dry-run → 应用（自动备份 /tmp/cohort-backup-*）→ 构建 →
validate/check-facts/前端测试/入链审计 → publish.sh（分支检查+门禁+提交+推送+线上 200）→
## 12-13 当天额外核对（2026-12-05 加）
- 并行团队在改 `deploy-site.sh` / `workers/*` → **发布步骤用同一脚本即可**（默认行为不变）；
  若第 5 步部署失败，走 runbook 手动 `deploy-site.sh`，**不要临时改脚本**
- newsletter 是独立端点（`POST /newsletter`），与询盘 `/nurture` 不共用逻辑
- 他们的未提交文件**不要替他们 commit**

## 冻结闸自检（12-13 当天第一条就要看到这句）
执行脚本第 0 步应打印：
```
冻结区间 2026-11-29 ~ 2026-12-12 · active=True · 今天 2026-12-13
✅ 已过冻结期
```
若显示「仍在冻结期内」→ **立刻停**，说明系统日期不对或 FREEZE.json 被改。

演练过（2026-12-04，用 `FREEZE_TODAY` 覆盖日期，未写入任何文件）：
- `FREEZE_TODAY=2026-12-13` → 「✅ 已过冻结期」→ 走到 2/7 dry-run
- `FREEZE_TODAY=2026-12-12` → 「⛔ 仍在冻结期内」→ 只允许 dry-run

部署一致性复核 → IndexNow 重提 → 线上标题核对（11/11 新标题）→ 执行证据

## 两点已核实（2026-12-03）
- `--apply --yes` 参数受支持，**不会卡在交互确认**（脚本 `YES=1` 跳过 read）
- `execution_audit.py` 用 `patch.new_title` 判断补丁是否落地，键名与 cohort JSON 一致 → 执行后应显示 **14/14**

## 执行后立即核对
```bash
python3 scripts/knowledge/cohort_live_check.py --expect new     # 必须 14/14
python3 scripts/knowledge/execution_audit.py                    # 队列补丁 14/14
bash 06-site/anari-new-site/scripts/tools/deploy-sync-check.sh  # 0
```

## 若失败
- 任一步 fail → 脚本即停，**不要跳步**
- 已发布但页面异常 → 回滚（runbook J 节：`git revert` → 门禁 → publish → 0 差异）
- 线上标题核对不过 → 先查 CDN 缓存/部署，**不进观察期**

## 观察期与判定
| 时间 | 动作 |
|---|---|
| 12-13 | 执行日（本清单） |
| 12-20 | 7 天方向读数：`cohort_verdict.py --gsc <数据> --directional`（不判定） |
| 12-26 | 14 天窗口结束 |
| **12-28** | 判定：`cohort_verdict.py --gsc 08-execution/daily/gsc-cohort-2026-12-26.json` |

**判定前不要看主判页的点击差异**（预注册要求：不提前偷看）。

## 12-28 判定后（新增）
先在会话里跑：
```bash
python3 scripts/knowledge/cohort_query_mix.py --start 2026-12-13 --end 2026-12-26
```
按查询类型分层后再定性（见 runbook O 节）；避免把 AI 概览吸走点击误判成「标题无效」。

## 12-28 判定前：窗口内变更登记（必做）
```bash
python3 scripts/knowledge/cohort_contamination_check.py --since 2026-12-13 --until 2026-12-26
```
- 改了 title/meta 的页 → **从主判剔除**
- 只加内链 → 记「弱污染」，保留但注明
- 剔除后主判 <5 页 → 只能写「数据不足」

详见 `knowledge/reports/2026-12-04-window-change-audit.md`。
