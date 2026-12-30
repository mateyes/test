#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""短文导出：读 content JSON，写 UTF-8 TXT 与 DOCX（供转 .doc）。"""

import json
import os
import sys

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn


def main():
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    art = data["article"]
    base = "%s_%s" % (data["date"], art["title"])

    txt = os.path.join(out, base + ".txt")
    with open(txt, "w", encoding="utf-8") as f:
        f.write(art["title"] + "\n\n" + art["body"] + "\n")

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Noto Sans CJK SC"
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Noto Sans CJK SC")

    h = doc.add_paragraph()
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = h.add_run(art["title"])
    r.font.size = Pt(20)
    r.font.bold = True
    r.font.name = "Noto Sans CJK SC"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Noto Sans CJK SC")
    r.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    h.paragraph_format.space_after = Pt(14)

    for para in art["body"].split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.6
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(para)
        r.font.size = Pt(12)
        r.font.name = "Noto Sans CJK SC"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Noto Sans CJK SC")

    cp = doc.core_properties
    cp.title = art["title"]
    cp.subject = ""
    cp.author = ""
    cp.comments = ""
    cp.keywords = ""
    cp.category = ""
    cp.last_modified_by = ""

    docx_path = os.path.join(out, base + ".docx")
    doc.save(docx_path)
    print(txt)
    print(docx_path)


if __name__ == "__main__":
    main()
