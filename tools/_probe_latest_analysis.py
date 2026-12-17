#!/usr/bin/env python3
"""诊断用：从创作者中心首页点「查看分析」，抓最新作品的单条数据页（含粉丝增量/主页访问）。

输出:
  data/_probe_latest_analysis.txt
  data/_probe_latest_analysis.png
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
HOME = "https://creator.douyin.com/creator-micro/home"


def norm(t):
    return re.sub(r"[ \t\r\n\u00a0]+", " ", t or "")


def main():
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            USER_DATA, channel=CHANNEL, headless=False,
            viewport=None, args=["--start-maximized"])
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.set_default_timeout(60000)
        page.goto(HOME, wait_until="domcontentloaded", timeout=90000)
        time.sleep(12)

        # 找到「查看分析」并点击（可能在最新作品卡片里）
        clicked = page.evaluate("""
        () => {
          const norm = (s) => (s || '').replace(/\\s+/g, '');
          const els = [...document.querySelectorAll('div,span,a,button')]
            .filter(e => e.offsetParent !== null && norm(e.innerText) === '查看分析');
          if (!els.length) return {ok:false};
          els[0].click();
          return {ok:true, n: els.length};
        }
        """)
        print("click 查看分析:", clicked)
        time.sleep(12)

        # 可能开新标签页
        target = page
        if len(ctx.pages) > 1:
            target = ctx.pages[-1]
            print("新标签页:", target.url)

        for _ in range(3):
            target.mouse.wheel(0, 500)
            time.sleep(1.0)
        txt = norm(target.inner_text("body"))
        with open(os.path.join(DATA, "_probe_latest_analysis.txt"), "w", encoding="utf-8") as f:
            f.write(txt)
        try:
            target.screenshot(path=os.path.join(DATA, "_probe_latest_analysis.png"),
                              full_page=True)
        except Exception as e:
            print("screenshot err:", e)
        print("len:", len(txt), "url:", target.url)
        ctx.close()


if __name__ == "__main__":
    main()
