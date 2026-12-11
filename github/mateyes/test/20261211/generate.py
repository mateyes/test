#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 content_20261211.json 确定性渲染：竖版 9:16 PPTX -> PDF/PPT/PNG，短文 -> TXT/DOCX/DOC。
脚本只做排版，不生成任何事实。"""
import json, math, os, re, shutil, subprocess, sys
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
DATE = "20261211"
OUT = os.path.join(HERE, "out")
CONTENT = os.path.join(HERE, f"content_{DATE}.json")

FONT = "Noto Sans CJK SC"
W, H = 7.5, 13.33
BG_TOP, BG_BOT = "060C18", "0F2237"
C_TEXT, C_SUB, C_DIM = "F3F8FF", "A9C0D8", "7C93AC"
C_ICE, C_WARM, C_CARD = "6FD3F2", "FFB703", "12243A"

NAMES = ["封面_预报图先黑了", "今天中午连发两道预警", "10毫米的雪为何叫暴雪",
         "1毫米的雪能堆多厚", "预报图发黑不是下黑雪", "雪花为何总是六个瓣",
         "漠河零下40度怎么过冬", "冻伤别用热水失温别揉搓", "结尾_雪会化常识要留下"]


def rgb(h):
    return RGBColor.from_string(h)


def set_run_font(run, size, color, bold=False, font=FONT, italic=False):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.name = font
    f.color.rgb = rgb(color)
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", font)


def add_text(slide, x, y, w, h, text, size, color, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, ls=1.3, sa=0, font=FONT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, line in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = ls
        p.space_before = Pt(0)
        p.space_after = Pt(sa)
        r = p.add_run()
        r.text = line
        set_run_font(r, size, color, bold, font)
    return tb


def add_shape(slide, shape, x, y, w, h, fill=None, line=None, lw=1.0, radius=None, alpha=None):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.shadow.inherit = False
    if radius is not None and len(shp.adjustments):
        shp.adjustments[0] = radius
    if fill:
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:
            spPr = shp._element.spPr
            srgb = spPr.find('.//' + qn('a:srgbClr'))
            a = etree.SubElement(srgb, qn('a:alpha'))
            a.set("val", str(int(alpha * 1000)))
    else:
        shp.fill.background()
    if line:
        shp.line.color.rgb = rgb(line)
        shp.line.width = Pt(lw)
    else:
        shp.line.fill.background()
    shp.text_frame.word_wrap = True
    return shp


def add_bg(slide, prs):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    shp.line.fill.background()
    shp.shadow.inherit = False
    f = shp.fill
    f.gradient()
    f.gradient_angle = 90
    st = f.gradient_stops
    st[0].color.rgb = rgb(BG_TOP)
    st[0].position = 0.0
    st[1].color.rgb = rgb(BG_BOT)
    st[1].position = 1.0
    # 雪花点阵装饰
    dots = [(6.55, 0.55, 0.055, 26), (6.05, 1.35, 0.032, 20), (6.95, 2.05, 0.04, 18),
            (5.75, 0.95, 0.026, 16), (6.85, 3.15, 0.03, 16), (6.35, 4.15, 0.022, 14),
            (0.35, 12.55, 0.04, 18), (5.95, 12.75, 0.028, 16), (6.9, 11.95, 0.036, 16)]
    for x, y, d, a in dots:
        add_shape(slide, MSO_SHAPE.OVAL, x, y, d, d, fill="BFE8FA", alpha=a)


def footer(slide, idx, total, source):
    add_shape(slide, MSO_SHAPE.RECTANGLE, 0.62, 12.06, 6.26, 0.008, fill="27455F")
    if source:
        add_text(slide, 0.62, 12.22, 5.35, 0.4, source, 10, C_DIM, ls=1.2)
    add_text(slide, 5.7, 12.2, 1.18, 0.35, f"{idx:02d} / {total:02d}", 11, C_DIM,
             align=PP_ALIGN.RIGHT)


def header(slide, s):
    add_text(slide, 0.62, 0.62, 6.2, 0.34, s.get("kicker", ""), 14, C_ICE, bold=True, ls=1.0)
    add_text(slide, 0.62, 0.85, 6.26, 2.02, s["title"], 38, C_TEXT, bold=True, ls=1.2,
             anchor=MSO_ANCHOR.BOTTOM)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 0.62, 3.02, 0.98, 0.055, fill=C_ICE)


def slide_cover(slide, s, idx, total):
    add_shape(slide, MSO_SHAPE.OVAL, 3.85, -1.35, 4.6, 4.6, fill="0E2B45", alpha=70)
    add_shape(slide, MSO_SHAPE.OVAL, 4.45, -0.75, 3.4, 3.4, fill="123C58", alpha=45)
    add_text(slide, 0.62, 1.12, 6.2, 0.34, s["kicker"], 17, C_ICE, bold=True, ls=1.0)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 0.62, 1.78, 0.075, 3.2, fill=C_ICE)
    add_text(slide, 0.92, 1.7, 6.0, 3.0, s["title"], 54, C_TEXT, bold=True, ls=1.18)
    add_text(slide, 0.92, 5.05, 5.9, 1.6, s["subtitle"], 24, C_SUB, ls=1.45)
    # 三个关键数字
    stats = [("20余", "省份受本轮雨雪影响"), ("20cm", "高海拔山区积雪"), ("-16℃", "16日局地最低气温")]
    for i, (num, label) in enumerate(stats):
        x = 0.62 + i * 2.1
        add_shape(slide, MSO_SHAPE.RECTANGLE, x, 7.55, 0.03, 0.95, fill="2C5A78")
        add_text(slide, x + 0.2, 7.48, 1.75, 0.6, num, 32, C_ICE, bold=True, ls=1.0)
        add_text(slide, x + 0.2, 8.11, 1.75, 0.6, label, 11.5, C_DIM, ls=1.25)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 0.62, 11.05, 6.26, 0.008, fill="27455F")
    add_text(slide, 0.62, 11.22, 5.0, 0.4, "河南 · 2026年12月11日", 13, C_DIM, ls=1.2)
    add_text(slide, 5.55, 11.22, 1.33, 0.35, f"{idx:02d} / {total:02d}", 11, C_DIM,
             align=PP_ALIGN.RIGHT)


def est_lines(text, size, width_in):
    cpl = width_in / (size / 72.0)
    w = sum(0.55 if ord(c) < 128 else 1.0 for c in text)
    return max(1, math.ceil(w / cpl))


def balance(text, size, width_in):
    """把必然折行的要点在逗号/中点处断成两行等长，避免末行只剩一两个字。"""
    if "\n" in text:
        return text
    cpl = width_in / (size / 72.0)
    units = [0.55 if ord(c) < 128 else 1.0 for c in text]
    total = sum(units)
    if total <= cpl or total > cpl * 2:
        return text
    target, cum, best = total / 2, 0.0, None
    for i, u in enumerate(units[:-1], start=1):
        cum += u
        score = abs(cum - target)
        if text[i - 1] in "，、：；, ":
            score -= 0.7
        if best is None or score < best[0]:
            best = (score, i)
    i = best[1]
    return text[:i] + "\n" + text[i:]


def slide_content(slide, s, idx, total):
    header(slide, s)
    bullets = [balance(b, 26, 5.18) for b in s["bullets"]]
    n = len(bullets)
    lines = [b.count("\n") + 1 for b in bullets]
    top, bottom, gap = 3.42, 11.80, 0.13
    avail = bottom - top
    weights = [1.0 if l == 1 else 1.52 for l in lines]
    unit = (avail - gap * (n - 1)) / sum(weights)
    heights = [min(w * unit, 1.66) for w in weights]
    gap = min(max((avail - sum(heights)) / max(1, n - 1), 0.11), 0.62)
    y = top
    for i, (b, ch) in enumerate(zip(bullets, heights)):
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.62, y, 6.26, ch, fill=C_CARD, radius=0.10)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.62, y, 0.075, ch, fill=C_ICE, radius=0.5)
        add_shape(slide, MSO_SHAPE.OVAL, 0.84, y + (ch - 0.46) / 2, 0.46, 0.46, fill="1B3B58")
        add_text(slide, 0.84, y + (ch - 0.46) / 2 + 0.055, 0.46, 0.34, f"{i + 1:02d}", 13,
                 C_ICE, bold=True, align=PP_ALIGN.CENTER, ls=1.0)
        add_text(slide, 1.46, y, 5.18, ch, b, 26, C_TEXT, ls=1.26, anchor=MSO_ANCHOR.MIDDLE)
        y += ch + gap
    footer(slide, idx, total, s.get("source", ""))


def slide_story(slide, s, idx, total):
    header(slide, s)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.62, 3.3, 6.26, 2.35, fill="132C47", radius=0.08)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.62, 3.3, 0.08, 2.35, fill=C_WARM, radius=0.5)
    add_text(slide, 1.0, 3.42, 5.6, 2.1, s["quote"], 30, C_WARM, bold=True, ls=1.35,
             anchor=MSO_ANCHOR.MIDDLE)
    top = 5.95
    for i, b in enumerate([balance(x, 22, 5.3) for x in s["bullets"]]):
        y = top + i * 1.42
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.62, y, 6.26, 1.13, fill=C_CARD, radius=0.12)
        add_shape(slide, MSO_SHAPE.RECTANGLE, 0.95, y + 0.505, 0.16, 0.03, fill=C_ICE)
        add_text(slide, 1.28, y, 5.3, 1.13, b, 22, C_TEXT, ls=1.25, anchor=MSO_ANCHOR.MIDDLE)
    footer(slide, idx, total, s.get("source", ""))


def slide_ending(slide, s, idx, total):
    add_shape(slide, MSO_SHAPE.OVAL, 1.15, 3.65, 5.2, 5.2, fill="0E2B45", alpha=60)
    add_text(slide, 0.62, 4.0, 6.26, 0.34, s["kicker"], 14, C_ICE, bold=True,
             align=PP_ALIGN.CENTER, ls=1.0)
    add_text(slide, 0.62, 4.7, 6.26, 1.6, s["title"], 46, C_TEXT, bold=True,
             align=PP_ALIGN.CENTER, ls=1.25)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 3.28, 6.6, 0.94, 0.05, fill=C_ICE)
    add_text(slide, 0.9, 7.15, 5.7, 1.9, s["subtitle"], 24, C_SUB, align=PP_ALIGN.CENTER, ls=1.5)
    add_text(slide, 0.9, 9.85, 5.7, 0.5, "转发提醒家人：暴雪天，慢一点。", 19, C_WARM,
             bold=True, align=PP_ALIGN.CENTER, ls=1.2)
    footer(slide, idx, total, s.get("source", ""))


def build_pptx(data, path):
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    total = len(data["slides"])
    for i, s in enumerate(data["slides"], start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        add_bg(slide, prs)
        lay = s.get("layout")
        if lay == "cover":
            slide_cover(slide, s, i, total)
        elif lay == "story":
            slide_story(slide, s, i, total)
        elif lay == "ending":
            slide_ending(slide, s, i, total)
        else:
            slide_content(slide, s, i, total)
    prs.save(path)
    return total


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def build_docx(data, path):
    from docx import Document
    from docx.shared import Pt as DPt, RGBColor as DColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn as dqn

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = DPt(12)
    st.element.rPr.rFonts.set(dqn("w:eastAsia"), FONT)
    sec = doc.sections[0]
    sec.top_margin = sec.bottom_margin = DPt(72)
    sec.left_margin = sec.right_margin = DPt(80)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(data["article"]["title"])
    r.font.name = FONT
    r._element.rPr.rFonts.set(dqn("w:eastAsia"), FONT)
    r.font.size = DPt(20)
    r.font.bold = True
    r.font.color.rgb = DColor(0x1A, 0x1A, 0x1A)
    p.paragraph_format.space_after = DPt(18)

    for para in data["article"]["body"].split("\n"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.line_spacing = 1.75
        pf.first_line_indent = DPt(24)
        pf.space_after = DPt(6)
        r = p.add_run(para.strip())
        r.font.name = FONT
        r._element.rPr.rFonts.set(dqn("w:eastAsia"), FONT)
        r.font.size = DPt(12)
    doc.save(path)


def build_txt(data, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write(data["article"]["title"] + "\n\n")
        f.write(data["article"]["body"].strip() + "\n")


def build_index(data, names, pngs, pdf_name, ppt_name, txt_name):
    cards = "\n".join(
        f'    <section class="slide"><img src="{p}" alt="第{i + 1}页" loading="lazy"></section>'
        for i, p in enumerate(pngs))
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>{data['deck_title']}</title>
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; -webkit-tap-highlight-color:transparent; }}
  html, body {{ background:#060c18; font-family:-apple-system,"Noto Sans CJK SC","Microsoft YaHei",sans-serif; }}
  .header {{ position:sticky; top:0; z-index:9; display:flex; justify-content:space-between;
    align-items:center; padding:12px 16px; background:rgba(6,12,24,.92);
    border-bottom:1px solid rgba(111,211,242,.18); backdrop-filter:blur(8px); }}
  .header h1 {{ font-size:15px; color:#f3f8ff; font-weight:700; letter-spacing:.02em; }}
  .header span {{ font-size:12px; color:#6fd3f2; }}
  .deck {{ display:flex; flex-direction:column; align-items:center; gap:12px; padding:12px 0 32px; }}
  .slide {{ width:100%; max-width:480px; }}
  .slide img {{ width:100%; display:block; border-radius:10px; background:#0f2237;
    box-shadow:0 6px 24px rgba(0,0,0,.55); }}
  .footer {{ text-align:center; padding:0 20px 34px; }}
  .footer a {{ display:inline-block; margin:6px; padding:10px 20px; border-radius:22px;
    background:rgba(111,211,242,.14); color:#bfe8fa; text-decoration:none;
    font-size:13px; border:1px solid rgba(111,211,242,.35); }}
  .footer p {{ margin-top:14px; font-size:11px; color:#5f7690; line-height:1.7; }}
</style>
</head>
<body>
<div class="header">
  <h1>{data['deck_title']}</h1>
  <span>{data['date_cn']} · {data['location']}</span>
</div>
<main class="deck">
{cards}
</main>
<div class="footer">
  <a href="{pdf_name}">下载 PDF</a>
  <a href="{ppt_name}">下载 PPT</a>
  <a href="{txt_name}">阅读短文</a>
  <p>{data['sources_note']}</p>
</div>
</body>
</html>
"""
    return html


def main():
    with open(CONTENT, encoding="utf-8") as f:
        data = json.load(f)
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    pptx_name = f"{DATE}_{data['event_name']}.pptx"
    pptx_path = os.path.join(OUT, pptx_name)
    total = build_pptx(data, pptx_path)

    run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", OUT, pptx_path])
    run(["soffice", "--headless", "--convert-to", "ppt:MS PowerPoint 97", "--outdir", OUT, pptx_path])

    pdf_path = os.path.join(OUT, f"{DATE}_{data['event_name']}.pdf")
    prefix = os.path.join(OUT, "slide")
    run(["pdftoppm", "-png", "-r", "200", pdf_path, prefix])

    produced = sorted([p for p in os.listdir(OUT) if re.fullmatch(r"slide-\d+\.png", p)])
    assert len(produced) == total, f"PNG 数量 {len(produced)} != 页数 {total}"
    pngs = []
    for i, p in enumerate(produced):
        new = f"{i + 1:02d}_{NAMES[i]}.png"
        os.rename(os.path.join(OUT, p), os.path.join(OUT, new))
        pngs.append(new)

    art_name = data["article"]["title"].replace("“", "").replace("”", "").replace("，", "")
    docx_name = f"{DATE}_{art_name}.docx"
    build_docx(data, os.path.join(OUT, docx_name))
    run(["soffice", "--headless", "--convert-to", "doc:MS Word 97", "--outdir", OUT,
         os.path.join(OUT, docx_name)])
    txt_name = f"{DATE}_{art_name}.txt"
    build_txt(data, os.path.join(OUT, txt_name))

    html = build_index(data, NAMES, pngs, os.path.basename(pdf_path),
                       f"{DATE}_{data['event_name']}.ppt", txt_name)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)

    print(json.dumps({"pages": total, "files": sorted(os.listdir(OUT))}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
