#!/usr/bin/env python3
"""生成 2026.12.10 每日热点内容交付物。

从 content_YYYYMMDD.json 读取事实，生成：
  - PPTX → (libreoffice 转) .ppt / .pdf / 每页 PNG
  - 短文 .txt → (pandoc 转) .docx / .doc
"""

import json
import os
import sys
import subprocess
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

BASE_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "content_20261210.json"

# ============ 配色（清爽蓝绿 + 橙红强调） ============
COLOR_DARK = RGBColor(0x1A, 0x2A, 0x3A)     # 深蓝（主标题）
COLOR_MAIN = RGBColor(0x2B, 0x8F, 0xBD)     # 品牌蓝（次标题/强调）
COLOR_ACCENT = RGBColor(0xFF, 0x6B, 0x35)   # 活力橙（高亮）
COLOR_GREEN = RGBColor(0x2E, 0xCC, 0x71)    # 正绿（正面标记）
COLOR_RED = RGBColor(0xE7, 0x4C, 0x3C)      # 警示红（负面标记）
COLOR_LIGHT = RGBColor(0xF5, 0xF8, 0xFA)    # 淡背景
COLOR_TEXT = RGBColor(0x33, 0x33, 0x33)     # 正文灰
COLOR_SUB = RGBColor(0x77, 0x88, 0x99)      # 辅助灰
COLOR_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
COLOR_QUOTE = RGBColor(0x4A, 0x6B, 0x8A)    # 引用蓝

# ============ 尺寸（竖版 9:16，7.5 x 13.33 英寸） ============
SLIDE_W = Inches(7.5)
SLIDE_H = Inches(13.33)

FONT_TITLE = "Noto Sans CJK SC"
FONT_EN = "Segoe UI"


def add_textbox(slide, left, top, width, height, text, font_size=24,
                bold=False, color=COLOR_TEXT, align=PP_ALIGN.LEFT,
                font_name=FONT_TITLE, line_spacing=1.2):
    """快捷添加文本框。"""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)

    # 多行支持
    for i, line in enumerate(text.split("\n")):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = line
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font_name
        # 东亚字体
        try:
            run.font._element.set(
                '{http://schemas.openxmlformats.org/drawingml/2006/main}ea',
                font_name
            )
        except Exception:
            pass
    return txBox


def add_background(slide, color=COLOR_LIGHT):
    """填充纯色背景。"""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_footer(slide, page_num, total, sources_note):
    """页脚：页码 + 来源。"""
    # 底部分隔线
    line_shape = slide.shapes.add_shape(
        1,  # rectangle
        Inches(0.5), Inches(12.65), Inches(6.5), Pt(1.5)
    )
    line_shape.fill.solid()
    line_shape.fill.fore_color.rgb = COLOR_MAIN
    line_shape.line.fill.background()

    # 来源
    add_textbox(slide,
                Inches(0.5), Inches(12.72),
                Inches(5.5), Inches(0.4),
                sources_note[:42],
                font_size=9, color=COLOR_SUB)

    # 页码
    add_textbox(slide,
                Inches(6.0), Inches(12.72),
                Inches(1.0), Inches(0.4),
                f"{page_num} / {total}",
                font_size=11, bold=True, color=COLOR_MAIN,
                align=PP_ALIGN.RIGHT)


def make_cover(prs, slide_data, date_cn):
    """封面页。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    add_background(slide, COLOR_DARK)

    # 顶部 kicker
    add_textbox(slide,
                Inches(0.7), Inches(1.2),
                Inches(6.1), Inches(0.6),
                slide_data["kicker"],
                font_size=18, color=COLOR_MAIN, bold=True)

    # 主标题
    add_textbox(slide,
                Inches(0.7), Inches(3.0),
                Inches(6.1), Inches(2.2),
                slide_data["title"],
                font_size=56, bold=True, color=COLOR_WHITE,
                line_spacing=1.15)

    # 副标题
    add_textbox(slide,
                Inches(0.7), Inches(5.4),
                Inches(6.1), Inches(1.2),
                slide_data.get("subtitle", ""),
                font_size=32, color=COLOR_ACCENT, bold=True)

    # 装饰横线
    line = slide.shapes.add_shape(
        1, Inches(0.7), Inches(7.0), Inches(2.0), Pt(4)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = COLOR_ACCENT
    line.line.fill.background()

    # 描述点
    for i, bullet in enumerate(slide_data["bullets"]):
        add_textbox(slide,
                    Inches(0.7), Inches(7.35 + i * 0.5),
                    Inches(6.1), Inches(0.45),
                    "● " + bullet,
                    font_size=24, color=COLOR_WHITE)

    # 底部日期
    add_textbox(slide,
                Inches(0.7), Inches(12.2),
                Inches(6.1), Inches(0.5),
                f"北京 · {date_cn}",
                font_size=14, color=COLOR_SUB)

    # 页码（封面弱化）
    add_textbox(slide,
                Inches(6.0), Inches(12.72),
                Inches(1.0), Inches(0.4),
                f"1 / {len(prs.slides)}",
                font_size=11, color=COLOR_SUB,
                align=PP_ALIGN.RIGHT)


def make_content_slide(prs, slide_data, page_num, total, sources_note):
    """内容页通用模板。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide, COLOR_LIGHT)

    # 左侧彩色装饰条
    bar = slide.shapes.add_shape(
        1, Inches(0), Inches(0), Pt(8), SLIDE_H
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = COLOR_MAIN
    bar.line.fill.background()

    # kicker（小标签）
    add_textbox(slide,
                Inches(0.7), Inches(0.6),
                Inches(6.1), Inches(0.5),
                slide_data["kicker"],
                font_size=16, bold=True, color=COLOR_ACCENT)

    # 主标题
    add_textbox(slide,
                Inches(0.7), Inches(1.1),
                Inches(6.1), Inches(1.1),
                slide_data["title"],
                font_size=40, bold=True, color=COLOR_DARK,
                line_spacing=1.1)

    # 标题下装饰线
    line = slide.shapes.add_shape(
        1, Inches(0.7), Inches(2.25), Inches(1.5), Pt(3)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = COLOR_MAIN
    line.line.fill.background()

    # 要点列表
    bullets = slide_data["bullets"]
    # 动态分配垂直空间
    bullet_height = Inches(0.85)
    top_start = Inches(2.6)
    for i, bullet in enumerate(bullets):
        top = top_start + bullet_height * i
        # 判断图标
        prefix = ""
        bullet_color = COLOR_TEXT
        if bullet.startswith("✅"):
            prefix = "✅  "
            bullet_color = COLOR_GREEN
            body = bullet.replace("✅", "", 1).strip()
        elif bullet.startswith("❌"):
            prefix = "❌  "
            bullet_color = COLOR_RED
            body = bullet.replace("❌", "", 1).strip()
        elif bullet.startswith("→"):
            prefix = "→  "
            bullet_color = COLOR_MAIN
            body = bullet
        else:
            prefix = "●  "
            body = bullet

        add_textbox(slide,
                    Inches(0.8), top,
                    Inches(6.0), bullet_height,
                    prefix + body,
                    font_size=26, color=bullet_color, line_spacing=1.25)

    # 引用（如果有）
    quote = slide_data.get("quote", "")
    if quote:
        add_textbox(slide,
                    Inches(0.9), top_start + bullet_height * len(bullets) + Inches(0.2),
                    Inches(5.7), Inches(2.5),
                    "「" + quote + "」",
                    font_size=22, color=COLOR_QUOTE, font_name=FONT_TITLE,
                    line_spacing=1.3)

    add_footer(slide, page_num, total, sources_note)


def make_ending(prs, slide_data, page_num, total, sources_note):
    """结尾页。"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide, COLOR_DARK)

    # kicker
    add_textbox(slide,
                Inches(0.7), Inches(1.5),
                Inches(6.1), Inches(0.6),
                slide_data["kicker"],
                font_size=22, bold=True, color=COLOR_ACCENT)

    # 主标题
    add_textbox(slide,
                Inches(0.7), Inches(2.3),
                Inches(6.1), Inches(1.8),
                slide_data["title"],
                font_size=52, bold=True, color=COLOR_WHITE,
                line_spacing=1.15)

    # 分隔线
    line = slide.shapes.add_shape(
        1, Inches(0.7), Inches(4.3), Inches(2.5), Pt(4)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = COLOR_ACCENT
    line.line.fill.background()

    # 三句话要点
    for i, bullet in enumerate(slide_data["bullets"]):
        add_textbox(slide,
                    Inches(0.7), Inches(4.8 + i * 1.2),
                    Inches(6.1), Inches(1.0),
                    bullet,
                    font_size=28, bold=True, color=COLOR_WHITE,
                    line_spacing=1.2)

    # 结语引用
    quote = slide_data.get("quote", "")
    if quote:
        add_textbox(slide,
                    Inches(0.7), Inches(8.8),
                    Inches(6.1), Inches(1.5),
                    "「" + quote + "」",
                    font_size=22, color=COLOR_MAIN, line_spacing=1.3)

    # 页脚
    add_textbox(slide,
                Inches(0.7), Inches(12.2),
                Inches(6.1), Inches(0.5),
                sources_note[:50],
                font_size=10, color=COLOR_SUB)

    add_textbox(slide,
                Inches(6.0), Inches(12.72),
                Inches(1.0), Inches(0.4),
                f"{page_num} / {total}",
                font_size=11, color=COLOR_WHITE,
                align=PP_ALIGN.RIGHT)


def generate_pptx(content, out_path):
    """生成 PPTX。"""
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    slides = content["slides"]
    total = len(slides)
    sources_note = content["sources_note"]

    for i, slide_data in enumerate(slides):
        page_num = i + 1
        layout = slide_data["layout"]
        if layout == "cover":
            make_cover(prs, slide_data, content["date_cn"])
        elif layout == "ending":
            make_ending(prs, slide_data, page_num, total, sources_note)
        else:
            make_content_slide(prs, slide_data, page_num, total, sources_note)

    prs.save(str(out_path))
    print(f"✓ PPTX 已生成: {out_path}")


def export_pptx_to_pdf(pptx_path, pdf_path):
    """用 libreoffice 转 PDF。"""
    cmd = [
        "libreoffice", "--headless", "--convert-to", "pdf",
        "--outdir", str(pdf_path.parent),
        str(pptx_path)
    ]
    subprocess.run(cmd, check=True, timeout=180)
    print(f"✓ PDF 已生成: {pdf_path}")


def export_pptx_to_ppt(pptx_path, ppt_path):
    """用 libreoffice 转 .ppt（PowerPoint 97-2003）。"""
    cmd = [
        "libreoffice", "--headless", "--convert-to", "ppt",
        "--outdir", str(ppt_path.parent),
        str(pptx_path)
    ]
    subprocess.run(cmd, check=True, timeout=180)
    print(f"✓ PPT 已生成: {ppt_path}")


def split_pdf_to_pngs(pdf_path, out_dir):
    """用 pdftoppm 把 PDF 每页转 PNG。"""
    prefix = "slide"
    cmd = ["pdftoppm", "-r", "150", "-png", str(pdf_path),
           str(out_dir / prefix)]
    subprocess.run(cmd, check=True, timeout=120)

    # 重命名为 01_xxx.png 格式
    import re
    pngs = sorted(out_dir.glob(f"{prefix}-*.png"))
    renames = []
    for idx, p in enumerate(pngs, start=1):
        new_name = f"{idx:02d}_slide.png"
        p.rename(out_dir / new_name)
        renames.append(new_name)
    print(f"✓ {len(renames)} 张 PNG 已生成: {out_dir}/")
    return renames


def generate_article(content, out_dir):
    """生成短文 TXT / DOCX / DOC。"""
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor as DocRGB
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    article = content["article"]
    date = content["date"]
    safe_title = article["title"].replace("/", "_").replace("\\", "_")
    base_name = f"{date}_{safe_title}"

    txt_path = out_dir / f"{base_name}.txt"
    docx_path = out_dir / f"{base_name}.docx"
    doc_path = out_dir / f"{base_name}.doc"

    # 写 TXT（UTF-8）
    full_text = f"{article['title']}\n\n{article['body']}\n"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(full_text)
    print(f"✓ TXT 已生成: {txt_path}")

    # 用 python-docx 直接生成 DOCX
    doc = Document()
    # 页面宽度稍微调一下
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1.2)
        section.right_margin = Inches(1.2)

    # 标题
    h = doc.add_heading(article["title"], level=0)
    for run in h.runs:
        run.font.size = Pt(22)
        run.font.bold = True
        run.font.color.rgb = DocRGB(0x1A, 0x2A, 0x3A)

    # 日期副标题
    sub = doc.add_paragraph()
    sub_run = sub.add_run(f"2026.12.10 · 生活健康科普")
    sub_run.font.size = Pt(11)
    sub_run.font.color.rgb = DocRGB(0x77, 0x88, 0x99)
    sub.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    # 正文段落
    paras = article["body"].strip().split("\n")
    for para_text in paras:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(24)  # 首行缩进
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(para_text.strip())
        run.font.size = Pt(12)
        run.font.name = "Noto Sans CJK SC"

    # 来源页脚
    doc.add_paragraph()
    src = doc.add_paragraph()
    src_run = src.add_run(content["sources_note"])
    src_run.font.size = Pt(9)
    src_run.font.color.rgb = DocRGB(0x77, 0x88, 0x99)
    src.alignment = WD_ALIGN_PARAGRAPH.LEFT

    doc.save(str(docx_path))
    print(f"✓ DOCX 已生成: {docx_path}")

    # 清理 DOCX 元数据
    cleanup_office_metadata(docx_path)
    print("✓ DOCX 元数据已清理")

    # DOCX → DOC（libreoffice）
    cmd_doc = [
        "libreoffice", "--headless", "--convert-to", "doc",
        "--outdir", str(out_dir),
        str(docx_path)
    ]
    subprocess.run(cmd_doc, check=True, timeout=120)
    print(f"✓ DOC 已生成: {doc_path}")


def cleanup_office_metadata(file_path):
    """清除 docProps/core.xml 中暴露生成工具的描述。"""
    import zipfile
    import shutil
    import tempfile
    import re

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        with zipfile.ZipFile(str(file_path), "r") as z:
            z.extractall(tmp)

        # 清理 docProps/core.xml
        core_xml = tmp / "docProps" / "core.xml"
        if core_xml.exists():
            text = core_xml.read_text(encoding="utf-8")
            # 删除所有可能暴露生成器的元数据
            for tag in ["dc:creator", "dc:description", "cp:lastModifiedBy",
                        "dc:publisher", "dc:contributor"]:
                text = re.sub(
                    rf"<{tag}>.*?</{tag}>",
                    f"<{tag}/>",
                    text,
                    flags=re.DOTALL
                )
            core_xml.write_text(text, encoding="utf-8")

        # 清理 docProps/app.xml 中的 Application
        app_xml = tmp / "docProps" / "app.xml"
        if app_xml.exists():
            text = app_xml.read_text(encoding="utf-8")
            text = re.sub(
                r"<Application>.*?</Application>",
                "<Application/>",
                text,
                flags=re.DOTALL
            )
            app_xml.write_text(text, encoding="utf-8")

        # 重新打包
        new_zip = file_path.with_suffix(file_path.suffix + ".tmp")
        with zipfile.ZipFile(str(new_zip), "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(tmp.rglob("*")):
                if p.is_file():
                    z.write(str(p), str(p.relative_to(tmp)))
        shutil.move(str(new_zip), str(file_path))


def rename_pngs_with_titles(png_dir, slides, deck_title):
    """用 PPT 页标题重命名 PNG 文件。"""
    safe = lambda s: re.sub(r'[\\/:*?"<>|\s]+', '_', s)[:20]
    import re
    pngs = sorted(png_dir.glob("*.png"))
    for idx, p in enumerate(pngs, start=1):
        if idx - 1 < len(slides):
            slide_title = slides[idx - 1]["title"]
            new_name = f"{idx:02d}_{safe(slide_title)}.png"
        else:
            new_name = p.name
        target = png_dir / new_name
        if p != target:
            p.rename(target)
    print("✓ PNG 文件已按页标题重命名")


def main():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        content = json.load(f)

    date = content["date"]
    out_dir = BASE_DIR

    # 清理旧产物（如果重新运行）
    for old in out_dir.glob(f"{date}_*"):
        pass  # 不强制删除

    # === 1. 生成 PPTX ===
    event_name = content["deck_title"].split("！")[0] if "！" in content["deck_title"] else "daily"
    pptx_path = out_dir / f"{date}_{event_name}.pptx"
    ppt_path = out_dir / f"{date}_{event_name}.ppt"
    pdf_path = out_dir / f"{date}_{event_name}.pdf"

    generate_pptx(content, pptx_path)

    # === 1.5 清理 PPTX 元数据（必须在 libreoffice 转换前） ===
    cleanup_office_metadata(pptx_path)
    print("✓ PPTX 元数据已清理")

    # === 2. 转 PPT 和 PDF ===
    export_pptx_to_ppt(pptx_path, ppt_path)
    export_pptx_to_pdf(pptx_path, pdf_path)

    # === 3. PDF 拆 PNG ===
    png_dir = out_dir
    # 确保 pdftoppm 可用
    try:
        import shutil
        if shutil.which("pdftoppm"):
            pngs = split_pdf_to_pngs(pdf_path, png_dir)
            rename_pngs_with_titles(png_dir, content["slides"], content["deck_title"])
        else:
            print("⚠ pdftoppm 未安装，跳过 PNG 拆分（尝试安装 poppler-utils）")
            # 尝试用 ImageMagick
            if shutil.which("convert"):
                print("   使用 ImageMagick 替代...")
                import subprocess as sp
                for i, slide in enumerate(content["slides"], start=1):
                    cmd = ["convert", "-density", "150",
                           f"{pdf_path}[{i-1}]",
                           str(out_dir / f"{i:02d}_slide.png")]
                    sp.run(cmd, check=True, timeout=60)
                print(f"✓ 已用 ImageMagick 生成 {len(content['slides'])} 张 PNG")
            else:
                print("   均不可用，请手动安装 poppler-utils 或 imagemagick")
    except Exception as e:
        print(f"⚠ PNG 拆分异常: {e}")

    # === 4. 生成短文 ===
    generate_article(content, out_dir)

    # === 5. 列出最终产物 ===
    print("\n=== 最终交付物 ===")
    for f in sorted(out_dir.iterdir()):
        if f.is_file():
            size_kb = f.stat().st_size / 1024
            print(f"  {f.name:<40s} {size_kb:>8.1f} KB")


if __name__ == "__main__":
    main()
