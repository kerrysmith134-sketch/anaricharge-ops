#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selftest.py — 知识机制的「故障注入」自检（验证护栏能抓到坏输入）

## 为什么
机制跑通 ≠ 机制可靠。前几轮的教训（台账漂移、判定永远 PASS）都是"跑起来没报错，
但结果是错的"。所以要有故障注入：故意喂坏数据，确认护栏会红。

## 用例
1. 卡片缺 falsifier      → cards.validate 必须失败
2. skill_target 不存在    → cards.validate 必须失败
3. 同 id 重复             → cards.validate 必须失败
4. 缺 source.role         → cards.validate 必须失败
5. 某域只有战术卡（无 core_frame）→ 分层检查必须失败
6. verify 判定逻辑         → --selftest 必须 3/3

用法：python3 scripts/knowledge/selftest.py
退出码：0 全部按预期 / 1 有用例未按预期
"""
import json, os, subprocess, sys, tempfile

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
CARDS = os.path.join(KB, "cards/2026-12.json")


def good_card(i="probe_ok", domain="seo_geo", role="core_frame"):
    return {
        "id": i, "domain": domain,
        "claim": "这是一条用于自检的主张，长度足够通过校验。",
        "conditions": "仅用于自检，不进入生产。",
        "falsifier": "若自检用例本身失效则不成立。",
        "source": {"tier": "A", "publisher": "selftest", "url": "https://example.com/",
                   "published": "2026-12", "role": role, "accessed": "2026-12-01"},
        "action": "自检动作：确认护栏能抓到坏卡片。",
        "metric": "n/a", "skill_target": ["geo-ai-visibility"], "risk": "low", "added_at": "2026-12-01",
    }


def run_validate(cards, layers=False):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"cards": cards}, f, ensure_ascii=False)
        path = f.name
    cmd = ["python3", "scripts/knowledge/cards.py", "validate", path] + (["--layers"] if layers else [])
    env = dict(os.environ)
    env.pop("CARDS_ENFORCE_LAYERS", None)      # 自检必须可确定地控制是否启用分层
    r = subprocess.run(cmd, env=env,
                       cwd=WS, capture_output=True, text=True, timeout=120)
    os.unlink(path)
    return r.returncode


def conflict_probe(expect_hit):
    """在临时 skills 目录里注入一段文字，跑 conflict_scan，看是否命中。

    用临时目录 + 环境变量切换扫描根，避免污染真实技能库。
    """
    import shutil
    tmp = tempfile.mkdtemp(prefix="cfprobe-")
    try:
        sk = os.path.join(tmp, ".agents", "skills", "probe-skill")
        os.makedirs(sk)
        body = ("# probe\n\n"
                + ("表单流失率直接用 submit_failure 次数除以 form_start 即可。\n"
                   if expect_hit else
                   "- **2026-12 更正**：submit_failure 只作被拦次数，**不可当放弃率**。\n"))
        open(os.path.join(sk, "SKILL.md"), "w", encoding="utf-8").write(body)
        env = dict(os.environ)
        env["KB_SKILLS_ROOT"] = tmp
        r = subprocess.run(["python3", "scripts/knowledge/conflict_scan.py", "--strict"],
                           cwd=WS, capture_output=True, text=True, timeout=120, env=env)
        caught = r.returncode != 0
        return caught if expect_hit else (not caught)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def exec_script_paths_ok():
    """静态检查 execute_cohort.sh 里引用的仓库内路径是否都存在。

    起因：2026-12-02 我写脚本时把 publish.sh 写成 WS 根下的 scripts/tools/，
    实际在 06-site/anari-new-site/scripts/tools/ —— 12-13 会在「已写入文件后」才失败。
    """
    import re
    sh = os.path.join(WS, "scripts/knowledge/execute_cohort.sh")
    if not os.path.exists(sh):
        return True
    src = open(sh, encoding="utf-8").read()
    site = "06-site/anari-new-site"
    refs = set(re.findall(r"\$SITE/([A-Za-z0-9_./-]+)", src))
    refs |= set(re.findall(r"(?<![$\w/])scripts/(?:knowledge|tools)/[A-Za-z0-9_.-]+", src))
    missing = []
    for r in refs:
        path = os.path.join(WS, site, r) if r in {x for x in refs} and not r.startswith("scripts/knowledge") else os.path.join(WS, r)
        # 两处都可能：先按 $SITE 解析，再按 WS 根
        if not (os.path.exists(os.path.join(WS, site, r)) or os.path.exists(os.path.join(WS, r))):
            missing.append(r)
    if missing:
        print("    缺失路径:", missing)
    return not missing


def verdict_probe(clicks_each, expect):
    """用合成 GSC 数据跑 cohort_verdict，检查判定文本。"""
    import tempfile
    c = json.load(open(os.path.join(KB, "cohorts/2026-12.json"), encoding="utf-8"))
    pages = [{"page": "https://www.anaricharge.com" + u, "impressions": 60,
              "clicks": clicks_each, "position": 6} for u in c["primary_group"]["pages"]]
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"pages": pages}, f)
        path = f.name
    try:
        r = subprocess.run(["python3", "scripts/knowledge/cohort_verdict.py", "--gsc", path, "--force", "--ignore-execution"],
                           cwd=WS, capture_output=True, text=True, timeout=120)
        return f"判定：**{expect}**" in r.stdout
    finally:
        os.unlink(path)


def verdict_window_guard():
    """未到 verdict_schedule.verdict_14d 时，cohort_verdict 不得输出 PASS/FAIL。"""
    import tempfile
    c = json.load(open(os.path.join(KB, "cohorts/2026-12.json"), encoding="utf-8"))
    pages = [{"page": "https://www.anaricharge.com" + u, "impressions": 60,
              "clicks": 2, "position": 6} for u in c["primary_group"]["pages"]]
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"pages": pages}, f)
        path = f.name
    try:
        r = subprocess.run(["python3", "scripts/knowledge/cohort_verdict.py", "--gsc", path],
                           cwd=WS, capture_output=True, text=True, timeout=120)
        return "未到判定日" in r.stdout and "判定：**PASS**" not in r.stdout
    finally:
        os.unlink(path)


def verdict_directional_partial_window():
    """--directional 在 7 天窗口应给方向读数（不判 PASS/FAIL）；3 天仍拒绝。"""
    import tempfile
    c = json.load(open(os.path.join(KB, "cohorts/2026-12.json"), encoding="utf-8"))
    rows = [{"page": "https://www.anaricharge.com" + p["url"], "impressions": 40,
             "clicks": 1, "position": 6} for p in c["pages"] if not p.get("excluded")]

    def run(end):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({"window": {"start": "2026-12-13", "end": end}, "pages": rows}, f)
            path = f.name
        try:
            return subprocess.run(["python3", "scripts/knowledge/cohort_verdict.py", "--gsc", path, "--directional", "--ignore-execution"],
                                  cwd=WS, capture_output=True, text=True, timeout=120).stdout
        finally:
            os.unlink(path)

    ok7 = "方向读数" in run("2026-12-19") and "判定：**" not in run("2026-12-19")
    bad3 = "window_coverage 不足" in run("2026-12-15")
    return ok7 and bad3


def verdict_insufficient_band():
    """点击 = 阈值-1 时应判 INSUFFICIENT，不判 FAIL（7 页统计力不足）。"""
    import tempfile
    c = json.load(open(os.path.join(KB, "cohorts/2026-12.json"), encoding="utf-8"))
    prim = c["primary_group"]["pages"]
    thr = c["success_criteria"]["cohort_clicks_min"]
    rows = [{"page": "https://www.anaricharge.com" + p["url"], "impressions": 60,
             "clicks": 0, "position": 6} for p in c["pages"] if not p.get("excluded")]
    for r in rows:
        if r["page"].endswith(prim[0]):
            r["clicks"] = thr - 1
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"window": {"start": "2026-12-13", "end": "2026-12-26"}, "pages": rows}, f)
        path = f.name
    try:
        r = subprocess.run(["python3", "scripts/knowledge/cohort_verdict.py", "--gsc", path, "--force", "--ignore-execution"],
                           cwd=WS, capture_output=True, text=True, timeout=120)
        return "INSUFFICIENT" in r.stdout and "FAIL" not in r.stdout.split("INSUFFICIENT")[-1][:20]
    finally:
        os.unlink(path)


def verdict_coverage_guard():
    """给 cohort_verdict 一个只覆盖 5 天的数据文件，必须被拒（即使 --force）。"""
    import tempfile
    c = json.load(open(os.path.join(KB, "cohorts/2026-12.json"), encoding="utf-8"))
    pages = [{"page": "https://www.anaricharge.com" + u, "impressions": 60,
              "clicks": 2, "position": 6} for u in c["primary_group"]["pages"]]
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"window": {"start": "2026-12-13", "end": "2026-12-17"}, "pages": pages}, f)
        path = f.name
    try:
        r = subprocess.run(["python3", "scripts/knowledge/cohort_verdict.py", "--gsc", path, "--force", "--ignore-execution"],
                           cwd=WS, capture_output=True, text=True, timeout=120)
        return "window_coverage" in r.stdout and "判定：**PASS**" not in r.stdout
    finally:
        os.unlink(path)


def main():
    cases = []

    # 1) 缺 falsifier
    c = good_card(); c.pop("falsifier")
    cases.append(("缺 falsifier 应失败", run_validate([c]) != 0))

    # 2) skill_target 不存在
    c = good_card(); c["skill_target"] = ["no-such-skill"]
    cases.append(("skill_target 不存在应失败", run_validate([c]) != 0))

    # 3) 重复 id
    c1, c2 = good_card("dup_probe"), good_card("dup_probe")
    cases.append(("同 id 重复应失败", run_validate([c1, c2]) != 0))

    # 4) 缺 source.role
    c = good_card(); c["source"].pop("role")
    cases.append(("缺 source.role 应失败", run_validate([c]) != 0))

    # 5) 某域只有战术卡（无 core_frame）→ 分层检查应失败
    only_tac = [good_card("layer_probe_tac", domain="ads", role="tactical_supplement")]
    cases.append(("域缺 core_frame 应失败（--layers）", run_validate(only_tac, layers=True) != 0))

    # 6) 正常卡应通过
    cases.append(("正常卡应通过", run_validate([good_card("probe_valid")]) == 0))

    # 7) 冲突扫描：注入「旧口径」应被抓到
    cases.append(("冲突扫描能抓到旧口径", conflict_probe(expect_hit=True)))

    # 8) 冲突扫描：带更正标记的行应被豁免（否则写更正也会被自己抓）
    cases.append(("更正标记行应豁免", conflict_probe(expect_hit=False)))

    # 9) 执行脚本引用的路径必须都存在（12-13 当天不能因为路径错而失败）
    cases.append(("execute_cohort 引用路径都存在", exec_script_paths_ok()))

    # 10) 队列判定脚本：PASS / FAIL 两条路径必须可复现
    cases.append(("cohort_verdict PASS 路径", verdict_probe(clicks_each=1, expect="PASS")))
    cases.append(("cohort_verdict FAIL 路径", verdict_probe(clicks_each=0, expect="FAIL")))

    # 11) 判定窗口守卫：未到判定日必须拒绝出 PASS/FAIL
    cases.append(("cohort_verdict 未到期拒绝判定", verdict_window_guard()))
    cases.append(("cohort_verdict 阈值下一档判 INSUFFICIENT", verdict_insufficient_band()))
    cases.append(("cohort_verdict 方向读数允许 7 天窗口", verdict_directional_partial_window()))

    # 12) 数据窗口不足时必须拒绝判定（--force 也不能绕过）
    cases.append(("cohort_verdict 拒收不完整窗口", verdict_coverage_guard()))

    # 13) 文档计数检查器必须能跑通（真值一致时 exit 0）
    _dc = subprocess.run(["python3", "scripts/knowledge/doc_counts_check.py"],
                         cwd=WS, capture_output=True, text=True, timeout=60)
    cases.append(("doc_counts_check 一致", _dc.returncode == 0))

    # 14) safe_edit 必须能识别「未匹配」并失败（防假 ✅）
    import tempfile as _tf
    with _tf.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as _f:
        _f.write("alpha\n"); _p = _f.name
    _r1 = subprocess.run(["python3", "scripts/knowledge/safe_edit.py", _p, "--old", "alpha", "--new", "ALPHA"],
                         cwd=WS, capture_output=True, text=True, timeout=60)
    _r2 = subprocess.run(["python3", "scripts/knowledge/safe_edit.py", _p, "--old", "zzz", "--new", "ZZZ"],
                         cwd=WS, capture_output=True, text=True, timeout=60)
    _ok = _r1.returncode == 0 and _r2.returncode == 1 and "ALPHA" in open(_p, encoding="utf-8").read()
    os.unlink(_p)
    cases.append(("safe_edit 防假✅", _ok))

    # 15) 口径体检脚本可运行且无阻断项
    _pf = subprocess.run(["python3", "scripts/knowledge/kpi_preflight.py"],
                         cwd=WS, capture_output=True, text=True, timeout=180)
    cases.append(("kpi_preflight 无阻断项", _pf.returncode == 0))

    # 12) verify 判定逻辑自检
    r = subprocess.run(["python3", "scripts/knowledge/verify.py", "--selftest"],
                       cwd=WS, capture_output=True, text=True, timeout=120)
    cases.append(("verify 判定逻辑 3/3", r.returncode == 0))

    ok = True
    for name, passed in cases:
        print(f"  {'✅' if passed else '❌'} {name}")
        ok = ok and passed
    print(f"\n  {'✅ 全部按预期' if ok else '❌ 有用例未按预期'}（{sum(1 for _, p in cases if p)}/{len(cases)}）")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
