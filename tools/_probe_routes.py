#!/usr/bin/env python3
"""诊断用：试探创作者中心各候选「数据总览」路由，输出标题+正文长度+前 200 字。

输出: data/_probe_routes.txt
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

CANDIDATES = [
    "https://creator.douyin.com/creator-micro/home",
    "https://creator.douyin.com/creator-micro/data-center/overview",
    "https://creator.douyin.com/creator-micro/data-center/home",
    "https://creator.douyin.com/creator-micro/data-center/dashboard",
    "https://creator.douyin.com/creator-micro/data-center/fans",
    "https://creator.douyin.com/creator-micro/data-center/works",
]


def norm(t):
    return re.sub(r"[ \t\r\n\u00a0]+", " ", t or "")


def main():
    lines = []
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            USER_DATA, channel=CHANNEL, headless=False,
            viewport=None, args=["--start-maximized"])
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.set_default_timeout(60000)

        for url in CANDIDATES:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                time.sleep(9)
                txt = norm(page.inner_text("body"))
                title = page.title()
                has = "粉丝" in txt
                lines.append("URL %s" % url)
                lines.append("  title=%s len=%d 含粉丝=%s" % (title, len(txt), has))
                lines.append("  head=%s" % txt[:220])
                lines.append("")
                print("检查 %-70s len=%d 含粉丝=%s" % (url, len(txt), has))
            except Exception as e:
                lines.append("URL %s  ERR %s" % (url, e))
                print("ERR", url, e)

        with open(os.path.join(DATA, "_probe_routes.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        ctx.close()


if __name__ == "__main__":
    main()
