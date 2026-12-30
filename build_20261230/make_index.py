#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成手机端竖屏滑动预览页 index.html。"""

import glob
import json
import os
import sys
from urllib.parse import quote

d = sys.argv[1]
data = json.load(open(os.path.join(d, "content_20261230.json"), encoding="utf-8"))
imgs = sorted(f for f in os.listdir(d) if f.endswith(".png"))

cards = []
for i, f in enumerate(imgs, 1):
    cards.append(
        '  <section class="s"><img src="%s" alt="第%d页"><span class="n">%02d / %02d</span></section>'
        % (quote(f), i, i, len(imgs)))

html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>%s</title>
<style>
  * { margin:0; padding:0; box-sizing:border-box; }
  html,body { background:#0b1220; color:#e8eef6; font-family:"Noto Sans CJK SC","PingFang SC",sans-serif; }
  body { scroll-snap-type:y mandatory; overflow-y:scroll; height:100vh; }
  .s { position:relative; height:100vh; display:flex; align-items:center;
       justify-content:center; scroll-snap-align:center; }
  .s img { max-height:100%%; max-width:100%%; width:auto; height:100%%; object-fit:contain; display:block; }
  .n { position:absolute; right:14px; bottom:14px; font-size:12px; letter-spacing:1px;
       color:#f2c04d; background:rgba(11,18,32,.55); padding:3px 8px; border-radius:10px; }
  header { position:fixed; top:0; left:0; right:0; padding:10px 14px; font-size:12px;
           color:#8e9bb0; background:linear-gradient(#0b1220cc,#0b122000); pointer-events:none; }
</style>
</head>
<body>
<header>%s &nbsp;·&nbsp; 上下滑动查看</header>
%s
</body>
</html>
""" % (data["deck_title"].replace("\n", ""), data["date_cn"], "\n".join(cards))

open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(html)
print("index.html ->", len(imgs), "张")
