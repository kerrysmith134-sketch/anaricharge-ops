# 12-13 执行彩排：完整流程已在沙箱跑通（2026-12-02）

## 彩排步骤（与 12-13 真实流程一致）
```bash
# 1) 全量副本（隔离）
rsync -a --exclude=.git 06-site/anari-new-site/ /tmp/site-gate-test/
cd /tmp/site-gate-test && node --test tests/site.test.js   # 基线 35/35

# 2) 应用 14 页补丁
python3 scripts/knowledge/apply_cohort.py --apply --site-dir /tmp/site-gate-test/site

# 3) 构建（真实流程第一步）
npm run build

# 4) 门禁
node --test tests/site.test.js && node validate.js && node scripts/check-facts.js
```

## 结果
| 阶段 | 结果 |
|---|---|
| 基线（未改） | tests **35/35** · validate 327 页 0 error |
| 应用 14 页补丁后 | tests **35/35** · validate **0 error** · facts PASS · 入链通过 · ci-static PASS |
| **build 之后** | tests **35/35** · validate **0 error** · facts PASS |
| 与真站差异 | **24 个文件** = 14 个 HTML（补丁）+ **10 个 .md 镜像**（build 自动同步标题/描述） |

## 彩排发现的两个关键事实

### 1. `npm run build` 会把标题/描述同步进 `.md` 镜像
14 个 HTML 里只有 10 个有 `.md` 镜像（成本页、solutions、israel 等），build 后这些镜像自动更新。
**→ 12-13 提交时必须把 `.md` 镜像一起提交**（否则下次 build 又产生 diff，或被判为未同步）。

### 2. `dateModified` 不会随 build 自动变
沙箱里 `cost/index.html` 的 `dateModified` 仍是 `2026-11-21`。
`add-date-modified.js` 的来源是「页面自述 → git 提交日期 → 常量」，**在提交前构建拿不到新日期**。
**→ 这是全站内容工作的既有行为，不是本次改动引入的问题**；记录在案，不在 12-13 临时改流程。

## 与 12-13 的差异（真实执行时还要多做）
1. 真站有 git → 需要 `publish.sh`（带 SCOPE 与门禁）
2. 真站有部署 → 需要 `deploy-sync-check.sh` 复核
3. 真站 commit 后 sitemap 的 lastmod 才会反映新日期（下次 build 生效）

## 结论
**执行流程已验证可行**：14 页补丁 → build → 门禁全绿。
12-13 只需按 runbook 三条命令执行，风险已从「未知」降为「已知两个注意点」。

## 边界
- 彩排全程在 `/tmp/site-gate-test`，真站 `git status` 干净
- 未提交、未部署、未改任何生产文件
