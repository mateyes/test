#!/usr/bin/env python3
"""读取 content_20261212.json，确定性渲染竖版 PPTX 与短文 DOCX（只排版，不生成事实）。"""

import json
import math
import os
import re
import shutil
import subprocess
import sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

BASE = "/workspace/github/mateyes/test/20261212"
CONTENT = os.path.join(BASE, "content_20261212.json")

FONT = "Noto Sans CJK SC"
W, H = 7.5, 13.333
M = 0.72
CW = W - 2 * M

INK = RGBColor(0x10, 0x2A, 0x22)
PAPER = RGBColor(0xFB, 0xF6, 0xEA)
CARD = RGBColor(0xFF, 0xFD, 0xF6)
CREAM = RGBColor(0xF7, 0xF1, 0xE3)
ACCENT = RGBColor(0xC4, 0x4E, 0x2C)
GOLD = RGBColor(0xC7, 0x9A, 0x4B)
GREEN = RGBColor(0x1D, 0x5B, 0x48)
MUTED = RGBColor(0x6F, 0x7E, 0x75)
HAIR = RGBColor(0xD9, 0xD0, 0xBB)
LIGHT = RGBColor(0xE8, 0xEF, 0xE6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

PAGE_TITLES = [
    "封面_一口鱼生",
    "事件_发烧两周",
    "档案_华支睾吸虫",
    "传播链_四环",
    "隐蔽_二十年",
    "误区_调料杀不死",
    "清单_高危",
    "应对_三件事",
    "结尾_鲜味边界",
]


def set_font(run, size, color, bold=False, spacing=None, italic=False):
    f = run.font
    f.name = FONT
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", FONT)
    if spacing is not None:
        rPr.set("spc", str(int(spacing * 100)))


def add_text(slide, x, y, w, h, text, size, color, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
             line_spacing=1.2, spacing=None, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    tf.auto_size = None
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        r = p.add_run()
        r.text = line
        set_font(r, size, color, bold, spacing, italic)
    return box


def add_rect(slide, x, y, w, h, fill, line=None, line_w=0.75, shape=MSO_SHAPE.RECTANGLE,
             radius=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    s.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    return s


def add_hline(slide, x, y, w, color=HAIR, width=0.75):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,
                                   Inches(x), Inches(y), Inches(x + w), Inches(y))
    c.line.color.rgb = color
    c.line.width = Pt(width)


def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def page_number(slide, idx, total, dark=False):
    add_text(slide, W - M - 1.1, H - 0.72, 1.1, 0.3, f"{idx:02d} / {total:02d}",
             10, CREAM if dark else MUTED, align=PP_ALIGN.RIGHT)


def footer(slide, note, idx, total):
    add_hline(slide, M, H - 1.78, CW, HAIR, 0.75)
    add_text(slide, M, H - 1.66, CW - 1.2, 0.42, note, 10, MUTED, line_spacing=1.1)
    page_number(slide, idx, total)


def header(slide, kicker, title, date_cn):
    add_rect(slide, M, 0.86, 0.15, 0.15, ACCENT)
    add_text(slide, M + 0.28, 0.78, 4.2, 0.32, kicker, 14, ACCENT, bold=True, spacing=1.6)
    add_text(slide, W - M - 1.5, 0.78, 1.5, 0.3, date_cn, 11, MUTED, align=PP_ALIGN.RIGHT)
    add_text(slide, M, 1.34, CW, 1.6, title, 38, INK, bold=True, line_spacing=1.22)
    add_hline(slide, M, 3.14, CW, HAIR, 1.0)


def bullets_block(slide, items, top=3.38, size=26, gap=0.26):
    y = top
    for i, t in enumerate(items, 1):
        add_text(slide, M, y + 0.05, 0.42, 0.34, f"{i:02d}", 12, ACCENT,
                 bold=True, spacing=0.6)
        lines = max(1, len(t.split("\n")))
        h = lines * (size * 1.35 / 72) + 0.06
        add_text(slide, M + 0.52, y, CW - 0.52, h, t, size, INK, line_spacing=1.35)
        y += h + gap
    return y


def slide_cover(prs, d, idx, total):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s, INK)
    # 装饰圆环
    for (x, y, dia, col) in [(3.4, -1.5, 6.2, RGBColor(0x28, 0x47, 0x3B)),
                             (5.0, 0.5, 3.4, RGBColor(0x33, 0x56, 0x48))]:
        o = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(dia), Inches(dia))
        o.fill.background()
        o.line.color.rgb = col
        o.line.width = Pt(1.0)
        o.shadow.inherit = False
    add_rect(s, 5.62, 2.30, 0.13, 0.13, GOLD)

    add_text(s, M + 0.18, 2.72, 5.4, 0.35, d["slides"][0]["kicker"], 15, GOLD,
             bold=True, spacing=2.2)
    add_hline(s, M + 0.18, 3.20, 1.45, GOLD, 1.0)
    add_text(s, M + 0.12, 3.46, 6.1, 2.9, d["slides"][0]["title"], 58, CREAM,
             bold=True, line_spacing=1.16)
    add_text(s, M + 0.18, 6.62, 5.8, 1.5, d["slides"][0]["subtitle"], 27,
             RGBColor(0xD7, 0xCF, 0xBC), line_spacing=1.45)
    add_hline(s, M + 0.18, 10.86, CW - 0.36, RGBColor(0x3A, 0x59, 0x4C), 0.75)
    add_text(s, M + 0.18, 11.06, 4.2, 0.4, f"{d['date_cn']} · 北京", 17,
             RGBColor(0xB9, 0xC4, 0xBA))
    page_number(s, idx, total, dark=True)
    return s


def slide_content(prs, d, sl, idx, total, date_cn, note):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s, PAPER)
    header(s, sl["kicker"], sl["title"], date_cn)

    if sl.get("diagram") == "chain":
        y = 3.30
        ch = 1.44
        gap = 0.48
        for i, node in enumerate(sl["bullets"], 1):
            add_rect(s, M, y, CW, ch, CARD, HAIR, 0.75, MSO_SHAPE.ROUNDED_RECTANGLE, 0.06)
            add_rect(s, M, y, 0.07, ch, ACCENT)
            c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(M + 0.26), Inches(y + 0.39),
                                   Inches(0.54), Inches(0.54))
            c.fill.solid()
            c.fill.fore_color.rgb = GREEN
            c.line.fill.background()
            c.shadow.inherit = False
            tf = c.text_frame
            tf.margin_left = 0
            tf.margin_right = 0
            tf.margin_top = 0
            tf.margin_bottom = 0
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(i)
            set_font(r, 17, CREAM, bold=True)
            add_text(s, M + 1.0, y + 0.14, CW - 1.3, 0.55, node["label"], 26, INK, bold=True)
            add_text(s, M + 1.0, y + 0.74, CW - 1.3, 0.5, node["desc"], 24, MUTED)
            if i < len(sl["bullets"]):
                tri = s.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE,
                                         Inches(W / 2 - 0.15), Inches(y + ch + 0.10),
                                         Inches(0.30), Inches(0.26))
                tri.rotation = 180
                tri.fill.solid()
                tri.fill.fore_color.rgb = ACCENT
                tri.line.fill.background()
                tri.shadow.inherit = False
            y += ch + gap
        add_text(s, M, y - 0.06, CW, 0.45, sl["note"], 24, ACCENT, bold=True)
    else:
        end_y = bullets_block(s, sl["bullets"], top=3.38, size=26, gap=0.26)
        if sl.get("stat"):
            st = sl["stat"]
            top = max(end_y + 0.45, 7.05)
            add_rect(s, M, top, CW, 2.72, LIGHT, None, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                     radius=0.05)
            add_rect(s, M, top, 0.08, 2.72, GREEN)
            add_text(s, M + 0.42, top + 0.30, 3.6, 0.95, st["value"], 54, GREEN, bold=True)
            add_text(s, M + 3.95, top + 0.64, 0.9, 0.4, st["unit"], 24, GREEN, bold=True)
            add_text(s, M + 0.42, top + 1.46, CW - 0.8, 0.95, st["label"], 24, INK,
                     line_spacing=1.3)

    footer(s, note, idx, total)
    return s


def slide_ending(prs, d, sl, idx, total, note, date_cn):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s, INK)
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(-1.6), Inches(8.6), Inches(5.6), Inches(5.6))
    o.fill.background()
    o.line.color.rgb = RGBColor(0x28, 0x47, 0x3B)
    o.line.width = Pt(1.0)
    o.shadow.inherit = False

    add_rect(s, M, 1.02, 0.15, 0.15, GOLD)
    add_text(s, M + 0.28, 0.94, 3.6, 0.32, sl["kicker"], 14, GOLD, bold=True, spacing=1.8)
    add_text(s, M, 1.60, CW, 0.9, sl["title"], 38, CREAM, bold=True)
    add_hline(s, M, 2.62, CW, RGBColor(0x3A, 0x59, 0x4C), 0.75)

    add_text(s, M, 3.05, 1.2, 1.1, "“", 96, RGBColor(0x3F, 0x63, 0x54), bold=True)
    add_text(s, M, 3.95, CW, 2.4, sl["quote"], 34, CREAM, bold=True, line_spacing=1.45)
    add_text(s, M, 6.55, CW, 0.45, sl["attribution"], 18, RGBColor(0xB9, 0xC4, 0xBA))

    y = 8.30
    for t in sl["bullets"]:
        add_rect(s, M, y + 0.20, 0.12, 0.12, ACCENT)
        add_text(s, M + 0.34, y, CW - 0.34, 0.5, t, 26, RGBColor(0xE4, 0xDC, 0xC9),
                 line_spacing=1.3)
        y += 0.82

    add_hline(s, M, H - 1.78, CW, RGBColor(0x3A, 0x59, 0x4C), 0.75)
    add_text(s, M, H - 1.66, CW - 1.2, 0.42, note, 10, RGBColor(0x9F, 0xAF, 0xA4),
             line_spacing=1.1)
    page_number(s, idx, total, dark=True)
    return s


def build_pptx(d):
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    cp = prs.core_properties
    cp.title = d["deck_title"]
    cp.author = "每日趣事"
    cp.last_modified_by = "每日趣事"
    cp.subject = ""
    cp.comments = ""
    cp.keywords = ""
    cp.category = ""
    total = len(d["slides"])
    note = d["sources_note"]
    for i, sl in enumerate(d["slides"], 1):
        if sl["layout"] == "cover":
            slide_cover(prs, d, i, total)
        elif sl["layout"] == "ending":
            slide_ending(prs, d, sl, i, total, note, d["date_cn"])
        else:
            slide_content(prs, d, sl, i, total, d["date_cn"], note)
    out = os.path.join(BASE, f"{d['date']}_{d['title']}.pptx")
    prs.save(out)
    return out


def set_docx_font(run, size, color=None, bold=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT)


def build_docx(d):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm, Pt as DPt, RGBColor as DRGBColor

    doc = Document()
    cp = doc.core_properties
    cp.title = d["article"]["title"]
    cp.author = "每日趣事"
    cp.last_modified_by = "每日趣事"
    cp.comments = ""
    cp.description = ""
    cp.subject = ""
    cp.keywords = ""
    cp.category = ""
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = DPt(6)
    r = p.add_run(d["article"]["title"])
    set_docx_font(r, 20, None, True)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = DPt(18)
    r = p.add_run(f"{d['date_cn']} · 每日趣事")
    set_docx_font(r, 10, DRGBColor(0x6F, 0x7E, 0x75))

    for para in d["article"]["body"].split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.85)
        p.paragraph_format.line_spacing = 1.75
        p.paragraph_format.space_after = DPt(6)
        r = p.add_run(para)
        set_docx_font(r, 12)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = DPt(18)
    r = p.add_run(d["sources_note"])
    set_docx_font(r, 9, DRGBColor(0x6F, 0x7E, 0x75))

    out = os.path.join(BASE, f"{d['date']}_{d['article']['title']}.docx")
    doc.save(out)
    return out


def build_txt(d):
    parts = [d["article"]["title"]] + d["article"]["body"].split("\n") + \
            [d["sources_note"], f"{d['date_cn']} · 北京"]
    out = os.path.join(BASE, f"{d['date']}_{d['article']['title']}.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n\n".join(parts) + "\n")
    return out


def main():
    with open(CONTENT, encoding="utf-8") as f:
        d = json.load(f)
    pptx = build_pptx(d)
    docx = build_docx(d)
    txt = build_txt(d)
    print("pptx:", pptx)
    print("docx:", docx)
    print("txt:", txt)


if __name__ == "__main__":
    main()
