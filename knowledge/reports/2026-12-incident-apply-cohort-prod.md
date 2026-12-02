# 事故记录：apply_cohort 在沙箱演练时改了生产仓库（2026-12-02）

## 发生了什么
我想验证「12-13 回滚路径」，在 `/tmp/rb-git`（克隆的沙箱）里跑
`python3 scripts/knowledge/apply_cohort.py --apply`。

**该脚本的站点路径是硬编码的**（`WS/06-site/anari-new-site/site`），
所以它忽略了我的 cwd，直接改了**真实站点仓库 14 个页面**。

发现方式：紧接着跑 `git status` 检查生产仓库 → **14 个 M 文件**。
处理：`git checkout -- .` → 改动数归 **0**（未提交、未推送、线上无影响）。

## 为什么危险
当时**仍在冻结期**（11-29~12-12），任何未提交的站点改动都可能被后续的
`git add -A` 带进发布，或在并行会话里被误提交。

## 修了什么
1. **`apply_cohort.py` 加生产保护**：
   - `--apply` 默认目标是生产仓库时**直接拒绝**（返回 2），并打印目标仓库路径
   - 沙箱演练必须显式 `--site-dir /tmp/<sandbox>/site`
   - 确需改生产（受控入口）加 `--i-know-this-is-prod`
2. **`execute_cohort.sh` 显式传 `--i-know-this-is-prod`**（它就是 12-13 的受控生产入口，
   本身已有冻结闸 + 人工确认）。
3. 回归验证：
   - `apply_cohort --apply`（默认生产）→ ⛔ 拒绝，生产改动 0
   - `apply_cohort --apply --site-dir /tmp/rb-sb/site` → ✅ 改 14 页（沙箱），生产改动 0
   - `execute_cohort.sh`（dry）→ 停在 2/7，生产改动 0
   - `execute_cohort.sh --apply` → ⛔ 冻结闸拒绝，生产改动 0

## 教训（第四类「静默写入」）
前三次是「打印 ✅ 但没写」，这次是「**不该写的地方写了**」。
共同点：**脚本用绝对路径，调用者的位置无关**。
规则：任何带 `--apply` 的脚本，**必须打印并校验目标路径**，默认拒绝生产。
