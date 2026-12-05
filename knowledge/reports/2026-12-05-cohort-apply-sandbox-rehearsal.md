# 12-13 补丁应用沙盒演练（2026-12-05）

## 目的
12-13 最危险的一步是**写 11 个生产页面**。执行器已有 dry-run（只校验不写），
但那不证明"真写"能成功。本轮在 `/tmp` 沙盒副本上**真写一遍**，验证：
① 旧值可精确匹配并替换 ② 后验校验通过 ③ 备份生成 ④ **生产仓库零改动**

## 做法
```bash
cp -R 06-site/anari-new-site/site /tmp/cohort-sandbox/site
python3 scripts/knowledge/apply_cohort.py --apply --site-dir /tmp/cohort-sandbox/site
```

## 结果（全部实测）
| 检查 | 结果 |
|---|---|
| 沙盒页数 | 244 |
| 计划 / 可改 / 后验 | **11 / 11 / 11** |
| 沙盒内 title 实际改写 | **11/11**（逐页比对 `new_title`）|
| 备份 | `/tmp/cohort-backup-20261205-205839` |
| **生产 `site/` 改动** | **0**（隔离生效）|
| 沙盒内 `dateModified` | 仍 2026-12-04 → **符合预期**（bump 在执行器 step 2.5 做，不在 apply 脚本里）|

## 这证明了什么 / 没证明什么
**证明了**：
- 11 条补丁在生产 HTML 的当前形态上能精确匹配（不是"大概能"）
- `--site-dir` 隔离有效，沙盒写入不会碰生产
- 备份机制正常

**没证明**：
- step 2.5 的 dateModified bump（在沙盒里没跑，因为它在 `execute_cohort.sh` 里）
- build / 五道门禁 / publish / 部署（这些依赖真实仓库与网络）
- 12-13 当天并行团队是否会动 `site/`（0.5 步会拦）

## 结论
**写页面这一步的风险已被演练掉。** 12-13 剩余风险集中在外部门禁与部署环节，
那两个环节在 12-05 也已单独演练（deploy-site.sh 成功一次）。
