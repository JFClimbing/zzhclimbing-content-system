#!/usr/bin/env python3
"""诊断用：抓创作者中心首页（数据总览）全文 + 截图。

输出:
  data/_probe_home.txt
  data/_probe_home.png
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
        time.sleep(14)
        for _ in range(3):
            page.mouse.wheel(0, 500)
            time.sleep(1.0)
        txt = norm(page.inner_text("body"))
        with open(os.path.join(DATA, "_probe_home.txt"), "w", encoding="utf-8") as f:
            f.write(txt)
        page.screenshot(path=os.path.join(DATA, "_probe_home.png"), full_page=True)
        print("home len:", len(txt))
        ctx.close()


if __name__ == "__main__":
    main()
