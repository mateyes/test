#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日热点 → 内容交付 生成器
------------------------------------------------
设计原则（便于 AI 环境准确搜索与稳定生成）:
  1. 内容与渲染分离：AI 检索核实事实后写入 content_YYYYMMDD.json（带来源标注，便于人工审核、减少幻觉）；
     本脚本只负责确定性渲染，不编造任何内容。
  2. 一键产出全部交付物：竖版手机友好 PPT（无 AI 水印）→ 兼容 Office2003 的 .ppt；PPT 分拆图片；PDF；短文 TXT + Word(.doc)。
  3. 全部文件归档到 github/mateyes/test/<日期>/。

用法:
  python3 generate.py content_20261210.json
"""
import json, os, sys, subprocess, shutil, re, html
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

from docx import Document
from docx.shared import Pt as DPt, RGBColor as DRGB
from docx.oxml.ns import qn as dqn
from docx.enum.text import WD_ALIGN_PARAGRAPH

# ---------- 配色与字体 ----------
FONT = "Noto Sans CJK SC"
BG_TOP    = RGBColor(0x0a, 0x1a, 0x33)   # 深海军蓝（上）
BG_BOTTOM = RGBColor(0x14, 0x3a, 0x6e)   # 中蓝（下）
ACCENT    = RGBColor(0xff, 0xb3, 0x47)   # 暖橙
ACCENT2   = RGBColor(0xff, 0xd1, 0x66)   # 浅金
WHITE     = RGBColor(0xf5, 0xf7, 0xfa)
MUTED     = RGBColor(0xc8, 0xd4, 0xe6)

# 竖版 9:16（手机友好）
SW = 6858000   # 7.5 in
SH = 12192000  # 13.333 in


def set_run_font(run, name=FONT):
    """同时设置西文与东亚字体，确保中文渲染正确。"""
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is not None:
            rPr.remove(el)
    ea = rPr.makeelement(qn("a:ea"), {"typeface": name})
    rPr.append(ea)
    cs = rPr.makeelement(qn("a:cs"), {"typeface": name})
    rPr.append(cs)


def add_bg(slide):
    """整页渐变背景，并置于底层。"""
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    bg.line.fill.background()
    f = bg.fill
    f.gradient()
    f.gradient_stops[0].color.rgb = BG_TOP
    f.gradient_stops[1].color.rgb = BG_BOTTOM
    f.gradient_angle = 90
    sp = bg._element
    sp.getparent().remove(sp)
    slide.shapes._spTree.insert(2, sp)


def add_rect(slide, x, y, w, h, fill, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
    shp.shadow.inherit = False
    return shp


def add_text(slide, x, y, w, h, text, size=24, bold=False, color=WHITE,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.15):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.bold = bold
        r.font.color.rgb = color
        set_run_font(r)
    return tb


def add_bullets(slide, x, y, w, h, bullets, size=26, space_after=14):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(0)
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.25
        r1 = p.add_run(); r1.text = "●  "
        r1.font.size = Pt(size); r1.font.bold = True
        r1.font.color.rgb = ACCENT; set_run_font(r1)
        r2 = p.add_run(); r2.text = b
        r2.font.size = Pt(size); r2.font.color.rgb = WHITE; set_run_font(r2)
    return tb


def add_kicker_title(slide, kicker, title, top=Inches(0.9)):
    # kicker
    add_text(slide, Inches(0.7), top, Inches(6.1), Inches(0.5),
             kicker, size=18, bold=True, color=ACCENT2)
    # title
    add_text(slide, Inches(0.7), top + Inches(0.55), Inches(6.1), Inches(1.6),
             title, size=40, bold=True, color=WHITE, line_spacing=1.05)
    # 装饰短线
    add_rect(slide, Inches(0.72), top + Inches(0.46), Inches(0.9), Emu(38000), ACCENT)


def add_page_no(slide, idx, total):
    add_text(slide, Inches(5.9), Inches(12.5), Inches(1.3), Inches(0.4),
             f"{idx:02d} / {total:02d}", size=12, color=MUTED, align=PP_ALIGN.RIGHT)


def add_sources_footer(slide, note):
    add_text(slide, Inches(0.7), Inches(12.5), Inches(5.5), Inches(0.4),
             note, size=10, color=MUTED)


# ---------- 各页布局 ----------
def render_cover(slide, s):
    add_bg(slide)
    # 顶部装饰
    add_rect(slide, 0, 0, SW, Inches(0.18), ACCENT)
    add_text(slide, Inches(0.7), Inches(1.3), Inches(6.1), Inches(0.5),
             s["kicker"], size=20, bold=True, color=ACCENT2)
    add_text(slide, Inches(0.7), Inches(2.0), Inches(6.1), Inches(2.6),
             s["title"], size=58, bold=True, color=WHITE, line_spacing=1.0)
    add_rect(slide, Inches(0.72), Inches(2.0), Inches(0.6), Emu(42000), ACCENT)
    add_text(slide, Inches(0.7), Inches(4.7), Inches(6.1), Inches(1.2),
             s["subtitle"], size=30, color=ACCENT2, bold=True)
    # 中部留白
    add_text(slide, Inches(0.7), Inches(10.6), Inches(6.1), Inches(0.6),
             s["meta"], size=18, color=MUTED)
    add_text(slide, Inches(0.7), Inches(11.3), Inches(6.1), Inches(0.5),
             "每日热点 · 知识挖掘", size=14, color=MUTED)


def render_content(slide, s, idx, total, note):
    add_bg(slide)
    add_rect(slide, 0, 0, SW, Inches(0.14), ACCENT)
    add_kicker_title(slide, s["kicker"], s["title"])
    add_bullets(slide, Inches(0.7), Inches(3.3), Inches(6.1), Inches(8.6),
                s["bullets"], size=26)
    add_page_no(slide, idx, total)
    add_sources_footer(slide, note)


def render_story(slide, s, idx, total, note):
    add_bg(slide)
    add_rect(slide, 0, 0, SW, Inches(0.14), ACCENT)
    add_kicker_title(slide, s["kicker"], s["title"])
    # 引言框
    bx, by, bw, bh = Inches(0.6), Inches(3.35), Inches(6.3), Inches(4.5)
    box = add_rect(slide, bx, by, bw, bh, RGBColor(0x0f, 0x27, 0x4d), line=ACCENT)
    add_rect(slide, bx, by, Inches(0.12), bh, ACCENT)  # 左侧强调条
    tb = slide.shapes.add_textbox(bx + Inches(0.35), by + Inches(0.3),
                                  bw - Inches(0.6), bh - Inches(0.5))
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.line_spacing = 1.35
    r = p.add_run(); r.text = "“"
    r.font.size = Pt(44); r.font.bold = True; r.font.color.rgb = ACCENT; set_run_font(r)
    r2 = p.add_run(); r2.text = s["quote"].strip("“”")
    r2.font.size = Pt(24); r2.font.color.rgb = WHITE; r2.font.bold = False; set_run_font(r2)
    # bullet 区
    add_bullets(slide, Inches(0.7), Inches(8.05), Inches(6.1), Inches(4.3),
                s["bullets"], size=20, space_after=10)
    add_page_no(slide, idx, total)
    add_sources_footer(slide, note)


def render_ending(slide, s, idx, total, note):
    add_bg(slide)
    add_rect(slide, 0, 0, SW, Inches(0.14), ACCENT)
    add_text(slide, Inches(0.7), Inches(1.2), Inches(6.1), Inches(0.5),
             s["kicker"], size=18, bold=True, color=ACCENT2)
    add_text(slide, Inches(0.7), Inches(2.2), Inches(6.1), Inches(2.0),
             s["title"], size=46, bold=True, color=WHITE, line_spacing=1.05)
    add_rect(slide, Inches(0.72), Inches(2.1), Inches(0.9), Emu(42000), ACCENT)
    add_bullets(slide, Inches(0.7), Inches(5.0), Inches(6.1), Inches(6.5),
                s["bullets"], size=28)
    add_text(slide, Inches(0.7), Inches(11.6), Inches(6.1), Inches(0.5),
             "—— 向上飞行的轨迹 ——", size=16, color=ACCENT2,
             align=PP_ALIGN.CENTER)
    add_page_no(slide, idx, total)
    add_sources_footer(slide, note)


LAYOUTS = {"cover": render_cover, "content": render_content,
           "story": render_story, "ending": render_ending}


def build_pptx(content, out_path):
    prs = Presentation()
    prs.slide_width = SW
    prs.slide_height = SH
    blank = prs.slide_layouts[6]
    n = len(content["slides"])
    for i, s in enumerate(content["slides"], 1):
        slide = prs.slides.add_slide(blank)
        fn = LAYOUTS.get(s["layout"], render_content)
        if s["layout"] == "cover":
            fn(slide, s)
        else:
            fn(slide, s, i, n, content["sources_note"])
    prs.save(out_path)
    return n


# ---------- Word ----------
def set_docx_font(run, size=12, bold=False, color=None):
    run.font.name = FONT
    run._element.rPr.rFonts.set(dqn("w:eastAsia"), FONT)
    run.font.size = DPt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = DRGB(*color)


def build_docx(content, out_path):
    doc = Document()
    # 页面默认字体
    style = doc.styles["Normal"]
    style.font.name = FONT
    style.element.rPr.rFonts.set(dqn("w:eastAsia"), FONT)
    style.font.size = DPt(14)

    # 标题
    h = doc.add_paragraph()
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = h.add_run(content["article"]["title"])
    set_docx_font(r, size=22, bold=True, color=(0x0a, 0x1a, 0x33))

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = meta.add_run(f"—— 今日热点 · {content['date_cn']} ——")
    set_docx_font(r, size=11, color=(0x88, 0x88, 0x88))

    for para in content["article"]["body"].split("\n"):
        if para.strip() == "":
            doc.add_paragraph()
            continue
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = DPt(28)
        p.paragraph_format.line_spacing = 1.6
        r = p.add_run(para)
        set_docx_font(r, size=14)

    doc.add_paragraph()
    src = doc.add_paragraph()
    r = src.add_run(content["sources_note"])
    set_docx_font(r, size=10, color=(0x88, 0x88, 0x88))
    doc.save(out_path)


# ---------- 工具 ----------
def sh(*args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        print("[CMD FAIL]", " ".join(args), file=sys.stderr)
        print(r.stdout, r.stderr, file=sys.stderr)
        raise SystemExit(1)
    return r


def slug(s, idx):
    s = re.sub(r"[\\/:*?\"<>|\s]+", "_", s)
    s = s[:12]
    return f"{idx:02d}_{s}.png"


def build_index_html(out_dir, pngs, deck_title, date_cn):
    imgs = "\n".join(
        f'  <img class="slide" src="{html.escape(p)}" alt="" loading="lazy">'
        for p in pngs)
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>{html.escape(deck_title)}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#0b1f3a;font-family:-apple-system,"Microsoft YaHei",sans-serif}}
.deck{{display:flex;flex-direction:column;align-items:center;padding:12px 0 40px;gap:12px}}
.slide{{width:100%;max-width:480px;border-radius:6px;box-shadow:0 2px 18px rgba(0,0,0,.45);background:#fff;display:block}}
.header{{position:sticky;top:0;z-index:9;background:rgba(11,31,58,.92);padding:12px 16px;backdrop-filter:blur(6px);display:flex;justify-content:space-between;align-items:center}}
.header h1{{font-size:15px;color:#ffb347;font-weight:700}}
.header .meta{{font-size:11px;color:#9ec5ff}}
.progress{{position:fixed;right:10px;bottom:24px;z-index:9;background:rgba(255,107,53,.92);color:#fff;padding:6px 12px;border-radius:20px;font-size:12px;font-weight:700;box-shadow:0 3px 12px rgba(255,107,53,.5);transition:opacity .3s}}
.progress.hide{{opacity:0}}
.footer{{text-align:center;padding:20px}}
</style></head><body>
<div class="header"><h1>{html.escape(deck_title)}</h1><span class="meta">{date_cn}</span></div>
<div class="deck" id="deck">
{imgs}
</div>
<div class="progress" id="progress">1 / {len(pngs)}</div>
<div class="footer"></div>
<script>
const slides=document.querySelectorAll('.slide');const prog=document.getElementById('progress');let t;
function up(){{const h=window.innerHeight;let idx=0;slides.forEach((el,i)=>{{const r=el.getBoundingClientRect();if(r.top+r.height/2<h*0.7)idx=i+1}});prog.textContent=idx+' / '+slides.length;prog.classList.remove('hide');clearTimeout(t);t=setTimeout(()=>prog.classList.add('hide'),1500)}}
window.addEventListener('scroll',up,{{passive:true}});window.addEventListener('resize',up);up();
</script></body></html>"""
    (out_dir / "index.html").write_text(doc, encoding="utf-8")


def main():
    if len(sys.argv) < 2:
        print("用法: python3 generate.py content_YYYYMMDD.json"); sys.exit(1)
    content_path = Path(sys.argv[1])
    content = json.loads(content_path.read_text(encoding="utf-8"))
    date = content["date"]
    base = Path("/workspace/github/mateyes/test") / date
    base.mkdir(parents=True, exist_ok=True)
    work = Path("/tmp/hotspot_build"); work.mkdir(parents=True, exist_ok=True)

    name = f"{date}_{content['title']}"
    pptx = work / f"{name}.pptx"
    pdf = work / f"{name}.pdf"
    ppt = work / f"{name}.ppt"

    # 1) PPTX
    n = build_pptx(content, pptx)
    print(f"[OK] PPTX 构建完成：{pptx.name}（{n} 页）")

    # 2) PPT → PDF / PPT(Office2003)
    sh("soffice", "--headless", "--convert-to", "pdf", "--outdir", str(work), str(pptx))
    sh("soffice", "--headless", "--convert-to", "ppt:MS PowerPoint 97",
       "--outdir", str(work), str(pptx))
    print("[OK] 已转换为 PDF 与 .ppt（兼容 Office 2003）")

    # 3) PDF 分拆为图片
    img_tmp = work / "imgs"; img_tmp.mkdir(exist_ok=True)
    sh("pdftoppm", "-png", "-r", "150", str(pdf), str(img_tmp / "slide"))
    png_files = sorted(img_tmp.glob("slide-*.png"))
    # 按页码排序（pdftoppm 输出 slide-1.png ...）
    png_files.sort(key=lambda p: int(p.stem.split("-")[1]))
    png_names = []
    for i, src in enumerate(png_files, 1):
        s = content["slides"][i - 1]
        label = s["title"] if s["layout"] != "cover" else "封面"
        dst = base / slug(label, i)
        shutil.copyfile(src, dst)
        png_names.append(dst.name)
    print(f"[OK] 已分拆 {len(png_files)} 张图片")

    # 4) 短文：TXT + DOCX → DOC(Office2003)
    art = content["article"]
    txt = base / f"{date}_{art['title']}.txt"
    txt.write_text(art["title"] + "\n\n" + art["body"].strip() + "\n", encoding="utf-8")
    docx = work / f"{date}_{art['title']}.docx"
    build_docx(content, docx)
    sh("soffice", "--headless", "--convert-to", "doc:MS Word 97",
       "--outdir", str(work), str(docx))
    doc = work / f"{date}_{art['title']}.doc"
    print("[OK] 短文已输出 TXT 与 .doc（兼容 Office 2003）")

    # 5) 归档所有文件到目标目录
    shutil.copyfile(pptx, base / pptx.name)
    shutil.copyfile(pdf, base / pdf.name)
    shutil.copyfile(ppt, base / ppt.name)
    shutil.copyfile(docx, base / docx.name)
    shutil.copyfile(doc, base / doc.name)

    # 6) 手机端 HTML 预览
    build_index_html(base, png_names, content["deck_title"], content["date_cn"])

    print("\n全部交付物已生成：", base)
    for f in sorted(base.iterdir()):
        print("  -", f.name)


if __name__ == "__main__":
    main()
