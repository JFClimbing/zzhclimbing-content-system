#!/usr/bin/env python3
"""诊断用：枚举创作者中心里所有 data-center 相关链接，找「数据总览/粉丝数据」真实路由。

输出:
  data/_probe_dc_links.txt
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

        links = page.evaluate("""
        () => [...document.querySelectorAll('a')].map(a => ({
            href: a.href, text: (a.innerText || '').replace(/\\s+/g, '')
        })).filter(x => x.href.includes('creator-micro'))
        """)
        lines = []
        seen = set()
        for l in links:
            key = (l["href"], l["text"])
            if key in seen:
                continue
            seen.add(key)
            lines.append("%-60s | %s" % (l["href"], l["text"]))
        with open(os.path.join(DATA, "_probe_dc_links.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print("links:", len(lines))
        for l in lines[:40]:
            print("  ", l)

        ctx.close()


if __name__ == "__main__":
    main()
