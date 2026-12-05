#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guards_selftest.py — 其它「只在异常时生效」的守卫，各写一条反例断言

## 背景
306–311 轮发现判定链三道「假闸」后总结出一条教训：
**任何只在异常时生效的守卫，必须同时写它的反例测试。**
本脚本补上判定链之外的四道：

1. 冻结期：`apply_cohort.py` 在冻结期内必须拒绝（exit≠0 + 提示冻结）
2. 演练开关：`execute_cohort.sh` 同时给 FREEZE_TODAY 和 --apply 必须拒绝
   （2026-12-02 事故形态：演练参数把 11 页写进生产）
3. 索引口径：`index_scope_check.py` 在最新审计为 partial 时必须 ❌
4. GEO 节奏：`geo_ai_layer.py` 距上次采样 <6.5 天必须⛔（不采样）

用法：python3 scripts/knowledge/guards_selftest.py
退出码：0 全过 / 1 有失败
"""
import glob, json, os, shutil, subprocess, sys, tempfile

WS = "/Users/kerrychu/anari-charge-website"
ok = 0
total = 0


def run(cmd, timeout=180, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    r = subprocess.run(cmd, cwd=WS, capture_output=True, text=True, timeout=timeout, env=e)
    return (r.returncode, (r.stdout or "") + (r.stderr or ""))


def check(name, cond, detail=""):
    global ok, total
    total += 1
    if cond:
        ok += 1
        print(f"  ✅ {name}")
    else:
        print(f"  ❌ {name}{(' — ' + detail) if detail else ''}")


def main():
    # 1) 冻结期内 apply_cohort 必须拒绝（今天 12-05 在冻结期 11-29~12-12）
    # 注意：不加 --apply 时是 dry-run，本就允许跑（exit 0）。冻结闸只在写生产时生效，
    # 所以必须用 --apply + --i-know-this-is-prod 才会走到冻结检查；冻结检查在任何写入之前。
    rc, out = run(["python3", "scripts/knowledge/apply_cohort.py", "--apply", "--i-know-this-is-prod"])
    check("冻结闸：冻结期内写生产必须拒绝",
          rc != 0 and ("冻结" in out), f"exit={rc}")

    # 2) 演练开关：FREEZE_TODAY + --apply 必须拒绝
    rc, out = run(["bash", "scripts/knowledge/execute_cohort.sh", "--apply", "--yes"],
                  env={"FREEZE_TODAY": "2026-12-13"})
    check("演练开关闸：FREEZE_TODAY + --apply 必须拒绝",
          rc != 0 and ("拒绝" in out or "FREEZE_TODAY" in out), f"exit={rc}")

    # 3) 索引口径：伪造一个更新的 partial 审计，必须 ❌
    fake = os.path.join(WS, "08-execution/tech/index-coverage-partial-guardtest.json")
    json.dump({"scope": "partial", "inspected": 5, "sitemap_urls": 328},
              open(fake, "w"), ensure_ascii=False)
    try:
        rc, out = run(["python3", "scripts/knowledge/index_scope_check.py", "--strict"], timeout=90)
        check("索引口径闸：最新为 partial 时必须报错", rc != 0 and "partial" in out, f"exit={rc}")
    finally:
        os.remove(fake)

    # 4) GEO 节奏：两种合法状态——①未到间隔→拒绝；②8 次协议已完成→守卫放行
    #    2026-12-05：第 8 次采样已由并行会话完成，协议 8/8 完成，节奏闸不再拦。
    rc, out = run(["python3", "scripts/metrics/geo_ai_layer.py", "--dry", "--ids", "Q01"], timeout=240)
    cad = run(["python3", "scripts/knowledge/geo_cadence.py"], timeout=90)[1]
    done = ("已完成" in cad) or ("8/8" in cad) or ("8 次采样已完成" in cad)
    check("GEO 节奏闸：未到间隔拒绝 / 协议完成放行",
          done or ("还不该采" in out) or ("采样节奏未到" in out),
          (cad[-60:] if done else out[-80:]).replace("\n", " "))

    print(f"\n  守卫反例自测：{ok}/{total} 通过")
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
