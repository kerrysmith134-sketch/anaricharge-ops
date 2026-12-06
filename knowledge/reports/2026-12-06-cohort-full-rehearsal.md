# 12-13 全链路彩排（2026-12-06 晚，**真实构建 + 真实门禁**）

> 目的：在临时 worktree 里把 12-13 要做的事**完整做一遍**（含 `npm run build` 之外的所有门禁），
> 提前暴露"执行当天会卡在哪"。

## 做法
```bash
git worktree add /tmp/cohort-rehearsal HEAD --detach
ln -s <repo>/node_modules /tmp/cohort-rehearsal/node_modules
python3 scripts/knowledge/apply_cohort.py --site-dir /tmp/cohort-rehearsal/site --apply
# 然后跑门禁（PATH 里带 node）
node validate.js && node scripts/check-facts.js && node --test tests/site.test.js
```

## 结果（补丁应用后）
| 门禁 | 结果 |
|---|---|
| apply_cohort | **计划 11 · 可改 11 · 后验 11** |
| `validate.js` | **420 页 · 0 error** |
| `check-facts.js` | **PASS（65 一致 / 2 未覆盖 / 0 不一致）** |
| `node --test tests/site.test.js` | **35 pass · 0 fail** |

## 彩排抓到的问题（真执行会踩到）
1. **站点测试要求 title 47–60 字符**（`tests/site.test.js`），不是我最初以为的 30–60
   → `anari-os` 45 字符版本会让 3 个测试红；已补到 55 字符
2. **站点测试要求 `<title>` ≠ `<h1>`**（大小写不敏感）
   → `anari-os` 的 h1 与 title 只差大小写 → 红；已改为语义不同但关键词重合的版本
3. **`node` 不在 PATH 时测试会假红**：`spawnSync("node")` 返回 null →
   报 `null !== 0`，看起来像测试坏，实际是 PATH
   → 已在 `execute_cohort.sh` 顶部补 node PATH 兜底（与 selftest.sh 同款）

## 复跑
```bash
NODE=$(ls -1 ~/.nvm/versions/node/*/bin/node | tail -1)
export PATH=$(dirname $NODE):$PATH
cd /tmp/cohort-rehearsal && python3 ../../scripts/knowledge/apply_cohort.py --site-dir site --apply
```
（彩排完 `git worktree remove /tmp/cohort-rehearsal`）

## 边界
- 彩排**没有跑** `npm run build`（worktree 无完整 npm 环境）；12-13 会跑，build 失败会自动停并回滚
- 彩排没有发布，所以不涉及部署/线上核对
