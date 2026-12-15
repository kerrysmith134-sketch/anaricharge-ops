#!/usr/bin/env python3
"""li_post.py — LinkedIn 公司页发帖与首评（WebBridge + 登录态）。

为什么有这个脚本：2026-11-23 的发布流程是手工摸出来的（showcase 管理后台 → Create →
Start a post → 提交按钮文字是 Comment 不是 Submit → 新版编辑器是 tiptap 要用
execCommand insertText），不落成脚本下次还要再摸一遍。

## 用法
  # 1) 发帖（默认 dry-run，只填不发）
  python3 scripts/social/li_post.py post --text-file draft.txt
  python3 scripts/social/li_post.py post --text-file draft.txt --post

  # 2) 给刚发的帖子补首评（外链只放这里）
  python3 scripts/social/li_post.py comment \
      --url https://www.linkedin.com/feed/update/urn:li:activity:XXXX/ \
      --text-file comment.txt --post

  # 3) 复核（读页面，不看脚本自述）
  python3 scripts/social/li_post.py check \
      --url https://www.linkedin.com/feed/update/urn:li:activity:XXXX/ \
      --snippet "Twelve DC units"

## 安全
- 默认 dry-run；只有显式 --post 才提交（R6：不可逆动作）。
- 发布前后校验作者必须是公司页（showcase），否则 abort —— 2026-11-22 用户明确
  「用公司 showcase 页发，不要用我个人 linkedin」。
- 浏览器标签由 wb.py 的 atexit 自动关闭（R10）。
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "browser"))
from wb import WB  # noqa: E402

WS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SESSION = os.environ.get("LI_SESSION", "p6li")
COMPANY_ID = "80197505"
COMPANY_NAME = "Shenzhen Anari Energy Co., Ltd."
ADMIN = "https://www.linkedin.com/showcase/%s/admin/dashboard/" % COMPANY_ID


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def _open_create_menu(wb):
    return wb.eval("""
     const c=[...document.querySelectorAll('*')].filter(e=>((e.innerText||'').trim()==='Create'));
     if(!c.length) return 'NO_CREATE';
     const el=c[c.length-1];
     ['mouseover','mousedown','mouseup','click'].forEach(t=>el.dispatchEvent(new MouseEvent(t,{bubbles:true})));
     return 'menu_opened';
    """)


def _click_start_post(wb):
    return wb.eval("""
     const cands=[...document.querySelectorAll('a, li.org-menu__item')].filter(e=>((e.innerText||'').trim().startsWith('Start a post')));
     if(!cands.length) return 'NO_START_POST';
     const el=cands[0].tagName==='LI' ? (cands[0].querySelector('a')||cands[0]) : cands[0];
     ['mouseover','mousedown','mouseup','click'].forEach(t=>el.dispatchEvent(new MouseEvent(t,{bubbles:true})));
     return 'clicked';
    """)


def cmd_post(args):
    text = _read(args.text_file)
    wb = WB(session=SESSION, timeout=180)
    wb.nav(ADMIN, new_tab=True, group_title="ANARI-接管")
    time.sleep(7)
    try:
        _title, _url = wb.title() or "", wb.url() or ""
    except Exception as e:  # tab 被并行会话关掉时重开一次
        time.sleep(3)
        wb.nav(ADMIN, new_tab=True, group_title="ANARI-接管")
        time.sleep(6)
        _title, _url = wb.title() or "", wb.url() or ""
    if "Company Page Admin" not in _title and "admin" not in _url:
        print(json.dumps({"status": "blocked",
                          "reason": "未进入公司页管理后台 —— WebBridge 的 LinkedIn 会话已失效；"
                                    "请改用 Edge + cua（见 08-execution/social/EDGE-PLAYBOOK.md §9），不要重登 WebBridge",
                          "url": wb.url()}, ensure_ascii=False))
        return 2
    print("menu:", _open_create_menu(wb))
    time.sleep(2)
    print("start:", _click_start_post(wb))
    # LinkedIn 的 composer 有时要 6–10 秒才渲染；固定 sleep(4) 会读到空 dialog（2026-12-01 实测）
    author = ""
    for _ in range(20):
        author = wb.eval("""
         const d=document.querySelector('[role=dialog]');
         return d ? (d.innerText||'').split('\\n').slice(0,4).join(' | ') : 'NO_DIALOG';
        """) or ""
        if COMPANY_NAME in author or "Post to Anyone" in author:
            break
        time.sleep(1)
    print("dialog head:", author)
    if COMPANY_NAME not in (author or ""):
        print(json.dumps({"status": "aborted", "reason": "作者不是公司页：%s" % author}, ensure_ascii=False))
        return 3
    # composer 出现后编辑器还要再渲染一会儿（2026-12-02 实测：dialog 已出、editor 仍是 NO_EDITOR）
    for _ in range(15):
        n = wb.eval("""
         return [...document.querySelectorAll('[contenteditable=true]')].filter(e=>e.getBoundingClientRect().height>20).length;
        """)
        if (n or 0) > 0:
            break
        time.sleep(1)
    ins = wb.eval("""
     const eds=[...document.querySelectorAll('[contenteditable=true]')].filter(e=>e.getBoundingClientRect().height>20);
     if(!eds.length) return 'NO_EDITOR';
     const el=eds[0]; el.focus();
     document.execCommand('insertText', false, %s);
     el.dispatchEvent(new InputEvent('input',{bubbles:true}));
     return 'chars:'+el.innerText.length;
    """ % json.dumps(text))
    print("insert:", ins)
    time.sleep(2)
    if not str(ins).startswith("chars:") or int(str(ins).split(":")[1]) < len(text) * 0.9:
        print(json.dumps({"status": "aborted", "reason": "编辑器写入不完整：%s" % ins}, ensure_ascii=False))
        return 4
    # 2026-12-03：1,414 字符的帖子发出去才发现超了 skill 目标（800–1,200）。
    # 长度闸：>1,200 警告；要发得显式 --long。
    if len(text) > 1200:
        print("⚠️ 正文 %d 字符，超过 skill 目标 1,200（建议先删一轮）" % len(text))
        if args.post and not getattr(args, "long", False):
            print("已拦截：如确实要发长文，加 --long 重跑。")
            return 7
    if not args.post:
        print(json.dumps({"status": "dry_run", "chars": len(text)}, ensure_ascii=False))
        return 0
    pr = wb.eval("""
     const b=[...document.querySelectorAll('button')].filter(x=>((x.innerText||'').trim()==='Post'));
     if(!b.length) return 'NO_POST_BTN';
     const el=b[b.length-1];
     if(el.disabled) return 'DISABLED';
     el.click(); return 'clicked';
    """)
    print("post:", pr)
    time.sleep(10)
    body = wb.text()
    ok = "Post successful" in body
    print(json.dumps({"status": "published" if ok else "unverified",
                      "toast": "Post successful" in body,
                      "first_line": text.splitlines()[0][:80]}, ensure_ascii=False))
    return 0 if ok else 5


def cmd_comment(args):
    text = _read(args.text_file)
    wb = WB(session=SESSION, timeout=180)
    wb.nav(args.url, new_tab=True, group_title="ANARI-接管")
    time.sleep(8)
    if "Phase" in text and "Phase" in (wb.text() or ""):
        pass
    ins = wb.eval("""
     const eds=[...document.querySelectorAll('div[contenteditable=true]')].filter(e=>e.getBoundingClientRect().width>100);
     if(!eds.length) return 'NO_EDITOR';
     const el=eds[0]; el.focus();
     document.execCommand('insertText', false, %s);
     el.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText',data:null}));
     return 'len:'+el.innerText.length;
    """ % json.dumps(text))
    print("insert:", ins)
    time.sleep(1.5)
    if not args.post:
        print(json.dumps({"status": "dry_run", "insert": ins}, ensure_ascii=False))
        return 0
    # 提交按钮的可见文字是 Comment（不是 Submit：那是消息组件且恒 disabled）
    r = wb.eval("""
     const e=document.querySelector('div[contenteditable=true]');
     let c=e, btn=null;
     for(let i=0;i<6&&c&&!btn;i++){ c=c.parentElement; if(!c) break;
       const bs=[...c.querySelectorAll('button')].filter(b=>((b.innerText||'').trim()==='Comment'));
       if(bs.length) btn=bs[0]; }
     if(!btn) return 'NO_COMMENT_BTN';
     if(btn.disabled) return 'DISABLED';
     btn.click(); return 'clicked';
    """)
    print("submit:", r)
    time.sleep(9)
    ok = text.splitlines()[0][:40] in (wb.text() or "")
    print(json.dumps({"status": "published" if ok else "unverified"}, ensure_ascii=False))
    return 0 if ok else 5


def cmd_check(args):
    wb = WB(session=SESSION, timeout=180)
    wb.nav(args.url, new_tab=True, group_title="ANARI-接管")
    time.sleep(8)
    body = wb.text() or ""
    ok = args.snippet in body
    link = wb.eval("""
     const a=[...document.querySelectorAll('a')].filter(x=>((x.getAttribute('href')||'')).includes('anaricharge.com'));
     return JSON.stringify(a.slice(0,2).map(x=>x.getAttribute('href')));
    """)
    print(json.dumps({"status": "ok" if ok else "missing", "snippet_found": ok,
                      "url": wb.url(), "links": link}, ensure_ascii=False))
    return 0 if ok else 6


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("post"); p.add_argument("--text-file", required=True); p.add_argument("--post", action="store_true"); p.add_argument("--long", action="store_true")
    c = sub.add_parser("comment"); c.add_argument("--url", required=True); c.add_argument("--text-file", required=True); c.add_argument("--post", action="store_true")
    k = sub.add_parser("check"); k.add_argument("--url", required=True); k.add_argument("--snippet", required=True)
    args = ap.parse_args()
    return {"post": cmd_post, "comment": cmd_comment, "check": cmd_check}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
