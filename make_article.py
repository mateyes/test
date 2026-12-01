#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成短文 TXT 与 Word"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn

OUT = "/workspace/github/mateyes/test/20261201"

TITLE = "一杯会变色的电"

LEAD = "11月28日，云南丽江华坪，一座山谷里的“充电宝”悄悄并网。"

PARAS = [
    "11月28日，云南丽江华坪，一座山谷里的“充电宝”并网：100兆瓦/400兆瓦时，4小时长时储能，投资4.9亿元。它不靠锂，而是把电存进两大罐液体——全钒液流电池。",
    "走近看，会发现四种颜色：紫、绿、蓝、黄。它们其实是同一种金属——钒——的四种价态。充电时，正极的蓝V⁴⁺变黄V⁵⁺，负极的绿V³⁺变紫V²⁺；放电时再原路返回。所谓充放电，不过是让钒离子“换身衣服”。",
    "这身“衣服”来之不易。上世纪70年代，NASA造出铁铬液流电池，可两种离子总爱隔着膜“串门”，电池越用越虚。1986年，悉尼的Skyllas-Kazacos干脆让两边都用钒，只是价态不同——同门兄弟串门，谁也污染不了谁。她后来回忆：“我们比时代早了20年。”",
    "它天生不燃，电解液几乎不衰减，寿命可超20年。代价是能量密度低、初装贵，所以它守在电站，而不是钻进手机。一年调节2.6亿度电，约是10万户家庭一年的用电量。",
    "更妙的是“构网型”。过去新能源像跟唱的人，电网一变就慌；它却自带节拍器，主动撑住电压和频率，甚至能“黑启动”。",
    "钒也不遥远。1801年它在墨西哥被发现，却被巴黎误判成“脏铬”；直到1830年才以北欧女神Vanadís之名正名。今天，它从攀枝花的钢铁渣里走来，在云南的山谷里，把午后的阳光存到晚饭桌上。",
    "一杯会变色的水，正替我们存下黄昏。",
]

SOURCE = "资料来源：新华网、科技日报、云南日报、南方电网储能、ABC News / UNSW"

def char_count():
    body = "".join(PARAS)
    return len([c for c in body if c.strip()])

def write_txt():
    lines = [TITLE, "", "—— 云南首个构网型全钒液流储能电站并网", ""]
    for p in PARAS:
        lines += [p, ""]
    lines += ["—— " + SOURCE]
    path = os.path.join(OUT, "短文_一杯会变色的电.txt")
    with open(path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(lines))
    return path

def set_font(run, name, size, color=None, bold=False):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), name)

def write_docx():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.6); sec.right_margin = Cm(2.6)
    sec.top_margin = Cm(2.4); sec.bottom_margin = Cm(2.2)

    # 默认样式
    st = doc.styles['Normal']
    st.font.name = '宋体'
    st.font.size = Pt(12)
    st._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(TITLE)
    set_font(r, '微软雅黑', 22, RGBColor(0x0E, 0x5E, 0x55), True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("今日热点 · 2026.12.01 · 能源")
    set_font(r, '微软雅黑', 10, RGBColor(0x8A, 0x8A, 0x8A), False)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("—— 云南首个构网型全钒液流储能电站并网")
    set_font(r, '楷体', 11, RGBColor(0x5E, 0x6A, 0x66), False)

    for text in PARAS:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Pt(24)
        pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        pf.line_spacing = 1.6
        pf.space_after = Pt(6)
        r = p.add_run(text)
        set_font(r, '宋体', 12, RGBColor(0x22, 0x22, 0x22), False)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    r = p.add_run(SOURCE)
    set_font(r, '微软雅黑', 9, RGBColor(0x99, 0x99, 0x99), False)

    path = os.path.join(OUT, "短文_一杯会变色的电.docx")
    doc.save(path)
    return path

if __name__ == "__main__":
    print("正文字数：", char_count())
    print(write_txt())
    print(write_docx())
