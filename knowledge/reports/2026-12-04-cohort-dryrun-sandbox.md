# 12-13 执行链沙箱全流程演练（2026-12-04）

在 **git worktree**（`/tmp/wt-sim`，与生产仓库隔离）上跑了 12-13 的前半段：
应用补丁 → bump dateModified → 构建 → 四道门禁。**未发布、未推送、生产 dirty=0。**

## 结果

| 步骤 | 结果 |
|---|---|
| 应用补丁（`--site-dir /tmp/wt-sim/site`）| **计划 11 · 可改 11 · 后验通过 11** |
| worktree 改动 | 11 个文件 |
| bump dateModified | **11 页 → 提升 11 · 跳过 0** |
| 构建 indexnow 对比 | **变更 11 / 未变 317 / 新增 0** |
| `node --test` | pass 35 / fail 0 |
| `validate.js` | 335 页 · **0 error** |
| `check-facts.js` | **PASS**（65 一致 / 2 未覆盖 / 0 不一致）|
| `audit-inbound-links` | 通过 |

## 一个暴露出来的真实问题（已修）
第一次跑 bump 时输出「**没找到需要 bump 的页面**」，构建也只报 **1 个 URL 变更**。
原因：`npm run build` 里是 `add-date-modified.js --write`（只补缺失），
**不 bump 已存在日期** → 11 页改了标题，sitemap 里只有 1 个 lastmod 变。

**修复后实测：11 页全部被 bump，indexnow 对比从「变更 1」变成「变更 11」。**
若不修，12-13 只会向搜索引擎重提 1 个 URL，其余 10 页的新标题靠自然重抓。

## 用法边界（记下来，防再踩）
`apply_cohort.py --site-dir` 要指向 **`site/` 目录**，不是仓库根：
```bash
python3 scripts/knowledge/apply_cohort.py --apply --i-know-this-is-prod --site-dir /tmp/wt-sim/site
```
第一次我传了仓库根 → 脚本报「文件不存在」但**不退出非零**（11 页全 skipped 却继续打印下一步）。
**已修（2026-12-04 同轮）**：`stats.ok == 0 and pages` → 打印
「❌ 0 页被应用（检查 --site-dir 是否指向 site/ 目录）」并 **exit 1**。
实测：传错 `--site-dir` → exit 1；正常 dry-run → exit 0；执行器 dry-run 路径不受影响。
