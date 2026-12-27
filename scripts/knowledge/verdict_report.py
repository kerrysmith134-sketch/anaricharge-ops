#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verdict_report.py — 把判定所需的所有读数拼成一份报告骨架

## 为什么
12-28 判定时要跑 4 个脚本（执行证据 / 污染登记 / 判定 / 查询分层），
再手写报告容易漏项或写错口径。这个脚本把**读数**自动填进模板，
判断与措辞仍由人写（脚本不生成结论）。

用法：
  python3 scripts/knowledge/verdict_report.py --gsc <窗口数据>
  python3 scripts/knowledge/verdict_report.py --gsc <...> --out knowledge/reports/2026-12-28-verdict.md
退出码：0
"""
import argparse, datetime as dt, json, os, subprocess, sys
from zoneinfo import ZoneInfo

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from workspace_config import resolve_workspace  # noqa: E402

WS = str(resolve_workspace())


def run(cmd, timeout=300, acceptable_returncodes=(0,)):
    r = subprocess.run(cmd, cwd=WS, capture_output=True, text=True, timeout=timeout)
    output = (r.stdout or "") + (r.stderr or "")
    if r.returncode not in acceptable_returncodes:
        raise RuntimeError(
            f"Command failed ({r.returncode}): {' '.join(cmd)}\n{output[-1200:]}"
        )
    return output


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsc", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--acknowledge-contamination", action="store_true",
                    help="仅在人工审查并决定接受污染后传递给判定脚本")
    a = ap.parse_args()

    if not os.path.isfile(os.path.join(WS, "knowledge/cohorts/2026-12.json")):
        ap.error(f"cohort file missing under workspace {WS}")
    if not os.path.isabs(a.gsc):
        a.gsc = os.path.join(WS, a.gsc)
    if not os.path.isfile(a.gsc):
        ap.error(f"GSC evidence file does not exist: {a.gsc}")

    c = json.load(open(os.path.join(WS, "knowledge/cohorts/2026-12.json"), encoding="utf-8"))
    gsc_data = json.load(open(a.gsc, encoding="utf-8"))
    gsc_method = gsc_data.get("method") or {}
    thr = c["success_criteria"]["cohort_clicks_min"]
    prim = c["primary_group"]["pages"]
    pages = [p for p in c["pages"] if p.get("patch") and not p.get("excluded")]
    win = c["window"]

    # 默认排除不可判页（/products/fora：top 查询是我们自己的功率区间串、无购买意图），
    # 判定脚本会同时打印「含不可判页的原始口径」，报数写「7 页队列 / 6 页可判」。
    verdict_cmd = [
        "python3", os.path.join(SCRIPT_DIR, "knowledge/cohort_verdict.py"),
        "--gsc", a.gsc, "--exclude", "/products/fora",
    ]
    if a.acknowledge_contamination:
        verdict_cmd.append("--acknowledge-contamination")
    verdict_out = run(verdict_cmd)
    audit_out = run(["python3", os.path.join(SCRIPT_DIR, "knowledge/execution_audit.py")])
    contam_out = run(["python3", os.path.join(SCRIPT_DIR, "knowledge/cohort_contamination_check.py"),
                      "--since", win["starts_at"], "--until", win["window_end"]],
                     acceptable_returncodes=(0, 1))
    qmix = ""
    if "判定：**FAIL" in verdict_out or "INSUFFICIENT" in verdict_out:
        qmix = run(["python3", os.path.join(SCRIPT_DIR, "knowledge/cohort_query_mix.py"),
                    "--start", win["starts_at"], "--end", win["window_end"]], timeout=420)

    def pick(txt, keys):
        out = []
        for line in txt.splitlines():
            if any(k in line for k in keys):
                out.append(line.rstrip())
        return "\n".join(out) if out else "（无输出）"

    report_date = dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
    body = f"""# 队列 14 天判定（{report_date}）

> 由 `verdict_report.py` 生成骨架；**结论与措辞由人写，脚本不生成结论**。

## 1. 判定输入
- 数据文件：`{a.gsc}`
- 窗口：{win['starts_at']} ~ {win['window_end']}
- GSC 属性：`{gsc_data.get('property', 'UNKNOWN')}` · dataState：`{gsc_method.get('data_state', 'UNKNOWN')}` · 属性时区：`{gsc_method.get('property_tz', 'UNKNOWN')}`
- 首个未定稿日期：`{gsc_method.get('first_incomplete_date', 'not exposed by puller')}`
- 主判 **{len(prim)} 页队列 / {len(prim)-1} 页可判**（排除 `/products/fora`：top 查询是我们自己的功率区间串、无购买意图）· 可执行 {len(pages)} 页 · 阈值 **≥{thr} 点击**
- 判定日：{c['verdict_schedule']['verdict_14d']}

## 2. 执行证据
```
{pick(audit_out, ['队列补丁', '判读', 'run log'])}
```

## 3. 窗口内变更登记
```
{pick(contam_out, ['检查窗口', '提交', '无污染', '改了 title', '其它改动'])}
```

## 4. 机械判定
```
{pick(verdict_out, ['== primary', '页 ', '阈值', '判定：', '⛔', '主判只剩', '执行证据', 'INSUFFICIENT', '数据不足'])}
```

## 5. 查询类型分层（FAIL/INSUFFICIENT 时）
```
{pick(qmix, ['类型分布', '展示 ·', '无查询数据'])}
```

## 5b. AI 概览约束（2026-12-05 新卡 `ai_overviews_cap_clicks_on_commercial_queries`）
商业意图查询的 AI Overview 覆盖率已达 **88%（2026-08）**；有概览时传统结果点击率 8% vs 15%，
概览内链接点击仅 1%，田野实验测得外链点击 **−39.8%**。

**因此本区队若 FAIL，必须先用第 5 节的查询分层回答一个问题：**
主判页的 top 查询是不是商业意图（cost/price/vs/best）？
- 若是 → FAIL 至少部分来自**外部点击天花板**，措辞写「未测出（含 AI 概览压制）」，不写「公式无效」
- 若不是 → 才可归因于补丁本身无效

## 6. 结论（**人来写**）
- 判定：PASS / INSUFFICIENT / FAIL（与第 4 节一致）
- 若 FAIL：写「未测出（统计力 55%）」，**不写「公式无效」**
- 若 INSUFFICIENT：写「数据不足」，不写 PASS/FAIL
- 若窗口内有 title/meta 改动：列明剔除的页与原因
- 若某页零点击但 top 查询是问句型：注明「点击天花板受外部限制」

## 7. 下一步（三选一）
1. 继续/扩大（PASS）
2. 延长到 21 天或换查询类型（INSUFFICIENT）
3. 转内链/参数页假设（FAIL，见 `preregistration-2026-12-internal-links.md`）
"""
    if a.out:
        p = os.path.join(WS, a.out)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(body)
        print(f"  已写 {a.out}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
