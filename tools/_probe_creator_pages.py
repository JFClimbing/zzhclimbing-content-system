#!/usr/bin/env python3
"""诊断用：把创作者中心三个数据页的正文抓成 txt，供人工比对粉丝口径。

输出:
  data/_probe_overview.txt
  data/_probe_fans.txt
  data/_probe_content.txt
"""
import json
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

PAGES = [
    ("overview", "https://creator.douyin.com/creator-micro/data-center/overview"),
    ("fans", "https://creator.douyin.com/creator-micro/data-center/fans"),
    ("content", "https://creator.douyin.com/creator-micro/data-center/content"),
]


def norm(t):
    return re.sub(r"[ \t\r\n\u00a0]+", " ", t or "")


def main():
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            USER_DATA, channel=CHANNEL, headless=False,
            viewport=None, args=["--start-maximized"])
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.set_default_timeout(60000)

        for name, url in PAGES:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=90000)
                time.sleep(10)
                # 等异步图表/表格渲染，多滚几次
                for _ in range(4):
                    page.mouse.wheel(0, 500)
                    time.sleep(1.2)
                txt = norm(page.inner_text("body"))
                out = os.path.join(DATA, "_probe_%s.txt" % name)
                with open(out, "w", encoding="utf-8") as f:
                    f.write(txt)
                print("📄 %s len=%d -> %s" % (name, len(txt), out))
                # 粘性打印含粉丝的片段长度
                hits = [m for m in re.finditer(r"粉丝", txt)]
                print("   粉丝出现次数:", len(hits))
            except Exception as e:
                print("❌ %s: %s" % (name, e))

        ctx.close()


if __name__ == "__main__":
    main()
