# -*- coding: utf-8 -*-
"""确定性渲染脚本：读取 content_20261217.json，输出 PPTX / DOCX。
脚本只做排版，不生成事实。文字尺寸用真实字体度量，行高按 PPT 多倍行距折算，避免溢出。"""
import json, os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from PIL import ImageFont
import docx
from docx.shared import Pt as DPt, RGBColor as DRGB, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(BASE, "content_20261217.json"), encoding="utf-8"))
OUT = os.path.join(BASE, "out")
os.makedirs(OUT, exist_ok=True)

W, H = 7.5, 13.33
INK, INK2 = RGBColor(0x0F, 0x1B, 0x2A), RGBColor(0x17, 0x28, 0x3B)
PAPER = RGBColor(0xFA, 0xF6, 0xEE)
AMBER, RED = RGBColor(0xD9, 0x8A, 0x2B), RGBColor(0xB8, 0x45, 0x2F)
MUTED, WHITE = RGBColor(0x6E, 0x79, 0x87), RGBColor(0xFF, 0xFF, 0xFF)
LIGHT, HAIR = RGBColor(0xD7, 0xDE, 0xE6), RGBColor(0xDD, 0xD3, 0xC1)
DECOR = RGBColor(0x1C, 0x30, 0x46)
SANS, SERIF = "Noto Sans CJK SC", "Noto Serif CJK SC"
FD = "/usr/share/fonts/opentype/noto-cjk-otf/"
F_REG = ImageFont.truetype(FD + "NotoSansCJKsc-Regular.otf", 100)
F_BOLD = ImageFont.truetype(FD + "NotoSansCJKsc-Bold.otf", 100)
F_SER = ImageFont.truetype(FD + "NotoSerifCJKsc-Regular.otf", 100)
NO_START = set("，。、；：？！）」』’”%…,.;:?!)]}")

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
TOTAL = len(DATA["slides"])


def pitch(size, spacing):
    """多倍行距下每行实际占高（英寸）：PPT 单倍行距约 1.2 倍字号"""
    return size * 1.45 * spacing / 72.0


def wrap(text, size, width_in, bold=False, serif=False):
    font = F_SER if serif else (F_BOLD if bold else F_REG)
    limit = width_in * 72.0
    lines, cur, curw = [], "", 0.0
    for ch in text:
        w = font.getlength(ch) / 100.0 * size
        if cur and curw + w > limit:
            if ch in NO_START:
                lines.append(cur + ch)
                cur, curw = "", 0.0
                continue
            lines.append(cur)
            cur, curw = ch, w
        else:
            cur += ch
            curw += w
    if cur:
        lines.append(cur)
    return lines


def nlines(text, size, width_in, bold=False, serif=False):
    return len(wrap(text, size, width_in, bold, serif))


def set_run(run, size, color, bold=False, font=SANS):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", font)


def textbox(slide, text, x, y, w, h, size, color, bold=False, font=SANS,
            align=PP_ALIGN.LEFT, spacing=1.2, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.add_run().text = line
        set_run(p.runs[0], size, color, bold, font)
    return tb


def rect(slide, x, y, w, h, color, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def bg(slide, color):
    rect(slide, 0, 0, W, H, color)


def footer(slide, idx, dark=False):
    c = RGBColor(0x86, 0x93, 0xA2) if dark else RGBColor(0x8E, 0x9A, 0xA8)
    textbox(slide, DATA["sources_note"], 0.72, 12.52, 5.55, 0.32, 10, c, spacing=1.05)
    textbox(slide, f"{idx:02d} / {TOTAL:02d}", 5.95, 12.52, 0.85, 0.32, 10.5, c,
            align=PP_ALIGN.RIGHT, spacing=1.05)


def page_kicker(slide, kicker):
    textbox(slide, kicker, 0.72, 0.6, 4.2, 0.3, 13, AMBER, bold=True, spacing=1.0)
    rect(slide, 0.72, 0.98, 0.52, 0.05, AMBER)


TSIZE, TSP, TY = 38, 1.1, 1.2


def title_block(slide, title, color=INK):
    lines = wrap(title, TSIZE, 6.05, bold=True)
    hgt = len(lines) * pitch(TSIZE, TSP)
    textbox(slide, title, 0.72, TY, 6.05, hgt + 0.08, TSIZE, color, bold=True, spacing=TSP)
    return TY + hgt


def bullets_block(slide, bullets, y0, bottom, x_txt=1.42, w_txt=5.35,
                  color=INK, max_size=30, min_size=24, gap_pref=0.34, gap_max=0.8):
    n = len(bullets)
    size = max_size
    while size > min_size:
        used = sum(nlines(b, size, w_txt) * pitch(size, 1.06) for b in bullets)
        if used + gap_pref * (n - 1) <= bottom - y0:
            break
        size -= 1
    heights = [nlines(b, size, w_txt) * pitch(size, 1.06) for b in bullets]
    used = sum(heights)
    gap = gap_max if n == 1 else min(gap_max, max(0.22, (bottom - y0 - used) / (n - 1)))
    y = y0
    for i, (b, hh) in enumerate(zip(bullets, heights)):
        textbox(slide, f"{i + 1:02d}", 0.72, y + 0.05, 0.55, 0.3, size * 0.64,
                AMBER, bold=True, spacing=1.0)
        textbox(slide, b, x_txt, y, w_txt, hh + 0.05, size, color, spacing=1.06)
        y += hh + gap
    return size


for idx, s in enumerate(DATA["slides"], start=1):
    slide = prs.slides.add_slide(BLANK)
    layout = s["layout"]

    if layout == "cover":
        bg(slide, INK)
        rect(slide, 0, 0, 0.12, H, AMBER)
        rect(slide, 0.55, 0.55, W - 1.1, H - 1.1, INK2, MSO_SHAPE.ROUNDED_RECTANGLE)
        textbox(slide, "3C", 2.05, 8.45, 4.6, 2.4, 190, DECOR, bold=True, spacing=1.0)
        textbox(slide, s["kicker"], 0.95, 1.45, 5.6, 0.34, 15, AMBER, bold=True, spacing=1.0)
        rect(slide, 0.95, 1.87, 0.88, 0.06, AMBER)
        textbox(slide, s["title"], 0.95, 2.3, 5.3, 2.9, 54, WHITE, bold=True, spacing=1.22)
        textbox(slide, s["subtitle"], 0.95, 5.05, 5.25, 0.9, 24, LIGHT, spacing=1.35)
        rect(slide, 0.95, 6.45, 5.4, 0.02, RGBColor(0x35, 0x4A, 0x60))
        stats = [("15起", "2025年上半年\n机上充电宝起火冒烟"),
                 ("43.6%", "移动电源抽查\n不合格率"),
                 ("400℃", "内部短路约15秒\n可达的温度")]
        for i, (v, lab) in enumerate(stats):
            x = 0.95 + i * 1.85
            textbox(slide, v, x, 6.7, 1.8, 0.55, 30, AMBER, bold=True, spacing=1.0)
            textbox(slide, lab, x, 7.32, 1.72, 0.9, 11, LIGHT, spacing=1.5)
        textbox(slide, DATA["date_cn"] + "　" + DATA["place"], 0.95, 11.45, 4.0, 0.32,
                13, LIGHT, spacing=1.0)
        textbox(slide, f"01 / {TOTAL:02d}", 5.95, 12.52, 0.85, 0.32, 10.5,
                RGBColor(0x86, 0x93, 0xA2), align=PP_ALIGN.RIGHT, spacing=1.0)

    elif layout == "content":
        bg(slide, PAPER)
        rect(slide, 0, 0, 0.12, H, AMBER)
        page_kicker(slide, s["kicker"])
        ty = title_block(slide, s["title"])
        bullets_block(slide, s["bullets"], ty + 0.5, 11.95)
        footer(slide, idx)

    elif layout == "ending":
        bg(slide, PAPER)
        rect(slide, 0, 0, 0.12, H, AMBER)
        page_kicker(slide, s["kicker"])
        ty = title_block(slide, s["title"])
        bullets_block(slide, s["bullets"], ty + 0.5, 10.85)
        if s.get("note"):
            textbox(slide, s["note"], 0.72, 11.2, 6.05, 0.3, 12, MUTED, spacing=1.0)
        rect(slide, 0.72, 11.62, 6.05, 0.64, INK, MSO_SHAPE.ROUNDED_RECTANGLE)
        textbox(slide, s["closing"], 0.72, 11.78, 6.05, 0.34, 15, AMBER, bold=True,
                align=PP_ALIGN.CENTER, spacing=1.0)
        footer(slide, idx)

    else:  # story
        bg(slide, INK)
        rect(slide, 0, 0, 0.12, H, AMBER)
        page_kicker(slide, s["kicker"])
        ty = title_block(slide, s["title"], color=WHITE)
        qtext = "“" + s["quote"] + "”"
        ql = nlines(qtext, 27, 5.2, serif=True)
        qh = ql * pitch(27, 1.15)
        py = ty + 0.45
        ph = 0.26 + qh + 0.16 + 0.3 + 0.26
        panel = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.72), Inches(py),
                                       Inches(6.05), Inches(ph))
        panel.fill.solid()
        panel.fill.fore_color.rgb = INK2
        panel.line.fill.background()
        panel.shadow.inherit = False
        rect(slide, 0.72, py + 0.22, 0.06, ph - 0.44, AMBER)
        textbox(slide, qtext, 1.08, py + 0.26, 5.2, qh + 0.05, 27, WHITE,
                font=SERIF, spacing=1.15)
        textbox(slide, s["quote_from"], 1.08, py + 0.26 + qh + 0.16, 5.2, 0.3,
                14, AMBER, spacing=1.0)
        y = py + ph + 0.5
        for b in s["bullets"]:
            hh = nlines(b, 24, 5.65) * pitch(24, 1.12)
            textbox(slide, "•", 0.76, y + 0.02, 0.3, 0.3, 24, AMBER, bold=True, spacing=1.0)
            textbox(slide, b, 1.12, y, 5.65, hh + 0.05, 24, LIGHT, spacing=1.12)
            y += hh + 0.28
        footer(slide, idx, dark=True)

cp = prs.core_properties
cp.author = ""
cp.last_modified_by = ""
cp.title = DATA["title"]
cp.comments = ""
prs.save(os.path.join(OUT, "deck.pptx"))

# ---------- 短文 DOCX ----------
doc = docx.Document()
sec = doc.sections[0]
sec.top_margin = sec.bottom_margin = Cm(2.6)
sec.left_margin = sec.right_margin = Cm(2.8)
st = doc.styles["Normal"]
st.font.name = SANS
st.font.size = DPt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), SANS)

h = doc.add_paragraph()
h.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = h.add_run(DATA["article"]["title"])
r.bold = True
r.font.size = DPt(18)
r.font.name = SANS
r.font.color.rgb = DRGB(0x0F, 0x1B, 0x2A)
h.paragraph_format.space_after = DPt(14)

for para in DATA["article"]["body"].split("\n"):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.75
    p.paragraph_format.space_after = DPt(8)
    p.paragraph_format.first_line_indent = Cm(0.74)
    rr = p.add_run(para)
    rr.font.size = DPt(11)
    rr.font.name = SANS

dcp = doc.core_properties
dcp.author = ""
dcp.last_modified_by = ""
dcp.title = DATA["article"]["title"]
dcp.comments = ""
dcp.subject = ""
doc.save(os.path.join(OUT, "article.docx"))
print("ok slides:", TOTAL)
