#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""渲染脚本：只读取 content_YYYYMMDD.json 做排版，不生成任何事实内容。"""

import json
import math
import os
import re
import subprocess
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt
from lxml import etree

BASE = os.path.dirname(os.path.abspath(__file__))
DATE = "20261224"
JSON_PATH = os.path.join(BASE, f"content_{DATE}.json")

W, H = 7.5, 13.33  # 9:16 竖版
FONT = "Noto Sans CJK SC"

INK_TOP = RGBColor(0x0B, 0x12, 0x20)
INK_BOT = RGBColor(0x16, 0x24, 0x3B)
CARD = RGBColor(0x14, 0x1F, 0x30)
WHITE = RGBColor(0xF2, 0xF5, 0xF9)
MUTED = RGBColor(0x8F, 0xA0, 0xB5)
ACCENT = RGBColor(0xFF, 0xB0, 0x20)
LINE = RGBColor(0x25, 0x35, 0x4C)

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def set_run(run, text, size, color, bold=False):
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = FONT
    rPr = run._r.get_or_add_rPr()
    for tag in ("latin", "ea", "cs"):
        el = rPr.find("{%s}%s" % (A_NS, tag))
        if el is None:
            el = etree.SubElement(rPr, "{%s}%s" % (A_NS, tag))
        el.set("typeface", FONT)


def textbox(slide, left, top, width, height, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    return tf


def add_para(tf, first, spacing=1.0, after=0, align=PP_ALIGN.LEFT):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.line_spacing = spacing
    p.space_after = Pt(after)
    p.alignment = align
    return p


def hanging(p, indent_in):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(indent_in * 914400)))
    pPr.set("indent", str(int(-indent_in * 914400)))


def add_bullets(slide, items, left, top, width, size=26, gap=None, color=WHITE, bottom=11.2):
    """按实测行高（Noto CJK 约 1.22em × 行距）排版，自动均分行距并防溢出。"""
    cpl = width * 72 / (size * 1.06)

    def disp_w(t):
        return sum(0.7 if ord(ch) < 128 else 1.0 for ch in t)

    lines = [max(1, math.ceil(disp_w(t) / cpl)) for t in items]
    line_h = size * 1.78
    avail = (bottom - top) * 72
    n = len(items)
    if gap is None:
        gap = min(50.0, max(14.0, (avail - sum(lines) * line_h) / (n - 1)))
    need = sum(lines) * line_h + (n - 1) * gap
    start = top if need <= avail else top + (avail - need) / 72

    tf = textbox(slide, left, start, width, need / 72 + 0.3)
    for i, item in enumerate(items):
        p = add_para(tf, i == 0, spacing=1.45, after=gap)
        hanging(p, 0.36)
        r1 = p.add_run()
        set_run(r1, "●  ", size - 11, ACCENT, True)
        r2 = p.add_run()
        set_run(r2, item, size, color)
    return tf


def add_rect(slide, left, top, width, height, color, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(left), Inches(top), Inches(width), Inches(height))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def add_line(slide, left, top, width, color=LINE, weight=1.0):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Pt(weight))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def new_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.gradient()
    bg.fill.gradient_angle = 90
    stops = bg.fill.gradient_stops
    stops[0].color.rgb = INK_TOP
    stops[0].position = 0.0
    stops[1].color.rgb = INK_BOT
    stops[1].position = 1.0
    bg.line.fill.background()
    bg.shadow.inherit = False
    return slide


def add_footer(slide, idx, total, sources):
    tf = textbox(slide, 0.72, 12.32, 5.55, 0.5)
    p = add_para(tf, True)
    set_run(p.add_run(), sources, 10, MUTED)

    tf2 = textbox(slide, 6.1, 12.32, 0.68, 0.5)
    p2 = add_para(tf2, True, align=PP_ALIGN.RIGHT)
    set_run(p2.add_run(), "%02d / %02d" % (idx, total), 12, ACCENT, True)


def cover(prs, s, idx, total, sources):
    slide = new_slide(prs)
    # 装饰：细线圆环
    ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.5), Inches(10.85), Inches(4.2), Inches(4.2))
    ring.fill.background()
    ring.line.color.rgb = LINE
    ring.line.width = Pt(1.2)
    ring.shadow.inherit = False

    add_rect(slide, 0.72, 1.5, 0.1, 0.42, ACCENT)
    tf = textbox(slide, 1.0, 1.47, 5.5, 0.5)
    p = add_para(tf, True)
    set_run(p.add_run(), s["kicker"], 22, ACCENT, True)

    tf = textbox(slide, 0.72, 2.55, 6.1, 2.6)
    lines = s["title"].split("\n")
    for i, ln in enumerate(lines):
        p = add_para(tf, i == 0, spacing=1.18)
        set_run(p.add_run(), ln, 54, WHITE, True)

    add_line(slide, 0.72, 5.32, 1.3, ACCENT, 4.5)

    tf = textbox(slide, 0.72, 5.65, 6.1, 1.1)
    p = add_para(tf, True, spacing=1.3)
    set_run(p.add_run(), s["subtitle"], 26, MUTED)

    add_bullets(slide, s["bullets"], 0.72, 7.25, 6.06, 25, 26, bottom=11.3)

    add_footer(slide, idx, total, sources)


def content(prs, s, idx, total, sources):
    slide = new_slide(prs)
    add_rect(slide, 0.6, 1.44, 0.09, 1.02, ACCENT)

    tf = textbox(slide, 0.86, 1.4, 5.9, 0.45)
    p = add_para(tf, True)
    set_run(p.add_run(), s["kicker"], 22, ACCENT, True)

    tf = textbox(slide, 0.86, 1.82, 5.9, 1.4)
    p = add_para(tf, True, spacing=1.2)
    set_run(p.add_run(), s["title"], 38, WHITE, True)

    add_line(slide, 0.72, 3.32, 6.06, LINE, 1.2)
    add_bullets(slide, s["bullets"], 0.72, 3.95, 6.06, 26)

    add_footer(slide, idx, total, sources)


def story(prs, s, idx, total, sources):
    slide = new_slide(prs)
    add_rect(slide, 0.6, 1.44, 0.09, 1.02, ACCENT)

    tf = textbox(slide, 0.86, 1.4, 5.9, 0.45)
    p = add_para(tf, True)
    set_run(p.add_run(), s["kicker"], 22, ACCENT, True)

    tf = textbox(slide, 0.86, 1.82, 5.9, 1.3)
    p = add_para(tf, True, spacing=1.2)
    set_run(p.add_run(), s["title"], 38, WHITE, True)

    card = add_rect(slide, 0.72, 3.2, 6.06, 2.05, CARD, MSO_SHAPE.ROUNDED_RECTANGLE)
    card.adjustments[0] = 0.06
    add_rect(slide, 0.72, 3.2, 0.08, 2.05, ACCENT)

    tf = textbox(slide, 1.05, 3.4, 5.4, 1.1)
    p = add_para(tf, True, spacing=1.35)
    set_run(p.add_run(), s["quote"], 25, WHITE, True)

    tf = textbox(slide, 1.05, 4.9, 5.4, 0.4)
    p = add_para(tf, True)
    set_run(p.add_run(), s["quote_from"], 17, MUTED)

    add_bullets(slide, s["bullets"], 0.72, 5.8, 6.06, 24, 20, bottom=11.5)

    add_footer(slide, idx, total, sources)


def ending(prs, s, idx, total, sources):
    slide = new_slide(prs)
    ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.3), Inches(10.95), Inches(4.2), Inches(4.2))
    ring.fill.background()
    ring.line.color.rgb = LINE
    ring.line.width = Pt(1.2)
    ring.shadow.inherit = False

    tf = textbox(slide, 0.72, 4.28, 6.06, 0.45)
    p = add_para(tf, True, align=PP_ALIGN.CENTER)
    set_run(p.add_run(), s["kicker"], 22, ACCENT, True)

    tf = textbox(slide, 0.72, 4.82, 6.06, 1.3)
    p = add_para(tf, True, spacing=1.2, align=PP_ALIGN.CENTER)
    set_run(p.add_run(), s["title"], 42, WHITE, True)

    add_rect(slide, 3.32, 6.34, 0.86, 0.07, ACCENT)

    tf = textbox(slide, 0.95, 7.05, 5.6, 2.9)
    for i, item in enumerate(s["bullets"]):
        p = add_para(tf, i == 0, spacing=1.55, align=PP_ALIGN.CENTER)
        set_run(p.add_run(), item, 26, WHITE if i < 3 else MUTED)

    add_footer(slide, idx, total, sources)


RENDERERS = {"cover": cover, "content": content, "story": story, "ending": ending}


def build_pptx(data):
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    total = len(data["slides"])
    for i, s in enumerate(data["slides"], start=1):
        RENDERERS[s["layout"]](prs, s, i, total, data["sources_note"])
    out = os.path.join(BASE, "%s_%s.pptx" % (data["date"], data["title"]))
    prs.save(out)
    return out


def build_docx(data):
    from docx import Document
    from docx.shared import Pt as DPt
    from docx.oxml.ns import qn

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = FONT
    style.font.size = DPt(12)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    h = doc.add_heading(level=0)
    run = h.add_run(data["article"]["title"])
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run.font.size = DPt(20)

    for para in data["article"]["body"].split("\n"):
        p = doc.add_paragraph(para.strip())
        p.paragraph_format.first_line_indent = DPt(24)
        p.paragraph_format.line_spacing = 1.5
        for r in p.runs:
            r.font.name = FONT
            r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            r.font.size = DPt(12)

    note = doc.add_paragraph(data["sources_note"])
    note.paragraph_format.line_spacing = 1.4
    for r in note.runs:
        r.font.name = FONT
        r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        r.font.size = DPt(9)

    out = os.path.join(BASE, "%s_%s.docx" % (data["date"], data["article"]["title"]))
    doc.save(out)
    return out


def build_txt(data):
    out = os.path.join(BASE, "%s_%s.txt" % (data["date"], data["article"]["title"]))
    with open(out, "w", encoding="utf-8") as f:
        f.write(data["article"]["title"] + "\n\n" + data["article"]["body"] + "\n\n" + data["sources_note"] + "\n")
    return out


def soffice(args):
    profile = "file:///tmp/lo_profile_render"
    cmd = ["soffice", "--headless", "-env:UserInstallation=" + profile] + args
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def to_pdf(pptx_path):
    soffice(["--convert-to", "pdf", "--outdir", BASE, pptx_path])
    return os.path.splitext(pptx_path)[0] + ".pdf"


def pptx_to_ppt(pptx_path):
    soffice(["--convert-to", "ppt:MS PowerPoint 97", "--outdir", BASE, pptx_path])
    return os.path.splitext(pptx_path)[0] + ".ppt"


def pdf_to_png(pdf_path, slides):
    subprocess.run(
        ["pdftoppm", "-r", "150", "-png", pdf_path, os.path.join(BASE, "_pg")],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    produced = sorted(f for f in os.listdir(BASE) if re.match(r"^_pg-\d+\.png$", f))
    assert len(produced) == len(slides), "页数不一致: %d vs %d" % (len(produced), len(slides))
    names = []
    for i, (f, s) in enumerate(zip(produced, slides), start=1):
        label = s.get("png_label") or s["title"].replace("\n", "")
        label = re.sub(r"[\\/:*?\"<>|\s]", "", label)
        dst = "%02d_%s.png" % (i, label)
        os.replace(os.path.join(BASE, f), os.path.join(BASE, dst))
        names.append(dst)
    return names


def docx_to_doc(docx_path):
    soffice(["--convert-to", "doc:MS Word 97", "--outdir", BASE, docx_path])
    return os.path.splitext(docx_path)[0] + ".doc"


def main():
    with open(JSON_PATH, encoding="utf-8") as f:
        data = json.load(f)

    pptx_path = build_pptx(data)
    pdf_path = to_pdf(pptx_path)
    ppt_path = pptx_to_ppt(pptx_path)
    pngs = pdf_to_png(pdf_path, data["slides"])
    txt_path = build_txt(data)
    docx_path = build_docx(data)
    doc_path = docx_to_doc(docx_path)

    for p in [pptx_path, pdf_path, ppt_path, txt_path, docx_path, doc_path]:
        print("OK", os.path.basename(p), os.path.getsize(p))
    for p in pngs:
        print("PNG", p)


if __name__ == "__main__":
    sys.exit(main())
