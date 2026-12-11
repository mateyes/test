#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日热点内容渲染器 · 浅色竖版（9:16）· 2026.12.11

只读取 content_YYYYMMDD.json，不生成任何事实。
输出：PPTX / PPT / PDF / 每页PNG / TXT / DOCX / DOC
"""

import json
import math
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

BASE = Path(__file__).resolve().parent
JSON_PATH = BASE / "content_20261211.json"

# ---------------- 设计变量（浅色体系） ----------------
BG        = RGBColor(0xF6, 0xF9, 0xFB)
CARD      = RGBColor(0xFF, 0xFF, 0xFF)
INK       = RGBColor(0x13, 0x32, 0x4B)
INK_SOFT  = RGBColor(0x41, 0x5C, 0x74)
MUTED     = RGBColor(0x7A, 0x8E, 0xA0)
TEAL      = RGBColor(0x0F, 0x7C, 0x86)
TEAL_TINT = RGBColor(0xE4, 0xF2, 0xF3)
CORAL     = RGBColor(0xE2, 0x5A, 0x43)
CORAL_TINT= RGBColor(0xFC, 0xEC, 0xE8)
GOLD      = RGBColor(0xB0, 0x7D, 0x28)
GOLD_TINT = RGBColor(0xFA, 0xF1, 0xDE)
GREEN     = RGBColor(0x2C, 0x96, 0x69)
LINE      = RGBColor(0xDF, 0xE8, 0xEE)
DECOR     = RGBColor(0xE7, 0xF1, 0xF4)
WHITE     = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Noto Sans CJK SC"
FONT_DISPLAY = "Smiley Sans"

SW, SH = Inches(7.5), Inches(13.33)
M = Inches(0.62)
CW_IN = 7.5 - 2 * 0.62
CW = Inches(CW_IN)


def pt(v):
    return Pt(v)


def _ea(run, name):
    try:
        run.font._element.set(
            "{http://schemas.openxmlformats.org/drawingml/2006/main}ea", name
        )
    except Exception:
        pass


def text(slide, left, top, width, height, content, size=24, bold=False,
         color=INK, align=PP_ALIGN.LEFT, font=FONT, spacing=1.3,
         anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = pt(2)
    tf.margin_right = pt(2)
    tf.margin_top = pt(1)
    tf.margin_bottom = pt(1)

    for i, line in enumerate(str(content).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        r.font.size = pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = font
        _ea(r, font)
    return box


def rect(slide, left, top, width, height, fill, line=None, rounded=False,
         radius=0.12):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(shape_type, left, top, width, height)
    if rounded:
        try:
            s.adjustments[0] = radius
        except Exception:
            pass
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = pt(1)
    s.shadow.inherit = False
    return s


def circle(slide, cx, cy, r, fill):
    s = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(cx - r), Inches(cy - r), Inches(2 * r), Inches(2 * r)
    )
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def bg(slide, color=BG):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def page_decor(slide, variant=0):
    """极轻背景装饰：右上淡色圆 + 顶部细线。"""
    circle(slide, 7.55, 0.35, 1.55, DECOR)
    circle(slide, 6.95, 0.95, 0.55, RGBColor(0xDD, 0xEC, 0xEF))
    rect(slide, 0, 0, SW, pt(5), CORAL if variant == 0 else TEAL)


def footer(slide, idx, total, note):
    rect(slide, M, Inches(12.42), CW, pt(1), LINE)
    text(slide, M, Inches(12.55), Inches(5.45), Inches(0.42), note,
         size=9, color=MUTED)
    text(slide, Inches(5.95), Inches(12.52), Inches(0.95), Inches(0.42),
         f"{idx:02d} / {total:02d}", size=11, bold=True, color=TEAL,
         align=PP_ALIGN.RIGHT)


def est_lines(s, size, width_in):
    per = max(1, int(width_in / (size / 72.0)))
    n = 0
    for part in str(s).split("\n"):
        n += max(1, math.ceil(len(part) / per))
    return n


def header(slide, kicker, title):
    """kicker 胶囊 + 大标题 + 短装饰线，返回正文起始 y。"""
    kw = min(CW, Inches(0.42 + 0.20 * len(kicker)))
    rect(slide, M, Inches(0.70), kw, Inches(0.42), TEAL_TINT, rounded=True, radius=0.45)
    text(slide, M + Inches(0.16), Inches(0.70), kw, Inches(0.42), kicker,
         size=14, bold=True, color=TEAL, anchor=MSO_ANCHOR.MIDDLE)

    lines = est_lines(title, 40, CW_IN - 0.1)
    box_h = Inches(lines * 40 * 1.16 / 72.0 + 0.14)
    text(slide, M, Inches(1.28), CW, box_h, title, size=40, bold=True,
         color=INK, spacing=1.16)

    y = Inches(1.28) + box_h + Inches(0.20)
    rect(slide, M, y, Inches(1.05), pt(4), CORAL)
    rect(slide, M + Inches(1.15), y + pt(1.5), Inches(0.75), pt(1), LINE)
    return y + Inches(0.34)


# ---------------- 各版式 ----------------

def slide_cover(slide, d, total):
    bg(slide, BG)
    circle(slide, 7.35, 1.05, 1.85, RGBColor(0xE6, 0xF1, 0xF4))
    circle(slide, 7.05, 0.60, 0.42, CORAL_TINT)
    circle(slide, -0.45, 13.35, 0.85, RGBColor(0xEC, 0xF4, 0xF6))
    rect(slide, 0, 0, SW, pt(6), TEAL)

    text(slide, M, Inches(1.55), CW, Inches(0.46), d["kicker"],
         size=15, bold=True, color=TEAL)

    text(slide, M, Inches(2.30), CW, Inches(3.10), d["title"],
         size=58, bold=False, color=INK, font=FONT_DISPLAY, spacing=1.10)

    rect(slide, M, Inches(5.62), Inches(1.60), pt(5), CORAL)

    text(slide, M, Inches(6.00), CW, Inches(1.20), d.get("subtitle", ""),
         size=24, bold=True, color=INK_SOFT, spacing=1.30)

    # 四个村名胶囊
    chips = d.get("bullets", [])
    x, y = M, Inches(7.55)
    for i, c in enumerate(chips):
        w = Inches(0.46 + 0.20 * len(c))
        if x + w > SW - M:
            x, y = M, y + Inches(0.78)
        rect(slide, x, y, w, Inches(0.62), CARD, line=LINE, rounded=True, radius=0.35)
        text(slide, x, y, w, Inches(0.62), c, size=17, bold=True,
             color=INK_SOFT, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)
        x += w + Inches(0.16)

    text(slide, M, Inches(10.55), CW, Inches(0.50),
         "北京 · 2026.12.11", size=14, color=MUTED)
    rect(slide, M, Inches(11.20), CW, pt(1), LINE)
    text(slide, M, Inches(11.38), CW, Inches(0.80),
         "23个乡村 · 23种活法", size=20, bold=True, color=TEAL)
    text(slide, Inches(5.95), Inches(12.52), Inches(0.95), Inches(0.42),
         f"01 / {total:02d}", size=11, bold=True, color=TEAL,
         align=PP_ALIGN.RIGHT)


def slide_stats(slide, d, idx, total, note):
    bg(slide)
    page_decor(slide)
    y = header(slide, d["kicker"], d["title"])

    cards = d.get("stats", [])[:4]
    gap = Inches(0.18)
    cw = (CW - gap) / 2
    ch = Inches(2.32)
    colors = [(TEAL, TEAL_TINT), (CORAL, CORAL_TINT),
              (GOLD, GOLD_TINT), (GREEN, RGBColor(0xE7, 0xF5, 0xEE))]

    for i, c in enumerate(cards):
        col, tint = colors[i % len(colors)]
        cx = M + (cw + gap) * (i % 2)
        cy = y + Inches(0.10) + (ch + gap) * (i // 2)
        rect(slide, cx, cy, cw, ch, CARD, line=LINE, rounded=True, radius=0.08)
        rect(slide, cx, cy, pt(5), ch, col)
        text(slide, cx + Inches(0.26), cy + Inches(0.20), cw - Inches(0.42),
             Inches(0.95), c["num"], size=52, bold=True, color=col,
             font=FONT_DISPLAY)
        text(slide, cx + Inches(0.26), cy + Inches(1.28), cw - Inches(0.42),
             Inches(0.90), c["label"], size=18, bold=True, color=INK_SOFT,
             spacing=1.25)

    by = y + Inches(0.10) + ch * 2 + gap + Inches(0.26)
    lines = d.get("bullets", [])
    isize = 24
    per = max(1, int((CW_IN - 0.95) / (isize / 72.0)))
    heights = [max(1, math.ceil(len(b) / per)) * isize * 1.45 / 72.0 + 0.20
               for b in lines]
    card_h = Inches(0.30 + sum(heights))

    rect(slide, M, by, CW, card_h, CARD, line=LINE, rounded=True, radius=0.07)
    cy = by + Inches(0.22)
    for i, b in enumerate(lines):
        rect(slide, M + Inches(0.28), cy + Inches(0.13),
             Inches(0.11), Inches(0.11), CORAL)
        text(slide, M + Inches(0.54), cy, CW - Inches(0.80),
             Inches(heights[i]), b, size=isize, color=INK_SOFT, spacing=1.45)
        cy += Inches(heights[i])

    footer(slide, idx, total, note)


def slide_content(slide, d, idx, total, note):
    bg(slide)
    page_decor(slide)
    y = header(slide, d["kicker"], d["title"])

    bullets = d.get("bullets", [])
    max_len = max((len(b) for b in bullets), default=10)
    size = 26 if max_len <= 24 else 24
    avail = 12.22 - (y / 914400.0)

    def layout(s):
        cpl = max(1, int((CW_IN - 0.60) / (s / 72.0) * 1.12))
        lines = max(1, max(math.ceil(len(b) / cpl) for b in bullets))
        return lines * s * 1.42 / 72.0

    row_h = layout(size)
    while row_h * len(bullets) + 0.22 * len(bullets) > avail and size > 21:
        size -= 1
        row_h = layout(size)

    gap = max(0.22, min(0.95, (avail - row_h * len(bullets)) / max(1, len(bullets))))
    cy = y
    for b in bullets:
        rect(slide, M + Inches(0.04), cy + Inches(0.15), Inches(0.16),
             Inches(0.16), CORAL, rounded=True, radius=0.25)
        text(slide, M + Inches(0.40), cy, CW - Inches(0.42), Inches(row_h), b,
             size=size, color=INK_SOFT, spacing=1.42)
        cy += Inches(row_h + gap)

    footer(slide, idx, total, note)


def slide_story(slide, d, idx, total, note):
    bg(slide)
    page_decor(slide, variant=1)
    y = header(slide, d["kicker"], d["title"])

    bullets = d.get("bullets", [])[:4]
    avail = 9.05 - (y / 914400.0)
    cpl = max(1, int((CW_IN - 0.42) / (24 / 72.0) * 1.12))
    lines = max(1, max(math.ceil(len(b) / cpl) for b in bullets))
    row_h = lines * 24 * 1.35 / 72.0
    gap = max(0.20, min(0.75, (avail - row_h * len(bullets)) / max(1, len(bullets))))
    cy = y
    for b in bullets:
        rect(slide, M + Inches(0.04), cy + Inches(0.13), Inches(0.16),
             Inches(0.16), TEAL, rounded=True, radius=0.25)
        text(slide, M + Inches(0.40), cy, CW - Inches(0.42), Inches(row_h), b,
             size=24, color=INK_SOFT, spacing=1.35)
        cy += Inches(row_h + gap)

    q = d.get("quote", "")
    if q:
        qy = Inches(9.55)
        rect(slide, M, qy, CW, Inches(2.20), RGBColor(0xEC, 0xF6, 0xF6),
             rounded=True, radius=0.06)
        rect(slide, M, qy, pt(6), Inches(2.20), TEAL)
        text(slide, M + Inches(0.30), qy + Inches(0.10), Inches(0.70),
             Inches(0.80), "“", size=52, bold=True, color=TEAL,
             font=FONT_DISPLAY)
        text(slide, M + Inches(0.34), qy + Inches(0.80), CW - Inches(0.70),
             Inches(1.20), q, size=24, bold=False, color=INK_SOFT, spacing=1.40)

    footer(slide, idx, total, note)


def slide_steps(slide, d, idx, total, note):
    bg(slide)
    page_decor(slide)
    y = header(slide, d["kicker"], d["title"])

    steps = d.get("steps", [])
    h = Inches(2.42)
    gap = Inches(0.24)
    for i, s in enumerate(steps):
        cy = y + (h + gap) * i
        rect(slide, M, cy, CW, h, CARD, line=LINE, rounded=True, radius=0.06)
        rect(slide, M, cy, Inches(0.90), h, TEAL_TINT, rounded=True, radius=0.06)
        text(slide, M, cy + Inches(0.60), Inches(0.90), Inches(1.00), s["num"],
             size=30, bold=True, color=TEAL, align=PP_ALIGN.CENTER,
             font=FONT_DISPLAY)
        text(slide, M + Inches(1.10), cy + Inches(0.22), CW - Inches(1.30),
             Inches(0.55), s["title"], size=24, bold=True, color=INK)
        text(slide, M + Inches(1.10), cy + Inches(0.88), CW - Inches(1.30),
             Inches(1.30), s["text"], size=24, color=INK_SOFT, spacing=1.35)

    footer(slide, idx, total, note)


def slide_ending(slide, d, idx, total, note):
    bg(slide, RGBColor(0xEC, 0xF5, 0xF6))
    circle(slide, 7.30, 1.30, 1.90, RGBColor(0xDF, 0xEE, 0xF0))
    circle(slide, 0.25, 12.30, 1.30, RGBColor(0xE3, 0xF0, 0xF2))
    rect(slide, 0, 0, SW, pt(6), TEAL)

    text(slide, M, Inches(1.55), CW, Inches(0.46), d["kicker"],
         size=15, bold=True, color=CORAL)
    text(slide, M, Inches(2.20), CW, Inches(2.60), d["title"],
         size=46, bold=False, color=INK, font=FONT_DISPLAY, spacing=1.16)
    rect(slide, M, Inches(4.85), Inches(1.60), pt(5), TEAL)

    cy = Inches(5.45)
    for i, b in enumerate(d.get("bullets", [])):
        rect(slide, M, cy, CW, Inches(1.35), CARD, line=LINE,
             rounded=True, radius=0.07)
        text(slide, M + Inches(0.26), cy + Inches(0.20), Inches(0.62),
             Inches(0.95), f"{i + 1:02d}", size=24, bold=True, color=TEAL,
             font=FONT_DISPLAY)
        text(slide, M + Inches(0.95), cy + Inches(0.28), CW - Inches(1.20),
             Inches(0.90), b, size=24, bold=True, color=INK, spacing=1.25)
        cy += Inches(1.55)

    q = d.get("quote", "")
    if q:
        text(slide, M, cy + Inches(0.20), CW, Inches(1.10), q,
             size=19, color=TEAL, spacing=1.40)

    footer(slide, idx, total, note)


# ---------------- 组装 & 导出 ----------------

def build_pptx(data, out_path):
    prs = Presentation()
    prs.slide_width, prs.slide_height = SW, SH
    slides = data["slides"]
    total = len(slides)
    note = data["sources_note"]

    for i, d in enumerate(slides, start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        layout = d.get("layout", "content")
        if layout == "cover":
            slide_cover(slide, d, total)
        elif layout == "stats":
            slide_stats(slide, d, i, total, note)
        elif layout == "story":
            slide_story(slide, d, i, total, note)
        elif layout == "steps":
            slide_steps(slide, d, i, total, note)
        elif layout == "ending":
            slide_ending(slide, d, i, total, note)
        else:
            slide_content(slide, d, i, total, note)

    prs.save(str(out_path))
    return prs


def clean_meta(path):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        with zipfile.ZipFile(path) as z:
            z.extractall(tmp)

        core = tmp / "docProps" / "core.xml"
        if core.exists():
            s = core.read_text(encoding="utf-8")
            for tag in ["dc:creator", "dc:description", "cp:lastModifiedBy",
                        "dc:publisher", "dc:contributor", "cp:keywords",
                        "dc:title", "dc:subject"]:
                s = re.sub(rf"<{tag}>.*?</{tag}>", f"<{tag}/>", s, flags=re.S)
            core.write_text(s, encoding="utf-8")

        app = tmp / "docProps" / "app.xml"
        if app.exists():
            s = app.read_text(encoding="utf-8")
            for tag in ["Application", "Company", "Manager"]:
                s = re.sub(rf"<{tag}>.*?</{tag}>", f"<{tag}/>", s, flags=re.S)
            app.write_text(s, encoding="utf-8")

        tmp_zip = path.with_suffix(path.suffix + ".tmp")
        with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(tmp.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(tmp))
        shutil.move(str(tmp_zip), str(path))


def convert(src, fmt, outdir):
    subprocess.run(
        ["libreoffice", "--headless", "--convert-to", fmt, "--outdir", str(outdir), str(src)],
        check=True, timeout=240, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def safe_name(s, limit=18):
    s = s.split("\n")[0]
    s = re.sub(r'[\\/:*?"<>|\s、，。！？：；「」（）()·—]+', "_", s)
    return s.strip("_")[:limit]


def export_pngs(pdf_path, outdir):
    subprocess.run(
        ["pdftoppm", "-r", "150", "-png", str(pdf_path), str(outdir / "pg")],
        check=True, timeout=180,
    )
    return sorted(outdir.glob("pg-*.png"))


def build_article(data, outdir):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.shared import Pt as DPt
    from docx.shared import RGBColor as DRGB

    art = data["article"]
    date = data["date"]
    base = f"{date}_{safe_name(art['title'], 30)}"

    txt_path = outdir / f"{base}.txt"
    docx_path = outdir / f"{base}.docx"
    txt_path.write_text(f"{art['title']}\n\n{art['body']}\n", encoding="utf-8")

    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(1.0)
    sec.bottom_margin = Inches(1.0)
    sec.left_margin = Inches(1.1)
    sec.right_margin = Inches(1.1)

    h = doc.add_paragraph()
    h.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = h.add_run(art["title"])
    r.font.size = DPt(20)
    r.font.bold = True
    r.font.name = FONT
    r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    r.font.color.rgb = DRGB(0x13, 0x32, 0x4B)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    mr = meta.add_run("2026.12.11 · 世界级好消息")
    mr.font.size = DPt(9.5)
    mr.font.name = FONT
    mr.font.color.rgb = DRGB(0x7A, 0x8E, 0xA0)

    for para in [p for p in art["body"].split("\n") if p.strip()]:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Inches(0.34)
        p.paragraph_format.line_spacing = 1.55
        p.paragraph_format.space_after = DPt(6)
        run = p.add_run(para.strip())
        run.font.size = DPt(11.5)
        run.font.name = FONT
        run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    doc.add_paragraph()
    src = doc.add_paragraph()
    sr = src.add_run(data["sources_note"])
    sr.font.size = DPt(8)
    sr.font.name = FONT
    sr.font.color.rgb = DRGB(0x7A, 0x8E, 0xA0)

    doc.save(str(docx_path))
    clean_meta(docx_path)
    convert(docx_path, "doc", outdir)
    return txt_path, docx_path, outdir / f"{base}.doc"


def main():
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    date = data["date"]
    event = safe_name(data["deck_title"], 14)
    outdir = BASE

    for old in list(outdir.glob("*.png")) + list(outdir.glob("*.pptx")) + \
               list(outdir.glob("*.ppt")) + list(outdir.glob("*.pdf")) + \
               list(outdir.glob("*.txt")) + list(outdir.glob("*.doc*")):
        old.unlink()

    pptx = outdir / f"{date}_{event}.pptx"
    build_pptx(data, pptx)
    clean_meta(pptx)
    print("✓ pptx", pptx.name)

    convert(pptx, "ppt", outdir)
    convert(pptx, "pdf", outdir)
    print("✓ ppt / pdf")

    pdf = outdir / f"{date}_{event}.pdf"
    pngs = export_pngs(pdf, outdir)
    for i, (png, slide) in enumerate(zip(pngs, data["slides"]), start=1):
        target = outdir / f"{i:02d}_{safe_name(slide['title'].replace(chr(10), ''))}.png"
        png.rename(target)
    print(f"✓ {len(pngs)} png")

    t, dx, d = build_article(data, outdir)
    print("✓", t.name, dx.name, d.name)

    body_len = len(re.sub(r"\s", "", data["article"]["body"]))
    print(f"\n正文字数（去空白）: {body_len}")
    print(f"标题字数: {len(data['article']['title'])}")
    print(f"页数: {len(data['slides'])}")
    for f in sorted(outdir.iterdir()):
        if f.is_file():
            print(f"  {f.name:<50s} {f.stat().st_size/1024:8.1f} KB")


if __name__ == "__main__":
    main()
