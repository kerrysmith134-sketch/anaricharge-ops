# 判定工具冒烟（2026-12-06 21:4x，合成数据）

> 12-28/12-29 会跑这些工具。用合成数据预跑，确认**改了队列 JSON（加 h1 字段）后没坏**。

## 1. `verdict_report.py`（12-28 骨架）
```bash
verdict_report.py --gsc /tmp/gsc-cohort-synth.json --out /tmp/vr-synth.md
```
输出正确：
- 主判 **7 页队列 / 6 页可判**（排除 `/products/fora`）
- 判定日 **2026-12-28**
- 执行证据 `0/11` → 判读「队列未执行」（合成数据没有执行记录，行为正确）

## 2. `cohort_verdict.py`（机械判定）
```bash
cohort_verdict.py --gsc /tmp/gsc-c.json --exclude /products/fora
```
正确拒绝提前判定：
```
⛔ 未到判定日：2026-12-28（今天 2026-12-06，还差 22 天）
   预注册规定「窗口不缩」——提前判定会让结论无效。
   只看方向请用 --directional；确需预览请加 --force
```

## 3. `batch2_report.py`（12-29 骨架）
此前已测：合成 17 点击 → PASS；合成 6 点击 → FAIL。

## 结论
**三个判定工具在「加了 h1 字段 + 改了标题值」的队列 JSON 上都能正常工作**，
且 `cohort_verdict` 的「未到判定日」硬闸仍然生效。

## 4. `--directional`（12-20 方向读数会用）
```bash
cohort_verdict.py --gsc /tmp/gsc-dir.json --exclude /products/fora --directional
```
合成 5 天窗口（12-13~12-17）跑通，输出：
- 分组点击/展示（如「8–15 位：页 4 · 展示 320 · 点击 0 · CTR 0.00%」）
- **位次恶化检查（阈值 3.0 位）**：最差 +6.40 位、超阈 2/6 页
- 明确提示「即使点击达标也不判 PASS，改判短期波动/需延长观察」

## 边界
- 合成数据只用于验证工具不崩、口径正确；**不能用于任何结论**
- `--force` 分支仍未测（只应在确需预览时用，且要写清理由）
