#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成竖版手机阅读友好 PPT：一杯会变色的电"""
import os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.oxml.ns import qn
from lxml import etree

OUT = "/workspace/github/mateyes/test/20261201"
ASSETS = os.path.join(OUT, "assets")

# ---------- palette ----------
INK      = RGBColor(0x1A, 0x24, 0x22)
PAPER    = RGBColor(0xF6, 0xF1, 0xE6)
TEAL     = RGBColor(0x0E, 0x5E, 0x55)
TEAL_L   = RGBColor(0x2A, 0x7F, 0x74)
AMBER    = RGBColor(0xD8, 0x9A, 0x3A)
GRAY     = RGBColor(0x5E, 0x6A, 0x66)
LINE     = RGBColor(0xDC, 0xD3, 0xC2)
CREAM    = RGBColor(0xF6, 0xF1, 0xE6)
DARKCARD = RGBColor(0x22, 0x30, 0x2D)

V_PURPLE = RGBColor(0x6B, 0x3F, 0xA0)
V_GREEN  = RGBColor(0x1E, 0x8A, 0x4C)
V_BLUE   = RGBColor(0x2A, 0x5F, 0xB4)
V_YELLOW = RGBColor(0xE0, 0xA8, 0x1C)
V_PURPLE_L = RGBColor(0xEC, 0xE3, 0xF4)
V_BLUE_L   = RGBColor(0xE2, 0xEA, 0xF6)

SERIF = "Noto Serif CJK SC"
BODY  = "Noto Sans CJK SC"

# ---------- helpers ----------
def set_run(run, name, size, color, bold=False, italic=False, spc=None):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    f.name = name
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = etree.SubElement(rPr, qn('a:ea'))
    ea.set('typeface', name)
    if spc is not None:
        rPr.set('spc', str(spc))

def txt(slide, x, y, w, h, text, size=18, color=INK, font=BODY, bold=False,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.3,
        after=0, italic=False, spc=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, line in enumerate(text.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_before = Pt(0)
        p.space_after = Pt(after)
        r = p.add_run()
        r.text = line
        set_run(r, font, size, color, bold, italic, spc)
    return tb

def clean(shape):
    """去掉主题样式与阴影，保证转 PPT97 后外观一致"""
    shape.shadow.inherit = False
    st = shape._element.find(qn('p:style'))
    if st is not None:
        shape._element.remove(st)

def rect(slide, x, y, w, h, fill=None, line=None, lw=1, radius=0.06,
         shape=MSO_SHAPE.RECTANGLE):
    # 注意：PowerPoint 97(.ppt) 导出会丢失圆角矩形/椭圆，统一用直角矩形
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    clean(s)
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(lw)
    s.text_frame.word_wrap = True
    return s

def line(slide, x1, y1, x2, y2, color=LINE, width=1, dash=None):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                   Inches(x2), Inches(y2))
    clean(c)
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = dash
    return c

def arrow(slide, x1, y1, x2, y2, color=TEAL, width=2.0):
    c = line(slide, x1, y1, x2, y2, color, width)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn('a:tailEnd'))
    tail.set('type', 'triangle'); tail.set('w', 'med'); tail.set('len', 'med')
    return c

def badge(slide, cx, cy, d, fill, text, size=15, color=CREAM):
    s = rect(slide, cx - d / 2, cy - d / 2, d, d, fill=fill, shape=MSO_SHAPE.RECTANGLE)
    tf = s.text_frame
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text
    set_run(r, BODY, size, color, bold=True)
    return s

def bg(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color

def label(slide, text, color=TEAL):
    txt(slide, 0.62, 0.62, 6.2, 0.3, text, 11.5, color, BODY, True, spc=180)

def title(slide, text, size=38, color=INK, y=1.02, h=2.0, font=SERIF):
    txt(slide, 0.62, y, 6.26, h, text, size, color, font, True, spacing=1.18)

def pageno(slide, n, color=GRAY):
    txt(slide, 5.9, 12.72, 1.0, 0.3, f"{n:02d} / 10", 10, color, BODY, False,
        PP_ALIGN.RIGHT, spc=60)

def footer_rule(slide, color=LINE):
    line(slide, 0.62, 12.55, 6.88, 12.55, color, 0.75)

def new(prs, color=PAPER):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, color)
    return s

# ---------- image prep ----------
def prep_images():
    src_cover = os.path.join(ASSETS, "cover.jpg")
    src_color = os.path.join(ASSETS, "four_colors.jpg")
    im = Image.open(src_cover).convert("RGB")
    W, H = im.size  # 1440x2560
    # 去掉右下角水印后，裁成 7.5:7.35 ≈ 1.0204 的比例
    target_h = int(W / (7.5 / 7.35))
    y0 = 760
    if y0 + target_h > H - 130:
        y0 = H - 130 - target_h
    cover = im.crop((0, y0, W, y0 + target_h))
    cover.save(os.path.join(ASSETS, "cover_clean.jpg"), quality=92)

    im2 = Image.open(src_color).convert("RGB")
    W2, H2 = im2.size  # 1680x2240
    band = im2.crop((0, 1150, W2, 1780))  # 只需烧杯区域
    band.save(os.path.join(ASSETS, "colors_band.jpg"), quality=92)
    print("images ok", cover.size, band.size)

# ---------- build ----------
def build():
    prs = Presentation()
    prs.slide_width = Inches(7.5)
    prs.slide_height = Inches(13.333)
    prs.core_properties.title = "一杯会变色的电"
    prs.core_properties.author = "Trae"
    prs.core_properties.subject = "云南首个构网型全钒液流储能电站并网"

    # ===== 1 封面 =====
    s = new(prs)
    s.shapes.add_picture(os.path.join(ASSETS, "cover_clean.jpg"), Inches(0), Inches(0),
                         width=Inches(7.5), height=Inches(7.35))
    # 四色条
    for i, c in enumerate([V_PURPLE, V_GREEN, V_BLUE, V_YELLOW]):
        rect(s, i * 1.875, 7.35, 1.875, 0.11, fill=c, shape=MSO_SHAPE.RECTANGLE)
    txt(s, 0.62, 7.78, 6.2, 0.3, "今日热点 · 2026.12.01 · 能源", 12, TEAL, BODY, True, spc=200)
    txt(s, 0.62, 8.16, 6.3, 1.9, "一杯会变色的电", 58, INK, SERIF, True, spacing=1.05)
    txt(s, 0.62, 10.08, 6.3, 1.0, "云南首个构网型全钒液流\n储能电站并网", 21, INK, BODY, False, spacing=1.45)
    txt(s, 0.62, 11.55, 6.3, 0.35, "100 MW / 400 MWh　·　丽江华坪　·　11月28日", 12.5, GRAY, BODY, False)
    line(s, 0.62, 12.15, 6.88, 12.15, LINE, 0.75)
    txt(s, 0.62, 12.3, 6.3, 0.3, "从一杯紫色液体，到一座山谷电站", 12, GRAY, BODY, False, italic=False)

    # ===== 2 新闻数字 =====
    s = new(prs)
    label(s, "01 / 今日新闻")
    title(s, "山谷里，多了个\n“巨型充电宝”", 40)
    rows = [
        ("100 MW", "放电功率：满功率可持续4小时"),
        ("400 MWh", "存电容量：100兆瓦 × 4小时"),
        ("2.6 亿度", "每年调节电量，按“一充一放”测算"),
        ("4.9 亿元", "动态总投资，约合1.2元/瓦时"),
    ]
    y = 3.95
    for i, (num, desc) in enumerate(rows):
        txt(s, 0.62, y, 2.55, 0.9, num, 33, TEAL, SERIF, True, PP_ALIGN.LEFT, spacing=1.0)
        txt(s, 3.3, y + 0.10, 3.6, 0.8, desc, 15.5, INK, BODY, False, spacing=1.35)
        if i < 3:
            line(s, 0.62, y + 1.12, 6.88, y + 1.12, LINE, 0.75)
        y += 1.28
    rect(s, 0.62, 9.55, 6.26, 1.55, fill=RGBColor(0xEF, 0xE8, 0xD8), line=LINE, lw=0.75)
    txt(s, 0.92, 9.78, 5.7, 1.15,
        "华坪县石龙坝镇 · 南方电网储能公司投资建设\n云南首批集中共享新型储能示范项目",
        14, INK, BODY, False, spacing=1.5)
    txt(s, 0.62, 11.45, 6.26, 0.6, "它不是把电存进电池包，\n而是存进两大罐液体里。",
        19, TEAL, BODY, True, spacing=1.4)
    pageno(s, 2)

    # ===== 3 原理 =====
    s = new(prs)
    label(s, "02 / 常识")
    title(s, "电池，为什么能“流”起来？", 34)

    st = rect(s, 1.55, 3.0, 4.4, 1.35, fill=INK, radius=0.1)
    tf = st.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_top = 0; tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; p.line_spacing = 1.2
    r = p.add_run(); r.text = "电 堆"
    set_run(r, SERIF, 26, CREAM, True, spc=600)
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run(); r2.text = "电化学反应在这里发生"
    set_run(r2, BODY, 13, RGBColor(0xC9, 0xD4, 0xCF))

    tl = rect(s, 0.62, 6.25, 2.8, 1.95, fill=V_PURPLE_L, line=V_PURPLE, lw=1.2, radius=0.08)
    tf = tl.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; p.line_spacing = 1.3
    r = p.add_run(); r.text = "负极罐"
    set_run(r, BODY, 19, V_PURPLE, True)
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run(); r2.text = "V²⁺ / V³⁺"
    set_run(r2, SERIF, 19, INK, True)

    tr = rect(s, 4.08, 6.25, 2.8, 1.95, fill=V_BLUE_L, line=V_BLUE, lw=1.2, radius=0.08)
    tf = tr.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; p.line_spacing = 1.3
    r = p.add_run(); r.text = "正极罐"
    set_run(r, BODY, 19, V_BLUE, True)
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run(); r2.text = "V⁴⁺ / V⁵⁺"
    set_run(r2, SERIF, 19, INK, True)

    arrow(s, 1.55, 6.15, 2.35, 4.45, TEAL, 2.2)
    arrow(s, 3.05, 4.45, 3.85, 6.15, TEAL_L, 2.2)
    arrow(s, 5.05, 6.15, 5.85, 4.45, TEAL, 2.2)
    arrow(s, 6.55, 4.45, 5.75, 6.15, TEAL_L, 2.2)
    txt(s, 0.62, 8.45, 6.26, 0.75,
        "两个罐子 + 一个电堆：液体被泵送着循环，电就存在水里。",
        17, INK, BODY, False, spacing=1.45)
    rect(s, 0.62, 9.45, 6.26, 2.15, fill=TEAL, radius=0.06)
    txt(s, 0.95, 9.72, 5.6, 0.5, "功率看电堆，容量看罐子", 23, CREAM, SERIF, True, spc=80)
    txt(s, 0.95, 10.38, 5.6, 0.9,
        "想存更久的电？换个大罐子就行，\n电堆一颗螺丝都不用动。",
        16, RGBColor(0xDC, 0xEA, 0xE5), BODY, False, spacing=1.5)
    pageno(s, 3)

    # ===== 4 四色 =====
    s = new(prs, INK)
    label(s, "03 / 冷知识", AMBER)
    title(s, "同一种金属，四种颜色", 40, CREAM)
    s.shapes.add_picture(os.path.join(ASSETS, "colors_band.jpg"), Inches(0), Inches(2.72),
                         width=Inches(7.5), height=Inches(2.813))

    chips = [
        (1.36, V_PURPLE, "V²⁺", "紫", "负极 · 充满电"),
        (3.14, V_GREEN, "V³⁺", "绿", "负极 · 放完电"),
        (4.95, V_BLUE, "V⁴⁺", "蓝", "正极 · 放完电"),
        (6.68, V_YELLOW, "V⁵⁺", "黄", "正极 · 充满电"),
    ]
    for cx, col, v, name, note in chips:
        badge(s, cx, 6.02, 0.34, col, "")
        txt(s, cx - 0.8, 6.28, 1.6, 0.4, v, 17, CREAM, SERIF, True, PP_ALIGN.CENTER)
        txt(s, cx - 0.8, 6.66, 1.6, 0.35, name, 14, col, BODY, True, PP_ALIGN.CENTER)
        txt(s, cx - 0.85, 7.02, 1.7, 0.55, note, 10.5, RGBColor(0xB9, 0xC6, 0xC1),
            BODY, False, PP_ALIGN.CENTER, spacing=1.3)

    line(s, 0.62, 7.85, 6.88, 7.85, RGBColor(0x3A, 0x4A, 0x46), 0.75)
    txt(s, 0.62, 8.1, 6.26, 0.4, "所谓充放电", 12, AMBER, BODY, True, spc=200)
    txt(s, 0.62, 8.5, 6.26, 1.3,
        "充电：正极 蓝 → 黄，负极 绿 → 紫；\n放电：再原路返回。",
        19, CREAM, BODY, False, spacing=1.6)
    rect(s, 0.62, 10.15, 6.26, 1.55, fill=DARKCARD, radius=0.05)
    txt(s, 0.95, 10.4, 5.6, 1.1,
        "“变色”不是坏了，\n是它正在干活。",
        22, CREAM, SERIF, True, spacing=1.4)
    pageno(s, 4, RGBColor(0x8A, 0x9A, 0x95))

    # ===== 5 故事 =====
    s = new(prs)
    label(s, "04 / 故事")
    title(s, "一场“串门”引发的革命", 38)

    items = [
        ("1970s", "NASA 的铁铬电池",
         "正负极液体隔着膜，铁离子和铬离子总爱“串门”，\n电池越用越虚。"),
        ("1986", "她让两边都住“钒”",
         "悉尼的 Maria Skyllas-Kazacos 换了个思路：\n两边都用钒，只是价态不同——\n同门兄弟串门，谁也污染不了谁。"),
        ("此后", "被冷落的二十年",
         "专利躺在纸上，直到风电光伏大规模上场，\n“长时储能”成了刚需。"),
    ]
    y = 3.12
    for i, (yr, head, body) in enumerate(items):
        badge(s, 0.92, y + 0.22, 0.46, TEAL, str(i + 1), 13)
        if i < 2:
            line(s, 0.92, y + 0.48, 0.92, y + 2.2, LINE, 1.0,
                 MSO_LINE_DASH_STYLE.DASH)
        txt(s, 1.42, y, 1.2, 0.3, yr, 12, AMBER, BODY, True, spc=100)
        txt(s, 1.42, y + 0.31, 5.45, 0.45, head, 21, INK, SERIF, True)
        txt(s, 1.42, y + 0.84, 5.42, 1.2, body, 13.5, GRAY, BODY, False, spacing=1.52)
        y += 2.2
    rect(s, 0.62, 9.85, 6.26, 1.5, fill=RGBColor(0xEF, 0xE8, 0xD8), line=LINE, lw=0.75)
    rect(s, 0.62, 9.85, 0.11, 1.5, fill=AMBER)
    txt(s, 0.98, 10.05, 5.5, 0.5, "“我们比时代早了20年。”", 19, INK, SERIF, True, spacing=1.3)
    txt(s, 0.98, 10.68, 5.5, 0.35, "——玛丽亚·斯基拉斯-卡扎科斯", 12, GRAY, BODY, False)
    pageno(s, 5)

    # ===== 6 优点 =====
    s = new(prs)
    label(s, "05 / 为什么值得")
    title(s, "它最大的本事：\n不着急，也不着火", 38)

    rows = [
        ("01", "天生不燃", "电解液是水溶液，不存在锂电那种“热失控”连锁反应。"),
        ("02", "几乎不衰减", "钒只是换价态、不消耗；电解液报废后还能回收再用。"),
        ("03", "寿命很长", "设计寿命20年以上，充放深度、充放次数都不太“挑”。"),
    ]
    y = 3.15
    for num, head, body in rows:
        txt(s, 0.62, y, 0.75, 0.5, num, 15, AMBER, BODY, True, spc=60)
        txt(s, 1.38, y - 0.04, 5.5, 0.45, head, 21, INK, SERIF, True)
        txt(s, 1.38, y + 0.5, 5.5, 0.75, body, 14.5, GRAY, BODY, False, spacing=1.55)
        if num != "03":
            line(s, 0.62, y + 1.38, 6.88, y + 1.38, LINE, 0.75)
        y += 1.62
    rect(s, 0.62, 8.25, 6.26, 2.05, fill=INK, radius=0.05)
    txt(s, 0.95, 8.5, 5.6, 0.4, "它的代价", 12, AMBER, BODY, True, spc=200)
    txt(s, 0.95, 8.9, 5.6, 1.25,
        "能量密度低、初装成本高——\n所以它守在电站里，\n而不是钻进你的手机和汽车。",
        17, CREAM, BODY, False, spacing=1.5)
    txt(s, 0.62, 10.75, 6.26, 0.9,
        "锂电像短跑选手，液流像长跑选手。", 20, TEAL, SERIF, True, spacing=1.4)
    pageno(s, 6)

    # ===== 7 构网型 =====
    s = new(prs)
    label(s, "06 / 关键一词")
    title(s, "“构网型”，到底在构什么？", 34)

    lc = rect(s, 0.62, 3.05, 3.0, 3.15, fill=RGBColor(0xEC, 0xE7, 0xD9), radius=0.05)
    txt(s, 0.9, 3.3, 2.45, 0.35, "跟网型 · 跟唱者", 16, GRAY, BODY, True)
    txt(s, 0.9, 3.8, 2.45, 2.1,
        "盯着电网的\n电压和频率，\n电网怎么走，\n它就怎么跟。", 17, INK, BODY, False, spacing=1.55)
    rc = rect(s, 3.88, 3.05, 3.0, 3.15, fill=TEAL, radius=0.05)
    txt(s, 4.16, 3.3, 2.45, 0.35, "构网型 · 领唱者", 16, RGBColor(0xBF, 0xE0, 0xD8), BODY, True)
    txt(s, 4.16, 3.8, 2.45, 2.1,
        "自己定电压、\n定频率，\n主动把电网\n撑住。", 17, CREAM, BODY, False, spacing=1.55)

    pts = [
        "给电网提供“惯量”，让频率不那么容易抖",
        "电压跌落时，能顶上去支撑",
        "极端情况下可“黑启动”：电网全黑，它先站起来",
    ]
    y = 6.65
    for p_ in pts:
        dot = rect(s, 0.64, y + 0.13, 0.14, 0.14, fill=AMBER)
        txt(s, 0.95, y, 5.9, 0.75, p_, 15.5, INK, BODY, False, spacing=1.4)
        y += 0.78

    rect(s, 0.62, 9.6, 6.26, 2.3, fill=DARKCARD, radius=0.05)
    txt(s, 0.95, 9.85, 5.6, 1.9,
        "风电光伏像一群跟唱的人，\n风一变就容易跑调；\n构网型储能是那个自带节拍器、\n还能领唱的人。",
        16.5, CREAM, SERIF, False, spacing=1.55)
    pageno(s, 7)

    # ===== 8 钒元素 =====
    s = new(prs)
    label(s, "07 / 元素")
    title(s, "钒：被误会了180年的\n“金属维生素”", 36)

    steps = [
        ("1801", "墨西哥矿物学家 del Río 在钒酸铅矿里发现了它，\n寄到巴黎，却被当成“被污染的铬”。"),
        ("1830", "瑞典化学家 Sefström 在铁矿残渣里再次发现，\n以北欧女神 Vanadís 命名：Vanadium。"),
        ("1831", "化学家 Wöhler 证明：两次发现的，是同一种元素。误会解除。"),
    ]
    y = 3.1
    for yr, body in steps:
        txt(s, 0.62, y, 1.05, 0.35, yr, 13, AMBER, BODY, True, spc=60)
        txt(s, 1.85, y - 0.03, 5.0, 0.9, body, 14, INK, BODY, False, spacing=1.55)
        if yr != "1831":
            line(s, 0.62, y + 1.02, 6.88, y + 1.02, LINE, 0.75)
        y += 1.2

    rect(s, 0.62, 6.95, 6.26, 1.75, fill=RGBColor(0xEC, 0xE7, 0xD9), radius=0.05)
    txt(s, 0.92, 7.15, 5.7, 1.4,
        "在中国，钒多来自攀枝花的钒钛磁铁矿，\n是炼钢的“副产品”。攀枝花因此被称为“钒钛之都”。",
        14.5, INK, BODY, False, spacing=1.6)

    rect(s, 0.62, 9.0, 6.26, 2.4, fill=TEAL, radius=0.05)
    txt(s, 0.92, 9.22, 5.6, 0.35, "冷 知 识", 11, RGBColor(0xBF, 0xE0, 0xD8), BODY, True, spc=200)
    txt(s, 0.92, 9.6, 5.65, 1.6,
        "海鞘能把海水里的钒浓缩上百万倍，\n血液因此发黑；\n而钢里只要加一点点钒，\n强度和韧性就立刻不一样。",
        15, CREAM, BODY, False, spacing=1.55)
    pageno(s, 8)

    # ===== 9 尺度 =====
    s = new(prs)
    label(s, "08 / 尺度")
    title(s, "为什么偏偏是“4小时”\n和“云南”", 36)

    bar1 = rect(s, 0.62, 3.15, 6.26, 1.05, fill=RGBColor(0xF2, 0xE2, 0xC2), radius=0.05)
    txt(s, 0.88, 3.3, 1.5, 0.3, "11–15时", 12, AMBER, BODY, True, spc=60)
    txt(s, 0.88, 3.62, 5.7, 0.35, "光伏大发，电多得没处放", 16.5, INK, BODY, True)
    bar2 = rect(s, 0.62, 4.4, 6.26, 1.05, fill=TEAL, radius=0.05)
    txt(s, 0.88, 4.55, 1.5, 0.3, "18–22时", 12, RGBColor(0xBF, 0xE0, 0xD8), BODY, True, spc=60)
    txt(s, 0.88, 4.87, 5.7, 0.35, "灯亮了、饭做了，电不够用", 16.5, CREAM, BODY, True)
    txt(s, 0.62, 5.72, 6.26, 0.75, "4小时，刚好把午后的阳光，搬到晚饭桌上。",
        18, INK, SERIF, True, spacing=1.4)

    cw = 2.95
    for i, (num, desc) in enumerate([
        ("2.6 亿度", "约相当于10万户家庭\n一年的用电量（估算）"),
        ("4.9 亿元", "折合约1.2元/瓦时\n长时储能的现实成本"),
    ]):
        x = 0.62 + i * (cw + 0.36)
        rect(s, x, 6.85, cw, 1.85, fill=RGBColor(0xEC, 0xE7, 0xD9), radius=0.05)
        txt(s, x + 0.25, 7.02, cw - 0.5, 0.55, num, 25, TEAL, SERIF, True)
        txt(s, x + 0.25, 7.65, cw - 0.45, 0.9, desc, 12.5, GRAY, BODY, False, spacing=1.45)

    rect(s, 0.62, 9.05, 6.26, 2.15, fill=DARKCARD, radius=0.05)
    txt(s, 0.92, 9.28, 5.65, 1.75,
        "华坪在金沙江畔，水电富集、光伏增长快，\n又是清洁载能产业园区——\n发的电就近存、就近用，\n不用千里迢迢送出去。",
        14.5, CREAM, BODY, False, spacing=1.55)
    pageno(s, 9)

    # ===== 10 结尾 =====
    s = new(prs, INK)
    for i, c in enumerate([V_PURPLE, V_GREEN, V_BLUE, V_YELLOW]):
        rect(s, i * 1.875, 0, 1.875, 0.14, fill=c, shape=MSO_SHAPE.RECTANGLE)
    txt(s, 0.62, 1.35, 6.2, 0.3, "结 语", 12, AMBER, BODY, True, spc=300)
    txt(s, 0.62, 2.0, 6.3, 4.9, "把电，\n存成一杯\n会变色的水。", 54, CREAM, SERIF, True, spacing=1.3)
    line(s, 0.62, 7.55, 3.4, 7.55, RGBColor(0x5A, 0x6B, 0x65), 1)
    txt(s, 0.62, 7.85, 6.26, 1.0,
        "下一次停电焦虑，\n也许会被一座山谷悄悄接住。", 20, RGBColor(0xD8, 0xE4, 0xDF), BODY, False, spacing=1.6)
    txt(s, 0.62, 10.35, 6.26, 0.35, "2026.12.01", 12, AMBER, BODY, True, spc=150)
    txt(s, 0.62, 10.8, 6.26, 0.8,
        "资料来源：新华网、科技日报、云南日报、\n南方电网储能、ABC News / UNSW\n图片：AI 生成　·　版式：Trae",
        9.5, RGBColor(0x8A, 0x9A, 0x95), BODY, False, spacing=1.5)

    out = os.path.join(OUT, "全钒液流储能_一杯会变色的电.pptx")
    prs.save(out)
    print("saved", out)

if __name__ == "__main__":
    prep_images()
    build()
