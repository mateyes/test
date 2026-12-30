#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按页导出 PNG：从 PDF 以 150dpi 渲染，文件名取页面标题。"""

import json
import os
import re
import subprocess
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
pdf = sys.argv[2]
out = sys.argv[3]


def clean(t):
    t = t.replace("\n", "")
    t = t.replace("“", "").replace("”", "")
    t = re.sub(r"[\\/:*?\"<>|]", "", t)
    return t.strip("，")


for i, s in enumerate(data["slides"], start=1):
    tmp = os.path.join(out, "_tmp")
    subprocess.run(["pdftoppm", "-r", "150", "-png", "-f", str(i), "-l", str(i),
                    pdf, tmp], check=True)
    src = tmp + "-%d.png" % i if os.path.exists(tmp + "-%d.png" % i) else tmp + "-0%d.png" % i
    dst = os.path.join(out, "%02d_%s.png" % (i, clean(s["title"])))
    os.replace(src, dst)
    print(dst)
