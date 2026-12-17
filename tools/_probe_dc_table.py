#!/usr/bin/env python3
"""诊断用：数据中心 /data-center/content 的「投稿分析」tabs，抓 15 列作品表（含主页访问量/粉丝增量）。

输出:
  data/_probe_dc_table.txt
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
CONTENT = "https://creator.douyin.com/creator-micro/data-center/content"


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


TABLE_JS = """
() => {
  const out = [];
  for (const table of document.querySelectorAll('table')) {
    const rows = [];
    for (const tr of table.querySelectorAll('tr')) {
      const cells = [...tr.querySelectorAll('th,td')].map(c => (c.innerText || '').replace(/\\s+/g, ' ').trim());
      if (cells.length) rows.push(cells);
    }
    if (rows.length) out.push(rows);
  }
  return out;
}
"""


def main():
    out = []
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            USER_DATA, channel=CHANNEL, headless=False,
            viewport=None, args=["--start-maximized"])
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.set_default_timeout(60000)
        page.goto(CONTENT, wait_until="domcontentloaded", timeout=90000)
        time.sleep(14)

        for tab in ["投稿分析", "投稿列表", "投稿作品"]:
            r = click_text(page, tab)
            time.sleep(8)
            tables = page.evaluate(TABLE_JS)
            txt = norm(page.inner_text("body"))
            out.append("=== tab=%s click=%s tables=%d len=%d ===" % (tab, r, len(tables), len(txt)))
            for ti, rows in enumerate(tables):
                out.append("-- table %d rows=%d --" % (ti, len(rows)))
                for row in rows[:12]:
                    out.append(" | ".join(row))
            if not tables:
                out.append(txt[:1200])
            out.append("")

        # 也记录所有含「粉丝增量」的元素文本邻居，便于定位
        probe = page.evaluate("""
        () => {
          const body = document.body.innerText || '';
          return {has_fans_delta: body.includes('粉丝增量'),
                  has_profile_visit: body.includes('主页访问量'),
                  len: body.length};
        }
        """)
        out.append("probe: %s" % probe)

        with open(os.path.join(DATA, "_probe_dc_table.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(out))
        print("probe:", probe)
        print("written _probe_dc_table.txt")
        ctx.close()


if __name__ == "__main__":
    main()
