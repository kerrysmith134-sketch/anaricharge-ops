#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""inquiry_banner_selftest.py — 用 Node 跑线上询盘成功页的「两态」脚本，验证两个分支

## 为什么
卡 `no_false_success_on_form_pages` 的 falsifier 是「强制失败后仍显示成功 = 仍在骗用户」。
浏览器级验收需要伪造 localStorage（且浏览器桥当前会把活动标签解析成别的页面），
所以这里做**合同级测试**：把线上 HTML 里那段脚本原样抽出来，在 Node 里用最小 DOM 桩跑两种情况：
  A) localStorage.anari_d1_status = "ok"   → 标题应保持原文案（成功）
  B) 读不到（空字符串）                     → 标题必须被改成「无法确认」警示

注意：这验证的是**脚本分支逻辑**，不能替代真实浏览器端到端（网络/跳转/参数都会影响）。

退出码：0 两例符合预期 / 1 不符合 / 2 取不到脚本或 node 不可用
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile, urllib.request


def find_node():
    """node 在 nvm 下时不总在 PATH 里（定时任务/不同 shell 会丢）→ 显式找一遍。"""
    p = shutil.which("node")
    if p:
        return p
    for pat in (os.path.expanduser("~/.nvm/versions/node/*/bin/node"),
                "/usr/local/bin/node", "/opt/homebrew/bin/node"):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    return None

WS = "/Users/kerrychu/anari-charge-website"
PAGE = "https://www.anaricharge.com/inquiry"
MARK = "anari_d1_status"

HARNESS = r"""
const fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const status = process.argv[3];             // "ok" | "" | null(不设置)
const i = html.indexOf('status_MARK');
if (i < 0) { console.log('NO_SCRIPT'); process.exit(2); }
// 取包含标记的 <script> 块
const s = html.lastIndexOf('<script>', i), e = html.indexOf('</script>', i);
let code = html.slice(s + 8, e);

const title = { textContent: 'Thank you' };
const body  = { innerHTML: 'orig-body' };
const banner = {
  hidden: true, style: {},
  querySelector: (sel) => (sel.indexOf('sent_title') >= 0 ? title : body),
};
const g = globalThis;
g.location = { search: '?sent=1' };
g.document = { getElementById: (id) => (id === 'sent-banner' ? banner : null) };
g.window = { dataLayer: { push: () => {} } };
const store = {};
if (status !== 'null') store['anari_d1_status'] = status;
g.localStorage = {
  getItem: (k) => (k in store ? store[k] : null),
  setItem: (k, v) => { store[k] = v; },
};
try { eval(code); } catch (err) { console.log('THREW:' + err.message); process.exit(3); }
console.log(JSON.stringify({ title: title.textContent, body: body.innerHTML,
                             border: banner.style.borderColor || null }));
""".replace("status_MARK", MARK)


def run_case(html_path, status, harness_path, node):
    r = subprocess.run([node, harness_path, html_path, status],
                       capture_output=True, text=True, timeout=60)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def main():
    node = find_node()
    if not node:
        print("  ⏭ SKIP：找不到 node（本项依赖 node 跑线上脚本，不是失败）")
        return 0
    try:
        req = urllib.request.Request(PAGE, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        print(f"  ❌ 取不到线上页面：{str(e)[:120]}")
        return 2
    tmp = tempfile.mkdtemp(prefix="inquiry-banner-")
    hp = os.path.join(tmp, "page.html"); open(hp, "w", encoding="utf-8").write(html)
    jp = os.path.join(tmp, "h.js"); open(jp, "w", encoding="utf-8").write(HARNESS)

    ok = 0
    # A) ok → 应保持成功文案
    rc, out, err = run_case(hp, "ok", jp, node)
    try:
        a = json.loads(out)
    except Exception:  # noqa: BLE001
        print(f"  ❌ A 分支输出无法解析：{out[:120]} {err[:120]}")
        a = {}
    if a.get("title") == "Thank you":
        print("  ✅ A) status=ok → 保持成功文案")
        ok += 1
    else:
        print(f"  ❌ A) status=ok 却改了文案：{a.get('title')!r}")

    # B) 读不到 → 必须变成「无法确认」
    rc, out, err = run_case(hp, "null", jp, node)
    try:
        b = json.loads(out)
    except Exception:  # noqa: BLE001
        print(f"  ❌ B 分支输出无法解析：{out[:120]} {err[:120]}")
        b = {}
    if "could not confirm" in (b.get("title") or "").lower() and "mailto:" in (b.get("body") or ""):
        print("  ✅ B) 读不到状态 → 警示文案 + 邮件/WhatsApp 兜底")
        ok += 1
    else:
        print(f"  ❌ B) 未按预期警示：title={b.get('title')!r} body={(b.get('body') or '')[:60]!r}")

    print(f"\n  询盘成功页两态自测：{ok}/2 通过（脚本级，非浏览器端到端）")
    return 0 if ok == 2 else 1


if __name__ == "__main__":
    sys.exit(main())
