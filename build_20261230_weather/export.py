#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""格式转换与派生：pptx -> ppt/pdf，docx -> doc，pdf -> 每页 PNG，生成 index.html。"""

import json
import os
import re
import subprocess
import sys
from urllib.parse import quote

d = sys.argv[1]
data = json.load(open(os.path.join(d, "content_20261230.json"), encoding="utf-8"))
base = "%s_%s" % (data["date"], data["title"])


def soffice(*args):
    subprocess.run(["soffice", "--headless"] + list(args),
                   cwd=d, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


soffice("--convert-to", "pdf", "--outdir", ".", base + ".pptx")
soffice("--convert-to", "ppt:MS PowerPoint 97", "--outdir", ".", base + ".pptx")

art = data["article"]["title"]
soffice("--convert-to", "doc:MS Word 97", "--outdir", ".", "%s_%s.docx" % (data["date"], art))


def clean(t):
    t = t.replace("\n", "").replace("“", "").replace("”", "")
    return re.sub(r"[\\/:*?\"<>|]", "", t).strip("，")


for i, s in enumerate(data["slides"], start=1):
    tmp = os.path.join(os.path.abspath(d), "_tmp")
    subprocess.run(["pdftoppm", "-r", "150", "-png", "-f", str(i), "-l", str(i),
                    base + ".pdf", tmp], cwd=d, check=True)
    src = "%s-%02d.png" % (tmp, i)
    if not os.path.exists(src):
        src = "%s-%d.png" % (tmp, i)
    os.replace(src, os.path.join(os.path.abspath(d), "%02d_%s.png" % (i, clean(s["title"]))))

imgs = sorted(f for f in os.listdir(d) if f.endswith(".png"))
cards = "\n".join(
    '  <section class="s"><img src="%s" alt="第%d页"><span class="n">%02d / %02d</span></section>'
    % (quote(f), i, i, len(imgs)) for i, f in enumerate(imgs, 1))
html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>%s</title>
<style>
  *{margin:0;padding:0;box-sizing:border-box}
  html,body{background:#0a141f;color:#dce7f0;font-family:"Noto Sans CJK SC","PingFang SC",sans-serif}
  body{scroll-snap-type:y mandatory;overflow-y:scroll;height:100vh}
  .s{position:relative;height:100vh;display:flex;align-items:center;justify-content:center;scroll-snap-align:center}
  .s img{height:100%%;width:auto;max-width:100%%;object-fit:contain;display:block}
  .n{position:absolute;right:14px;bottom:14px;font-size:12px;letter-spacing:1px;color:#7fc9e8;
     background:rgba(10,20,31,.55);padding:3px 8px;border-radius:10px}
  header{position:fixed;top:0;left:0;right:0;padding:10px 14px;font-size:12px;color:#8fa2b5;
         background:linear-gradient(#0a141fcc,#0a141f00);pointer-events:none}
</style>
</head>
<body>
<header>%s &nbsp;·&nbsp; 上下滑动查看</header>
%s
</body>
</html>
""" % (data["deck_title"].replace("\n", ""), data["date_cn"], cards)
open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(html)
print("done:", base, len(imgs), "png")
