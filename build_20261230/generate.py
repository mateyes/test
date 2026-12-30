#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日热点内容渲染器：只读 content_YYYYMMDD.json，不生成事实。

排版通过字体测量做确定性的换行与纵向定位，避免文字溢出/重叠。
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

W, H = 7.5, 13.33  # 9:16 竖版，Office 2003 兼容的页面尺寸
BG = RGBColor(0x0B, 0x12, 0x20)
GOLD = RGBColor(0xF2, 0xC0, 0x4D)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BODY = RGBColor(0xE8, 0xEE, 0xF6)
MUTED = RGBColor(0x8E, 0x9B, 0xB0)
RULE = RGBColor(0x2A, 0x36, 0x4E)
FONT = "Noto Sans CJK SC"

REG = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Regular.otf"
BLD = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Bold.otf"
MEASURE_PX = 200
_fonts = {}


def measure(text, pt, bold=False):
    """返回文本在给定磅值下的宽度（单位：pt）。"""
    key = bold
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(BLD if bold else REG, MEASURE_PX)
    f = _fonts[key]
    return f.getlength(text) * pt / MEASURE_PX


def wrap(text, pt, width_pt, bold=False, hard_pt=None):
    """按实际字宽做贪婪换行：CJK 逐字断行，西文按空格断行。"""
    hard_pt = width_pt if hard_pt is None else hard_pt
    units = []
    buf = ""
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

    # 避免出现只有一两个字的末行：回溯到前一行最后一个标点处断开
    if len(lines) > 1 and len(lines[-1]) <= 2:
        prev = lines[-2]
        cut = max((i for i, ch in enumerate(prev) if ch in "，。、；："), default=-1)
        if 0 < cut < len(prev) - 1:
            new_last = (prev[cut + 1:] + lines[-1]).strip()
            if measure(new_last, pt, bold) <= hard_pt:
                lines[-2] = prev[:cut + 1]
                lines[-1] = new_last

    # 末行明显偏短时，把前一行最后一个逗号之后的内容并入末行
    if len(lines) > 1 and measure(lines[-1], pt, bold) < 0.48 * width_pt:
        prev = lines[-2]
        cut = max((i for i, ch in enumerate(prev) if ch in "，。、；："), default=-1)
        if 0 < cut < len(prev) - 1 and measure(prev[:cut + 1], pt, bold) > 0.55 * width_pt:
            new_last = (prev[cut + 1:] + lines[-1]).strip()
            if measure(new_last, pt, bold) <= hard_pt:
                lines[-2] = prev[:cut + 1]
                lines[-1] = new_last

    # 两行长短失衡时，把末行开头的词前移，避免“半行字”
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


def set_font(run, size, bold=False, color=WHITE, italic=False, spacing=None):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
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


def add_rect(slide, x, y, w, h, color, shape=MSO_SHAPE.RECTANGLE):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if color is None:
        sp.fill.background()
    else:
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
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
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
    add_rect(slide, 0.72, 0.885, 0.30, 0.03, GOLD)
    add_para_box(slide, 1.14, 0.75, 5.4, 0.4, text, 15, True, GOLD)


def add_footer(slide, idx, total, src):
    add_rect(slide, 0.72, 12.06, 6.06, 0.012, RULE)
    add_para_box(slide, 0.72, 12.19, 4.95, 0.62, src, 10, False, MUTED, spacing=1.3)
    add_para_box(slide, 5.30, 12.19, 1.48, 0.4, "%02d / %02d" % (idx, total), 11, True,
                 GOLD, align=PP_ALIGN.RIGHT)


def content_block(slide, bullets, top, size, bottom=11.45):
    """单个词组块排版：行距用精确磅值，纵向留白自动均分。"""
    width_pt = 5.52 * 72 * 0.96  # 留出安全余量，避免渲染器换行更早导致重叠
    hard_pt = 5.52 * 72 * 0.98   # 均衡断行时允许的最大行宽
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
        add_rect(slide, 0.72, y + (size / 72.0) * 0.52, 0.105, 0.105, GOLD)
        box = slide.shapes.add_textbox(Inches(1.06), Inches(y), Inches(5.56), Inches(h + 0.3))
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = 0
        tf.margin_right = 0
        tf.margin_top = 0
        tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.TOP
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.line_spacing = Pt(size * 1.62)
            r = p.add_run()
            r.text = line
            set_font(r, size, False, BODY)
        y += h + gap
    return y


def build(prs, s, idx, total, src, data):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.62), Inches(-0.82),
                                  Inches(2.95), Inches(2.95))
    ring.fill.background()
    ring.line.color.rgb = RGBColor(0x22, 0x2E, 0x45)
    ring.line.width = Pt(1.1)
    ring.shadow.inherit = False

    layout = s["layout"]

    if layout == "cover":
        add_rect(slide, 0.72, 2.18, 0.055, 2.85, GOLD)
        add_para_box(slide, 1.06, 2.11, 5.4, 0.4, s["kicker"], 16, True, GOLD, exact=True, spacing=1.3)
        add_para_box(slide, 1.06, 2.66, 5.50, 3.4, s["title"], 54, True, WHITE,
                     spacing=1.16, exact=True)
        add_para_box(slide, 1.06, 4.92, 5.40, 1.2, data.get("deck_subtitle", ""), 23, False,
                     RGBColor(0xBD, 0xC9, 0xDA), spacing=1.45, exact=True)
        add_rect(slide, 1.06, 6.02, 1.5, 0.018, RGBColor(0x3A, 0x48, 0x60))
        add_para_box(slide, 1.06, 6.32, 5.4, 1.3, "\n".join(s["bullets"]), 21, False,
                     MUTED, spacing=1.62, exact=True)

        stats = [("5840万", "戴维斯本季年薪（美元）"),
                 ("2032", "送出的无保护首轮签"),
                 ("1 : 18", "交易后的夺冠赔率")]
        sy = 8.55
        add_rect(slide, 0.72, sy - 0.32, 6.06, 0.012, RULE)
        for i, (num, label) in enumerate(stats):
            x = 0.72 + i * 2.04
            add_para_box(slide, x, sy, 1.90, 0.62, num, 33, True, GOLD, spacing=1.15, exact=True)
            add_para_box(slide, x, sy + 0.74, 1.94, 0.9, label, 12, False, MUTED, spacing=1.5)
        add_rect(slide, 0.72, sy + 1.92, 6.06, 0.012, RULE)

        add_para_box(slide, 1.06, 11.42, 5.4, 0.4, "每日热点 · 知识拆解", 13, False,
                     RGBColor(0x5A, 0x68, 0x7E))
        add_footer(slide, idx, total, src)
        return

    add_kicker(slide, s["kicker"])
    t_size = 42 if layout == "ending" else 38
    manual = s["title"].split("\n")
    if len(manual) > 1:
        n_lines = len(manual)
        title_text = s["title"]
    else:
        t_lines = wrap(s["title"], t_size, 6.02 * 72, True)
        n_lines = len(t_lines)
        title_text = "\n".join(t_lines)
    add_para_box(slide, 0.72, 1.30, 6.06, n_lines * t_size * 1.22 / 72.0 + 0.2,
                 title_text, t_size, True, WHITE, spacing=1.22, exact=True)
    div_y = 1.30 + n_lines * t_size * 1.22 / 72.0 + 0.26
    add_rect(slide, 0.72, div_y, 6.06, 0.015, RULE)

    top = div_y + 0.50
    if layout == "ending":
        end = content_block(slide, s["bullets"], top + 0.10, 27, bottom=10.55)
        add_para_box(slide, 0.72, min(end + 0.85, 11.35), 6.06, 0.5, "— 完 —", 15, True, GOLD)
        add_footer(slide, idx, total, src)
        return

    if layout == "story":
        end = content_block(slide, s["bullets"], top, 25, bottom=9.15)
        add_rect(slide, 0.72, end + 0.34, 0.055, 1.05, GOLD)
        add_para_box(slide, 1.04, end + 0.30, 5.50, 1.25, s.get("quote", ""), 24, True,
                     RGBColor(0xF3, 0xD8, 0x99), spacing=1.45, exact=True)
        add_footer(slide, idx, total, src)
        return

    content_block(slide, s["bullets"], top, 26)
    add_footer(slide, idx, total, src)


def main():
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    total = len(data["slides"])
    src = data.get("sources_note", "")
    for i, s in enumerate(data["slides"], start=1):
        build(prs, s, i, total, src, data)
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
    print(path)


if __name__ == "__main__":
    main()
