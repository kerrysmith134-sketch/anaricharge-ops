#!/usr/bin/env python3
"""reddit_comment.py — 用 WebBridge 浏览器发 Reddit 无链接评论（old.reddit 表单）。

为什么走 old.reddit：新版 UI 的评论提交按钮不暴露给可操作元素，`setValue` 写入后表单仍判
「此字段必填」，Cmd+Enter / Tab 都到不了提交按钮（2026-11-26 实测）。old.reddit 是普通
`textarea[name=text]` + `button.save`，稳定可写。

## 用法
  python3 scripts/social/reddit_comment.py --thread <url> --text-file draft.txt        # 预检（默认）
  python3 scripts/social/reddit_comment.py --thread <url> --text-file draft.txt --post # 提交

## 退出码
  0 成功 / 2 参数或正文问题 / 3 已存在同文（防重复） / 4 未登录（不猜密码，不做任何提交）
  5 提交后页面未出现正文（结果不确定，请人工核一次，不要重发）

## 边界
- 只在 WebBridge 那个浏览器里工作。若 Reddit 只登录在 Edge，本脚本会以 4 退出；
  那条路径需要 macOS 辅助功能（cua）手动驱动，见 08-execution/social/2026-11-27-dispatch.md。
- 默认 dry-run；`--post` 才提交（R6：不可逆动作）。
- 只发纯文本、无链接（养号期规则）。
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "browser"))
from wb import WB  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thread", required=True, help="reddit 帖子 URL")
    ap.add_argument("--text-file", required=True)
    ap.add_argument("--post", action="store_true")
    ap.add_argument("--session", default="p6rd")
    a = ap.parse_args()

    text = open(a.text_file, encoding="utf-8").read().strip()
    if len(text.split()) < 20:
        print("正文过短（<20 词），拒绝"); return 2
    if "http://" in text or "https://" in text:
        print("正文含链接：养号期只发无链接评论，拒绝"); return 2

    wb = WB(session=a.session, timeout=180)
    wb.nav(a.thread, new_tab=True, group_title="ANARI-接管")
    time.sleep(7)

    if not wb.eval("return !!document.querySelector('a[href*=\"/logout\"]')"):
        print("WebBridge 浏览器未登录 Reddit（无 logout 链接）→ 未提交任何内容")
        print("若 Reddit 登录在 Edge：请用 cua 流程（old.reddit 表单 + 新版 UI 复核）")
        return 4

    if text.splitlines()[0][:40] in (wb.text() or ""):
        print("页面上已有相同开头，疑似重复 → 未提交"); return 3

    ta = wb.eval("""
     const t=document.querySelector('textarea[name=text]');
     if(!t) return null;
     const r=t.getBoundingClientRect(); return JSON.stringify({w:Math.round(r.width),h:Math.round(r.height)});
    """)
    if not ta:
        print("找不到评论框（old.reddit 表单可能未渲染）→ 未提交"); return 4

    print("target textarea:", ta)
    if not a.post:
        print("dry-run：正文 %d 词，未提交" % len(text.split())); return 0

    ok = wb.eval("""
     const t=document.querySelector('textarea[name=text]');
     if(!t) return 'no-textarea';
     t.focus(); t.value = %s; t.dispatchEvent(new Event('input',{bubbles:true}));
     const f=t.closest('form'); const b=f?f.querySelector('button.save'):null;
     if(!b) return 'no-save';
     b.click(); return 'clicked';
    """ % __import__("json").dumps(text))
    print("submit:", ok)
    time.sleep(8)

    wb.nav(a.thread, new_tab=False)
    time.sleep(6)
    body = wb.text() or ""
    if text.splitlines()[0][:40] not in body:
        print("页面未出现正文：结果不确定，请人工核一次，不要重发"); return 5

    perma = wb.eval("""
     const cs=[...document.querySelectorAll('.thing.comment')];
     const me=cs.find(c=>(c.innerText||'').includes(%s));
     if(!me) return '';
     const l=[...me.querySelectorAll('a')].map(x=>x.getAttribute('href')||'').find(h=>/\\/comments\\/.*\\/comment\\//.test(h));
     return l||'';
    """ % __import__("json").dumps(text.splitlines()[0][:40]))
    print("published:", perma or "(permalink 未解析，但正文已在页面)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
