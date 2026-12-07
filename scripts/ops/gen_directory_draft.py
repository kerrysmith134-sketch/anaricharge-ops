#!/usr/bin/env python3
"""gen_directory_draft.py — 触发式 workflow 的产出：一份"目录/表单提交"草稿（不外发）

由 wf-trigger-outreach（outreach_actions < 40）调用。
选目标：marketing-outbound 历史表单草稿里"可提交但未提交"的入口（去重），
只写草稿，谁提交、什么时候提交由人决定（R6）。
"""
import datetime as dt
import json
import os
import re

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DRAFTS = os.path.join(WS, "08-execution/marketing-outbound")
OUT = os.path.join(DRAFTS, "%s-auto-directory-draft.md" % dt.date.today().isoformat())

# 已知可提交入口（来自 2026-11-13 表单清单；只列"投稿/目录"类，不列媒体观点稿）
TARGETS = [
    ("EE Power", "https://eepower.com/write-for-us/"),
    ("CE Energy News", "https://ceenergynews.com/contact/"),
    ("Balkan Green Energy News", "https://balkangreenenergynews.com/contact/"),
    ("EVreporter (India)", "https://evreporter.com/contact/"),
    ("IE Kenya", "https://iekenya.org/contact/"),
]

def submitted_urls():
    seen = set()
    for root, _d, files in os.walk(os.path.join(WS, "ops")):
        for f in files:
            if f.endswith((".json", ".jsonl")):
                try:
                    t = open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
                except Exception:
                    continue
                for u in re.findall(r"https?://[^\s\")]+", t):
                    seen.add(u.rstrip("/"))
    return seen

def main():
    done = submitted_urls()
    todo = [(n, u) for n, u in TARGETS if u.rstrip("/") not in done]
    lines = ["# 自动草稿 · 目录/表单提交（%s）" % dt.date.today().isoformat(), "",
             "> 由 wf-trigger-outreach 生成（外联动作 <40）。**只是草稿：没有提交任何东西。**",
             "> 提交前：R6 授权 + channel_lock + 抑制检查 + 24h 去重；提交后把回执 URL 记进 ops/outreach-ledger.jsonl。", ""]
    if not todo:
        lines.append("当前没有未提交的已知目录入口（全部已投或已记录）。下一步：找新的目录/协会入口。")
    else:
        for n, u in todo[:3]:
            lines += ["## " + n, "- 入口：" + u,
                      "- 提交内容要点（只用已核实事实）：公司 Shenzhen Anari Energy Co., Ltd.（品牌 Anari Energy），"
                      "直流快充 60–480 kW / 分体式 360–960 kW / 液冷 BESS 120/261/418 kWh；22 国 100+ 客户；",
                      "- 链接（白名单内）：https://www.anaricharge.com/products/ · https://www.anaricharge.com/cases/",
                      "- 拒绝付费收录；只接受免费目录/供应商列表。", ""]
    os.makedirs(DRAFTS, exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(lines))
    print(OUT)

if __name__ == "__main__":
    main()
