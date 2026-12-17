#!/usr/bin/env python3
"""诊断用：读单条作品数据页的「累计」涨粉量，并抓作品管理页里各作品的 work-detail ID。

输出:
  data/_probe_fans_tab.txt
"""
import os
import re
import sys
import time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError, OSError):
        pass

from playwright.sync_api import sync_playwright

CHANNEL = os.environ.get("DSH_BROWSER_CHANNEL") or (
    "msedge" if os.name == "nt" else "chrome")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
USER_DATA = os.path.join(ROOT, ".auth-edge")
NEW_VIDEO = ("https://creator.douyin.com/creator-micro/work-management/"
             "work-detail/7697612593750010802?enter_from=homepage")
MANAGE = "https://creator.douyin.com/creator-micro/content/manage"


def norm(t):
    return re.sub(r"[ \t\r\n\u00a0]+", " ", t or "")


def click_text(page, label):
    return page.evaluate("""
    (label) => {
      const norm = (s) => (s || '').replace(/\\s+/g, '');
      const els = [...document.querySelectorAll('div,span,a,button,li')]
        .filter(e => e.offsetParent !== null && norm(e.innerText) === label);
      if (!els.length) return {ok: false};
      els[0].click();
      return {ok: true, n: els.length};
    }
    """, label)


def main():
    out = []
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            USER_DATA, channel=CHANNEL, headless=False,
            viewport=None, args=["--start-maximized"])
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.set_default_timeout(60000)

        # 1) 新视频详情：默认(新增) -> 累计
        page.goto(NEW_VIDEO, wait_until="domcontentloaded", timeout=90000)
        time.sleep(12)
        t1 = norm(page.inner_text("body"))
        out.append("=== 新视频 默认tab ===")
        out.append(t1)
        out.append("")
        r = click_text(page, "累计")
        out.append("click 累计: %s" % r)
        time.sleep(5)
        t2 = norm(page.inner_text("body"))
        out.append("=== 新视频 累计tab ===")
        out.append(t2)
        out.append("")

        # 2) 作品管理页：找 work-detail 链接/ID
        page.goto(MANAGE, wait_until="domcontentloaded", timeout=90000)
        time.sleep(12)
        ids = page.evaluate("""
        () => {
          const html = document.documentElement.outerHTML;
          const ids = [...new Set([...html.matchAll(/work-detail\\/(\\d{6,})/g)].map(m => m[1]))];
          const attrs = [...new Set([...document.querySelectorAll('[data-id]')]
            .map(e => e.getAttribute('data-id')).filter(Boolean))];
          return {url_ids: ids.slice(0, 20), data_ids: attrs.slice(0, 20)};
        }
        """)
        out.append("=== 作品管理页 ID ===")
        out.append(str(ids))
        out.append("")

        with open(os.path.join(DATA, "_probe_fans_tab.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(out))
        print("ids:", ids)
        print("default tab len:", len(t1), "累计 len:", len(t2))
        ctx.close()


if __name__ == "__main__":
    main()
