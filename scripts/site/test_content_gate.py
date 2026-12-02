#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_content_gate.py — content_gate.py 的回归测试（2026-11-25）

为什么有它：2026-11-24 发现门禁用**原始 HTML 字节**量 title/meta 长度，且把表格单元格
拼成一句话，导致 24 个线上页假阳性 + 1 条假 R1（`about.html`）。修完之后必须有测试锁住行为，
否则下一次改这个文件很容易又滑回去。

跑法：
    python3 scripts/site/test_content_gate.py
退出码：0 全过 / 1 有失败
"""
import html
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "content_gate.py")


def page(title, meta, body="<p>body</p>", h1=1, date=True):
    h1s = "".join("<h1>t</h1>" for _ in range(h1))
    dm = '<script type="application/ld+json">{"dateModified":"2026-11-25"}</script>' if date else ""
    return ('<!doctype html><html><head><title>%s</title>'
            '<meta name="description" content="%s">%s</head><body>%s%s</body></html>'
            % (title, meta, dm, h1s, body))


BODY_OK = "x" * 150  # 150 字符的 meta

CASES = []


def case(name, files, expect_exit, must_contain=(), must_not_contain=()):
    CASES.append({"name": name, "files": files, "exit": expect_exit,
                  "has": list(must_contain), "not_has": list(must_not_contain)})


# 1) 实体长度：&amp; 不能被算成 5 个字符（57 渲染长度应通过）
tit57 = "EU AFIR Compliance Guide 2026: 400 kW &amp; 2027 Card Mandate"
assert len(html.unescape(tit57)) == 57, len(html.unescape(tit57))
case("entity-decoded title passes", {"a.html": page(tit57, BODY_OK)}, 0)

# 2) 渲染后确实超长的 title 仍要被拦
case("decoded 63-char title blocked", {"b.html": page("A" * 60 + " &amp; x", BODY_OK)}, 1, ["[title]"])

# 3) 表格单元格不能被拼成「100+ Countries」（原文是 100+ customers in 22 countries）
table = ("<table><tr><td>Customers</td><td>100+</td></tr>"
         "<tr><td>Countries served</td><td>22</td></tr></table>")
case("table cells do not fabricate R1", {"c.html": page("Normal Title For The Table Test 2026", BODY_OK, table)}, 0)

# 4) 正文里真写 30 countries 必须拦（R1）
case("prose 30 countries blocked", {"d.html": page("Normal Title For The Claim Test 2026", BODY_OK, "<p>We serve 30 countries.</p>")},
     1, ["[R1]"])

# 5) 下架产品 / 竞品点名必须拦（R2）
case("delisted product + rival blocked", {"e.html": page("Normal Title For Product Test 2026", BODY_OK, "<p>Gaia and ABB.</p>")},
     1, ["[product]", "[R2]"])

# 6) 404 页不参与页面契约（title 可以短、可以没有 dateModified）
case("404 excluded from page contract", {"404.html": page("Page not found", BODY_OK, date=False)}, 0)

# 7) meta 越界仍要拦
case("meta too long blocked", {"f.html": page("Normal Title For Meta Test 2026 Edition", "y" * 165)}, 1, ["[meta]"])


def run_case(c):
    tmp = tempfile.mkdtemp(prefix="gate-case-")
    paths = []
    for name, content in c["files"].items():
        p = os.path.join(tmp, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        paths.append(p)
    r = subprocess.run([sys.executable, GATE] + paths, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    failed = 0
    for c in CASES:
        code, out = run_case(c)
        ok = code == c["exit"] and all(s in out for s in c["has"]) and not any(s in out for s in c["not_has"])
        print(("PASS  " if ok else "FAIL  ") + c["name"] + "  (exit=%d, want %d)" % (code, c["exit"]))
        if not ok:
            failed += 1
            print(out)
    print("\n%d/%d passed" % (len(CASES) - failed, len(CASES)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
