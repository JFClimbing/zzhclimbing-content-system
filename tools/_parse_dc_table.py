#!/usr/bin/env python3
"""把 data/_probe_dc_table.txt 里「投稿列表」15 列表格解析成 JSON。

输出: data/dy_dc_table_2026-10-19.json
"""
import io
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError, OSError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
SRC = os.path.join(DATA, "_probe_dc_table.txt")
DST = os.path.join(DATA, "dy_dc_table_2026-10-19.json")

HEADER = ['作品名称', '发布时间', '审核状态', '播放量', '完播率', '5s完播率',
          '封面点击率', '2s跳出率', '平均播放时长', '点赞量', '分享量', '评论量',
          '收藏量', '主页访问量', '粉丝增量', '操作']


def main():
    rows = []
    in_table = False
    with io.open(SRC, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("-- table"):
                in_table = True
                continue
            if line.startswith("===") or not line.strip():
                in_table = False
                continue
            if not in_table or " | " not in line:
                continue
            cells = [c.strip() for c in line.split(" | ")]
            if cells == HEADER:
                continue
            if len(cells) == len(HEADER):
                item = dict(zip(HEADER, cells))
            elif len(cells) == len(HEADER) - 1:
                # 数据行：作品名称单元格把「发布时间」也吞进去了
                m_time = re.search(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\s*([^|]*)$",
                                   cells[0])
                if not m_time:
                    continue
                first = cells[0][:m_time.start()].strip()
                publish = m_time.group(1) + " " + m_time.group(2).strip()
                item = dict(zip(HEADER[2:], cells[1:]))
                item['作品名称'] = first
                item['发布时间'] = publish
            else:
                continue
            # 标题清洗：去掉长正文，保留首段
            raw_title = item['作品名称']
            m = re.match(r"^(.{2,40}?)\s+(?:首先|Grigri家族|ATC名字|教你|先说一句|之前一直|很多新手)", raw_title)
            item['title_short'] = m.group(1) if m else raw_title[:30]
            rows.append(item)
    # 同一张表在「投稿列表」和「投稿作品」tab 各出现一次 → 按标题去重
    seen = set()
    uniq = []
    for r in rows:
        key = r['作品名称'][:20]
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    rows = uniq
    out = {"at": "2026-10-19T11:45+08:00",
           "source": "creator.douyin.com 数据中心 > 投稿列表（headless 只读）",
           "header": HEADER, "rows": rows}
    with io.open(DST, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("saved", DST, "rows:", len(rows))
    for r in rows:
        print("%-28s 播放 %-7s 主页访问 %-5s 粉丝增量 %s" % (
            r['title_short'], r['播放量'], r['主页访问量'], r['粉丝增量']))


if __name__ == "__main__":
    main()
