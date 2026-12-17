#!/usr/bin/env python3
"""诊断用：在创作者中心「数据中心」页点开 数据总览 / 粉丝数据，抓正文。

输出:
  data/_probe_dc_overview.txt
  data/_probe_dc_fans.txt
  data/_probe_dc_nav.txt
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
START = "https://creator.douyin.com/creator-micro/data-center/content"


def norm(t):
    return re.sub(r"[ \t\r\n\u00a0]+", " ", t or "")


def click_by_text(page, texts):
    js = """
    (texts) => {
      const norm = (s) => (s || '').replace(/\\s+/g, '');
      const all = [...document.querySelectorAll('a,button,div,span,li,p')];
      const hit = all.find(e => texts.includes(norm(e.innerText)) && e.offsetParent !== null);
      if (!hit) return {ok:false};
      hit.click();
      return {ok:true, tag:hit.tagName, text:norm(hit.innerText)};
    }
    """
    try:
        return page.evaluate(js, texts)
    except Exception as e:
        return {"ok": False, "err": str(e)}


def main():
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            USER_DATA, channel=CHANNEL, headless=False,
            viewport=None, args=["--start-maximized"])
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.set_default_timeout(60000)

        page.goto(START, wait_until="domcontentloaded", timeout=90000)
        time.sleep(15)

        # 记录所有可能的数据页 tab
        nav = page.evaluate("""
        () => {
          const norm = (s) => (s || '').replace(/\\s+/g, '');
          return [...document.querySelectorAll('a,button,div,span,li')]
            .filter(e => e.offsetParent !== null)
            .map(e => norm(e.innerText))
            .filter(t => t && t.length <= 8 &&
              (t.includes('数据') || t.includes('粉丝') || t.includes('总览') || t.includes('作品')))
            .slice(0, 60);
        }
        """)
        with open(os.path.join(DATA, "_probe_dc_nav.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(nav))
        print("nav candidates:", nav[:30])

        # 点「数据总览」
        r = click_by_text(page, ["数据总览"])
        print("click 数据总览:", r)
        time.sleep(10)
        for _ in range(3):
            page.mouse.wheel(0, 600)
            time.sleep(1.0)
        txt1 = norm(page.inner_text("body"))
        with open(os.path.join(DATA, "_probe_dc_overview.txt"), "w", encoding="utf-8") as f:
            f.write(txt1)
        print("overview len:", len(txt1))

        # 点「粉丝数据」（可能在同页下方或侧栏）
        r2 = click_by_text(page, ["粉丝数据", "粉丝"])
        print("click 粉丝:", r2)
        time.sleep(10)
        for _ in range(3):
            page.mouse.wheel(0, 600)
            time.sleep(1.0)
        txt2 = norm(page.inner_text("body"))
        with open(os.path.join(DATA, "_probe_dc_fans.txt"), "w", encoding="utf-8") as f:
            f.write(txt2)
        print("fans len:", len(txt2))

        ctx.close()


if __name__ == "__main__":
    main()
