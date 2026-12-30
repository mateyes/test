#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日热点渲染器：只读 content_YYYYMMDD.json，不生成任何事实。

排版通过字体测量做确定性换行与纵向定位，避免溢出与重叠。
"""

import json
import os
import sys

from PIL import ImageFont
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from lxml import etree

W, H = 7.5, 13.33
BG = RGBColor(0x0A, 0x14, 0x1F)
ACCENT = RGBColor(0x7F, 0xC9, 0xE8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BODY = RGBColor(0xDC, 0xE7, 0xF0)
MUTED = RGBColor(0x8F, 0xA2, 0xB5)
RULE = RGBColor(0x25, 0x36, 0x48)
FONT = "Noto Sans CJK SC"

REG = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Regular.otf"
BLD = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Bold.otf"
PX = 200
_fonts = {}


def measure(text, pt, bold=False):
    if bold not in _fonts:
        _fonts[bold] = ImageFont.truetype(BLD if bold else REG, PX)
    return _fonts[bold].getlength(text) * pt / PX


def wrap(text, pt, width_pt, bold=False, hard_pt=None):
    """按真实字宽贪婪换行，并做三类断行纠偏。"""
    hard_pt = width_pt if hard_pt is None else hard_pt
    units, buf = [], ""
    for ch in text:
        if ord(ch) < 128 and ch not in " ，。、；：":
            buf += ch
        else:
            if buf:
                units.append(buf)
                buf = ""
            units.append(ch)
    if buf:
        units.append(buf)

    lines, cur = [], ""
    tail_punct = "”’）】，。、；：！？》"
    for u in units:
        trial = cur + u
        if measure(trial, pt, bold) <= width_pt or not cur or u in tail_punct:
            cur = trial
        else:
            lines.append(cur.rstrip())
            cur = "" if u == " " else u
    if cur.strip():
        lines.append(cur.rstrip())

    # 1) 末行只剩一两个字：回退到前一行最后一个标点处断
    if len(lines) > 1 and len(lines[-1]) <= 2:
        prev = lines[-2]
        cut = max((i for i, ch in enumerate(prev) if ch in "，。、；："), default=-1)
        if 0 < cut < len(prev) - 1:
            new_last = (prev[cut + 1:] + lines[-1]).strip()
            if measure(new_last, pt, bold) <= hard_pt:
                lines[-2] = prev[:cut + 1]
                lines[-1] = new_last

    # 2) 末行明显偏短：把前一行末段并入末行
    if len(lines) > 1 and measure(lines[-1], pt, bold) < 0.48 * width_pt:
        prev = lines[-2]
        cut = max((i for i, ch in enumerate(prev) if ch in "，。、；："), default=-1)
        if 0 < cut < len(prev) - 1 and measure(prev[:cut + 1], pt, bold) > 0.55 * width_pt:
            new_last = (prev[cut + 1:] + lines[-1]).strip()
            if measure(new_last, pt, bold) <= hard_pt:
                lines[-2] = prev[:cut + 1]
                lines[-1] = new_last

    # 3) 两行严重失衡：把末行开头前移
    while len(lines) > 1 and measure(lines[-2], pt, bold) < 0.58 * measure(lines[-1], pt, bold):
        last = lines[-1]
        parts = last.split(" ")
        if len(parts) > 1:
            head, rest = parts[0] + " ", " ".join(parts[1:])
        else:
            head, rest = last[0], last[1:]
        if not rest or rest[0] in "+、，。；：" or measure(lines[-2] + head, pt, bold) > hard_pt:
            break
        lines[-2] = lines[-2] + head
        lines[-1] = rest
    return lines


def set_font(run, size, bold=False, color=WHITE):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.color.rgb = color
    f.name = FONT
    rPr = run._r.get_or_add_rPr()
    ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    for tag in ("ea", "cs"):
        el = rPr.find(ns + tag)
        if el is None:
            el = etree.SubElement(rPr, ns + tag)
        el.set("typeface", FONT)


def add_bg(slide):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(H))
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG
    bg.line.fill.background()
    bg.shadow.inherit = False


def add_rect(slide, x, y, w, h, color):
    sp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.fill.solid()
    sp.fill.fore_color.rgb = color
    sp.line.fill.background()
    sp.shadow.inherit = False
    return sp


def add_para_box(slide, x, y, w, h, text, size, bold=False, color=WHITE,
                 align=PP_ALIGN.LEFT, spacing=1.25, exact=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for attr in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, attr, 0)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = Pt(size * spacing) if exact else spacing
        r = p.add_run()
        r.text = line
        set_font(r, size, bold, color)
    return box


def add_kicker(slide, text):
    add_rect(slide, 0.72, 0.885, 0.30, 0.03, ACCENT)
    add_para_box(slide, 1.14, 0.75, 5.4, 0.4, text, 15, True, ACCENT, exact=True, spacing=1.3)


def add_footer(slide, idx, total, src):
    add_rect(slide, 0.72, 12.06, 6.06, 0.012, RULE)
    add_para_box(slide, 0.72, 12.19, 4.95, 0.62, src, 10, False, MUTED, spacing=1.3)
    add_para_box(slide, 5.30, 12.19, 1.48, 0.4, "%02d / %02d" % (idx, total), 11, True,
                 ACCENT, align=PP_ALIGN.RIGHT)


def content_block(slide, bullets, top, size, bottom=11.45):
    width_pt = 5.52 * 72 * 0.96
    hard_pt = 5.52 * 72 * 0.98
    rows = [wrap(b, size, width_pt, False, hard_pt) for b in bullets]
    lh = size * 1.62 / 72.0
    heights = [len(r) * lh for r in rows]
    gap = 0.24
    total = sum(heights) + gap * (len(rows) - 1)
    spare = bottom - top - total
    if spare > 0 and len(rows) > 1:
        gap += min(spare / (len(rows) - 1), 0.46)

    y = top
    for lines, h in zip(rows, heights):
        add_rect(slide, 0.72, y + (size / 72.0) * 0.52, 0.105, 0.105, ACCENT)
        box = slide.shapes.add_textbox(Inches(1.06), Inches(y), Inches(5.56), Inches(h + 0.3))
        tf = box.text_frame
        tf.word_wrap = True
        for attr in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
            setattr(tf, attr, 0)
        tf.vertical_anchor = MSO_ANCHOR.TOP
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.line_spacing = Pt(size * 1.62)
            r = p.add_run()
            r.text = line
            set_font(r, size, False, BODY)
        y += h + gap
    return y


def build(prs, s, idx, total, data):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.62), Inches(-0.82),
                                  Inches(2.95), Inches(2.95))
    ring.fill.background()
    ring.line.color.rgb = RGBColor(0x1F, 0x2E, 0x40)
    ring.line.width = Pt(1.1)
    ring.shadow.inherit = False

    layout = s["layout"]
    src = data.get("sources_note", "")

    if layout == "cover":
        add_rect(slide, 0.72, 2.18, 0.055, 2.85, ACCENT)
        add_para_box(slide, 1.06, 2.11, 5.4, 0.4, s["kicker"], 16, True, ACCENT,
                     exact=True, spacing=1.3)
        add_para_box(slide, 1.06, 2.66, 5.50, 3.4, s["title"], 54, True, WHITE,
                     spacing=1.16, exact=True)
        add_para_box(slide, 1.06, 4.92, 5.40, 1.2, data.get("deck_subtitle", ""), 24, False,
                     RGBColor(0xB6, 0xC8, 0xD8), spacing=1.45, exact=True)
        add_rect(slide, 1.06, 6.02, 1.5, 0.018, RGBColor(0x36, 0x48, 0x5C))
        add_para_box(slide, 1.06, 6.32, 5.4, 1.3, "\n".join(s["bullets"]), 21, False,
                     MUTED, spacing=1.62, exact=True)

        sy = 8.55
        add_rect(slide, 0.72, sy - 0.32, 6.06, 0.012, RULE)
        for i, st in enumerate(data.get("stats", [])):
            x = 0.72 + i * 2.04
            add_para_box(slide, x, sy, 1.90, 0.62, st["num"], 31, True, ACCENT,
                         spacing=1.15, exact=True)
            add_para_box(slide, x, sy + 0.74, 1.94, 0.9, st["label"], 12, False, MUTED, spacing=1.5)
        add_rect(slide, 0.72, sy + 1.92, 6.06, 0.012, RULE)

        add_para_box(slide, 1.06, 11.42, 5.4, 0.4, "每日热点 · 知识拆解", 13, False,
                     RGBColor(0x53, 0x66, 0x7A))
        add_footer(slide, idx, total, src)
        return

    add_kicker(slide, s["kicker"])
    t_size = 42 if layout == "ending" else 38
    manual = s["title"].split("\n")
    if len(manual) > 1:
        parts = []
        for ln in manual:
            parts.extend(wrap(ln, t_size, 6.02 * 72, True))
        n_lines, title_text = len(parts), "\n".join(parts)
    else:
        t_lines = wrap(s["title"], t_size, 6.02 * 72, True)
        n_lines, title_text = len(t_lines), "\n".join(t_lines)
    add_para_box(slide, 0.72, 1.30, 6.06, n_lines * t_size * 1.22 / 72.0 + 0.2,
                 title_text, t_size, True, WHITE, spacing=1.22, exact=True)
    div_y = 1.30 + n_lines * t_size * 1.22 / 72.0 + 0.26
    add_rect(slide, 0.72, div_y, 6.06, 0.015, RULE)
    top = div_y + 0.50

    if layout == "ending":
        end = content_block(slide, s["bullets"], top + 0.10, 27, bottom=10.55)
        add_para_box(slide, 0.72, min(end + 0.85, 11.35), 6.06, 0.5, "— 完 —", 15, True, ACCENT)
        add_footer(slide, idx, total, src)
        return

    if layout == "story":
        end = content_block(slide, s["bullets"], top, 25, bottom=9.05)
        add_rect(slide, 0.72, end + 0.34, 0.055, 1.05, ACCENT)
        add_para_box(slide, 1.04, end + 0.30, 5.50, 1.25, s.get("quote", ""), 24, True,
                     RGBColor(0xB9, 0xDD, 0xEC), spacing=1.45, exact=True)
        add_footer(slide, idx, total, src)
        return

    content_block(slide, s["bullets"], top, 26)
    add_footer(slide, idx, total, src)


def make_pptx(data, out):
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    total = len(data["slides"])
    for i, s in enumerate(data["slides"], start=1):
        build(prs, s, i, total, data)
    cp = prs.core_properties
    cp.title = data["deck_title"].replace("\n", "")
    cp.author = ""
    cp.comments = ""
    cp.subject = ""
    cp.keywords = ""
    cp.category = ""
    cp.last_modified_by = ""
    path = os.path.join(out, "%s_%s.pptx" % (data["date"], data["title"]))
    prs.save(path)
    return path


def make_docs(data, out):
    from docx import Document
    from docx.shared import Pt as DxPt, RGBColor as DxColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn

    art = data["article"]
    base = "%s_%s" % (data["date"], art["title"])
    txt = os.path.join(out, base + ".txt")
    with open(txt, "w", encoding="utf-8") as f:
        f.write(art["title"] + "\n\n" + art["body"] + "\n")

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = DxPt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    h = doc.add_paragraph()
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = h.add_run(art["title"])
    r.font.size = DxPt(20)
    r.font.bold = True
    r.font.name = FONT
    r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    r.font.color.rgb = DxColor(0x1A, 0x1A, 0x1A)
    h.paragraph_format.space_after = DxPt(14)

    for para in art["body"].split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.6
        p.paragraph_format.space_after = DxPt(8)
        r = p.add_run(para)
        r.font.size = DxPt(12)
        r.font.name = FONT
        r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    cp = doc.core_properties
    cp.title = art["title"]
    cp.subject = cp.author = cp.comments = cp.keywords = cp.category = cp.last_modified_by = ""
    path = os.path.join(out, base + ".docx")
    doc.save(path)
    return txt, path


def main():
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    print(make_pptx(data, out))
    for p in make_docs(data, out):
        print(p)


if __name__ == "__main__":
    main()
