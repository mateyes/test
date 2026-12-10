#!/usr/bin/env python3
"""生成 2026.12.10 每日热点内容交付物（视觉优化版）。

视觉风格：轻松 · 清爽 · 有活力
设计张力：严谨医学科普 × 轻松生活表达
配色：深蓝 + 活力橙主导，薄荷绿 positive / 柔红 risk
背景 motif：圆/圆弧几何（呼应"喝水"主题）
"""

import json, os, sys, subprocess, re, zipfile, shutil, tempfile
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "content_20261210.json"

# ===================== 视觉系统（角色化配色）=====================
# Background / Surface
SURFACE_DARK = RGBColor(0x1B, 0x2A, 0x3B)      # 深蓝封面/结尾
SURFACE_LIGHT = RGBColor(0xF7, 0xFA, 0xFB)      # 浅色内容页
SURFACE_CARD = RGBColor(0xFF, 0xFF, 0xFF)       # 卡片白

# Text
TEXT_PRIMARY_DARK = RGBColor(0x1B, 0x2A, 0x3B)  # 浅色背景上的主文字
TEXT_SECONDARY = RGBColor(0x6B, 0x7A, 0x8D)     # 辅助说明灰
TEXT_MUTED = RGBColor(0x9E, 0xAB, 0xBA)         # 最弱层级

# Accent / Emphasis
ACCENT_CORAL = RGBColor(0xF4, 0x66, 0x4C)       # 活力橙红（主强调色）
ACCENT_TEAL = RGBColor(0x2D, 0xA5, 0xB5)        # 清新蓝绿（次强调）

# Semantic
POSITIVE_GREEN = RGBColor(0x34, 0xC7, 0x59)     # ✅ 正绿
POSITIVE_BG = RGBColor(0xE8, 0xF8, 0xEE)        # 正绿淡底
RISK_RED = RGBColor(0xEF, 0x44, 0x44)           # ❌ 柔红
RISK_BG = RGBColor(0xFE, 0xF2, 0xF2)            # 柔红淡底

# Structural
HAIRLINE = RGBColor(0xE2, 0xE8, 0xF0)           # 分隔线
WATERMARK_HAIRLINE = RGBColor(0x2D, 0xA5, 0xB5)  # 蓝色细装饰线

# 尺寸（竖版 9:16，7.5 x 13.33 英寸）
SLIDE_W = Inches(7.5)
SLIDE_H = Inches(13.33)
MARGIN_L = Inches(0.6)
MARGIN_R = Inches(0.6)
CONTENT_W = SLIDE_W - MARGIN_L - MARGIN_R  # 6.3 英寸

FONT_CN = "Noto Sans CJK SC"


# ===================== 工具函数 =====================

def _apply_ea_font(run, font_name):
    """设置东亚字体属性。"""
    try:
        ns = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
        run.font._element.set(ns + 'ea', font_name)
    except Exception:
        pass


def _add_paragraph(tf, text, font_size=24, bold=False, color=TEXT_PRIMARY_DARK,
                   align=PP_ALIGN.LEFT, line_spacing=1.25, space_before=0,
                   font_name=FONT_CN):
    """向 text_frame 添加段落。"""
    p = tf.add_paragraph() if len(tf.paragraphs) > 0 else tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    if space_before:
        p.space_before = Pt(space_before)
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font_name
    _apply_ea_font(run, font_name)
    return p, run


def add_textbox(slide, left, top, width, height, text, font_size=24,
                bold=False, color=TEXT_PRIMARY_DARK, align=PP_ALIGN.LEFT,
                font_name=FONT_CN, line_spacing=1.25):
    """快捷添加文本框（支持 \n 多行）。"""
    tx = slide.shapes.add_textbox(left, top, width, height)
    tf = tx.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(2)
    tf.margin_right = Pt(2)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)

    lines = text.split("\n") if text else [""]
    for i, line in enumerate(lines):
        p, run = _add_paragraph(
            tf, line, font_size, bold, color, align, line_spacing, 0, font_name
        )
    return tx


def add_rect(slide, left, top, width, height, fill, line=None):
    """添加矩形形状。"""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    return shape


def add_circle(slide, cx, cy, radius, fill, line=None):
    """添加圆形（cx/cy/radius 单位 Inches）。"""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.OVAL,
        cx - radius, cy - radius,
        radius * 2, radius * 2
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    return shape


def add_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_footer_bar(slide, page_num, total, sources_note, dark=False):
    """页脚：分隔线 + 来源 + 页码。"""
    line_color = ACCENT_CORAL if dark else WATERMARK_HAIRLINE
    line_y = Inches(12.60)

    # 分隔线
    add_rect(slide, MARGIN_L, line_y, CONTENT_W, Pt(2), line_color)

    # 来源
    note_color = TEXT_MUTED if dark else TEXT_SECONDARY
    add_textbox(slide,
                MARGIN_L, Inches(12.68),
                Inches(5.2), Inches(0.4),
                sources_note[:48],
                font_size=9, color=note_color)

    # 页码
    pg_color = RGBColor(0xFF, 0xFF, 0xFF) if dark else ACCENT_CORAL
    add_textbox(slide,
                Inches(6.3), Inches(12.68),
                Inches(0.9), Inches(0.4),
                f"{page_num} / {total}",
                font_size=12, bold=True, color=pg_color,
                align=PP_ALIGN.RIGHT)


# ===================== 装饰元素（背景 motif）=====================

def _add_cover_decorations(slide):
    """封面页装饰：大圆 + 小圆 + 蓝色块。"""
    # 右下角大圆（半透明层次）
    add_circle(slide, Inches(8.5), Inches(13.5), Inches(4.5),
               RGBColor(0x26, 0x3B, 0x52))

    # 右下角次大圆
    add_circle(slide, Inches(9.5), Inches(10.5), Inches(2.8),
               RGBColor(0x2E, 0x46, 0x5E))

    # 左下角小圆
    add_circle(slide, Inches(0.5), Inches(12.5), Inches(1.8),
               RGBColor(0x26, 0x3B, 0x52))


def _add_content_decorations(slide, slide_idx):
    """内容页装饰：左侧大块色带 + 右下角圆点 motif。"""
    # 左侧彩色装饰条（宽 0.18 英寸）
    add_rect(slide, Inches(0), Inches(0), Inches(0.18), SLIDE_H, ACCENT_CORAL)
    # 条上的白色小方块（节奏点）
    for y in [2.0, 4.5, 7.0, 9.5]:
        add_rect(slide, Inches(0.06), Inches(y), Inches(0.06), Inches(0.06),
                 RGBColor(0xFF, 0xFF, 0xFF))

    # 右下角 3 个渐小的蓝绿圆点（呼应水波纹）
    add_circle(slide, Inches(7.0), Inches(12.4), Inches(0.5),
               RGBColor(0xD6, 0xF2, 0xF5))
    add_circle(slide, Inches(7.15), Inches(12.3), Inches(0.28),
               RGBColor(0xB0, 0xE4, 0xEA))
    add_circle(slide, Inches(7.25), Inches(12.22), Inches(0.14),
               RGBColor(0x7E, 0xD3, 0xDC))


def _add_ending_decorations(slide):
    """结尾页装饰：大色带 + 顶部色带。"""
    # 顶部宽色带
    add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.05), ACCENT_CORAL)

    # 大橙色圆（左上）
    add_circle(slide, Inches(-1.0), Inches(2.0), Inches(3.5),
               RGBColor(0x30, 0x48, 0x5F))


# ===================== 页面生成 =====================

def make_cover(slide_data, date_cn, total_pages):
    """封面页：深蓝底 + 几何装饰 + 大标题。"""
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide, SURFACE_DARK)
    _add_cover_decorations(slide)

    # 顶部 kicker（胶囊标签感）
    add_textbox(slide,
                Inches(0.65), Inches(1.3),
                Inches(6.0), Inches(0.5),
                slide_data["kicker"],
                font_size=14, bold=False, color=ACCENT_TEAL)

    # 大主标题（居中偏上）
    add_textbox(slide,
                Inches(0.65), Inches(3.2),
                Inches(6.0), Inches(2.5),
                slide_data["title"],
                font_size=68, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF),
                line_spacing=1.08)

    # 副标题（橙色，在大标题下）
    add_textbox(slide,
                Inches(0.65), Inches(6.0),
                Inches(6.0), Inches(1.2),
                slide_data.get("subtitle", ""),
                font_size=34, bold=True, color=ACCENT_CORAL,
                line_spacing=1.15)

    # 短分隔线（橙色）
    add_rect(slide, Inches(0.65), Inches(7.4), Inches(1.8), Pt(4), ACCENT_CORAL)

    # 描述点
    for i, bullet in enumerate(slide_data["bullets"]):
        add_textbox(slide,
                    Inches(0.65), Inches(7.75 + i * 0.55),
                    Inches(6.0), Inches(0.5),
                    "◆  " + bullet,
                    font_size=22, color=RGBColor(0xD6, 0xE2, 0xEE))

    # 底部信息
    add_textbox(slide,
                Inches(0.65), Inches(12.0),
                Inches(3.0), Inches(0.5),
                f"北京  ·  {date_cn}",
                font_size=12, color=TEXT_MUTED)

    add_textbox(slide,
                Inches(5.8), Inches(12.7),
                Inches(1.1), Inches(0.4),
                f"01 / {total_pages}",
                font_size=11, bold=True, color=ACCENT_TEAL,
                align=PP_ALIGN.RIGHT)

    return prs


def _render_bullet_row(slide, left, top, width, text, font_size=26):
    """渲染一条要点：带小色块 bullet 符号。"""
    add_rect(slide, left, top + Pt(4), Inches(0.12), Inches(0.12), ACCENT_CORAL)
    add_textbox(slide,
                left + Inches(0.28), top,
                width - Inches(0.28), Inches(0.5),
                text,
                font_size=font_size, color=TEXT_PRIMARY_DARK, line_spacing=1.3)


def make_content_slide(slide_data, page_num, total, sources_note, slide_idx):
    """内容页：kicker → 标题 → 分隔线 → 要点。"""
    slide = Presentation().slides.add_slide(Presentation().slide_layouts[6])
    # 我们需要正确的 prs 来添加到已有 deck，改为用函数返回 shape 列表的方式不现实
    # 这里直接用 Presentation() 拿到 blank layout id
    return slide  # placeholder - 实际生成在 generate_pptx 中重构


def _make_content(slide, slide_data, page_num, total, sources_note, slide_idx):
    """实际内容页渲染（传入已有 slide）。"""
    add_bg(slide, SURFACE_LIGHT)
    _add_content_decorations(slide, slide_idx)

    L = MARGIN_L + Inches(0.18)  # 跳过左侧装饰条
    W = CONTENT_W - Inches(0.18)

    # === Context band: kicker ===
    add_textbox(slide,
                L, Inches(0.6), W, Inches(0.5),
                slide_data["kicker"],
                font_size=14, bold=True, color=ACCENT_CORAL)

    # === Claim band: 主标题 ===
    add_textbox(slide,
                L, Inches(1.15), W, Inches(1.2),
                slide_data["title"],
                font_size=40, bold=True, color=TEXT_PRIMARY_DARK,
                line_spacing=1.12)

    # === Separation band: 短装饰线 ===
    add_rect(slide, L, Inches(2.4), Inches(1.2), Pt(3), ACCENT_CORAL)
    add_rect(slide, L + Inches(1.3), Inches(2.4), Inches(2.5), Pt(1), HAIRLINE)

    # === Evidence field ===
    bullets = slide_data["bullets"]
    has_quote = bool(slide_data.get("quote", ""))

    # 计算可用空间
    n_bullets = len(bullets)
    total_available = Inches(12.4) - Inches(2.8)  # 从 2.8 到 12.4
    if has_quote:
        quote_height = Inches(2.2)
        bullet_area = total_available - quote_height - Inches(0.3)
    else:
        bullet_area = total_available - Inches(0.1)

    row_height = min(Inches(1.1), bullet_area / max(n_bullets, 1))
    top_start = Inches(2.8)

    for i, bullet in enumerate(bullets):
        top = top_start + row_height * i
        row_top = top

        if bullet.startswith("✅"):
            body = bullet.replace("✅", "", 1).strip()
            # 绿色方形容器
            add_rect(slide, L, row_top + Pt(3), Inches(0.3), Inches(0.3), POSITIVE_GREEN)
            # 绿色对勾符号文字
            add_textbox(slide,
                        L, row_top,
                        Inches(0.35), row_height,
                        "✓", font_size=26, bold=True,
                        color=RGBColor(0xFF, 0xFF, 0xFF),
                        align=PP_ALIGN.CENTER)
            add_textbox(slide,
                        L + Inches(0.48), row_top,
                        W - Inches(0.48), row_height,
                        body, font_size=26, color=POSITIVE_GREEN, line_spacing=1.25)

        elif bullet.startswith("❌"):
            body = bullet.replace("❌", "", 1).strip()
            add_rect(slide, L, row_top + Pt(3), Inches(0.3), Inches(0.3), RISK_RED)
            add_textbox(slide,
                        L, row_top,
                        Inches(0.35), row_height,
                        "✕", font_size=26, bold=True,
                        color=RGBColor(0xFF, 0xFF, 0xFF),
                        align=PP_ALIGN.CENTER)
            add_textbox(slide,
                        L + Inches(0.48), row_top,
                        W - Inches(0.48), row_height,
                        body, font_size=26, color=RISK_RED, line_spacing=1.25)

        elif bullet.startswith("→"):
            body = bullet
            add_textbox(slide,
                        L, row_top + Pt(2),
                        Inches(0.35), row_height,
                        "→", font_size=28, bold=True,
                        color=ACCENT_TEAL, align=PP_ALIGN.CENTER)
            add_textbox(slide,
                        L + Inches(0.42), row_top,
                        W - Inches(0.42), row_height,
                        body, font_size=26, color=ACCENT_TEAL, line_spacing=1.25)

        else:
            # 默认要点：橙色小方 + 深色文字
            add_rect(slide, L + Pt(2), row_top + Pt(8), Inches(0.14), Inches(0.14), ACCENT_CORAL)
            add_textbox(slide,
                        L + Inches(0.32), row_top,
                        W - Inches(0.32), row_height,
                        bullet, font_size=26, color=TEXT_PRIMARY_DARK, line_spacing=1.28)

    # === Implication band: 引用语卡 ===
    if has_quote:
        quote = slide_data["quote"]
        quote_top = top_start + row_height * n_bullets + Inches(0.15)

        # 引用语卡片（淡背景 + 左边条）
        card_h = Inches(2.0)
        add_rect(slide, L, quote_top, W, card_h, RGBColor(0xFF, 0xF8, 0xF6))
        add_rect(slide, L, quote_top, Pt(4), card_h, ACCENT_CORAL)

        add_textbox(slide,
                    L + Inches(0.25), quote_top + Inches(0.18),
                    W - Inches(0.3), card_h - Inches(0.3),
                    "「" + quote + "」",
                    font_size=20, color=RGBColor(0x3D, 0x4A, 0x5C),
                    line_spacing=1.4)

    add_footer_bar(slide, page_num, total, sources_note)


def _make_dual_column(slide, slide_data, page_num, total, sources_note, slide_idx):
    """✅❌ 对比页（slide 4 专属布局）。"""
    add_bg(slide, SURFACE_LIGHT)
    _add_content_decorations(slide, slide_idx)

    L = MARGIN_L + Inches(0.18)
    W = CONTENT_W - Inches(0.18)

    # kicker
    add_textbox(slide,
                L, Inches(0.6), W, Inches(0.5),
                slide_data["kicker"],
                font_size=14, bold=True, color=ACCENT_CORAL)

    # 标题
    add_textbox(slide,
                L, Inches(1.15), W, Inches(1.0),
                slide_data["title"],
                font_size=38, bold=True, color=TEXT_PRIMARY_DARK,
                line_spacing=1.12)

    # 装饰线
    add_rect(slide, L, Inches(2.25), Inches(1.2), Pt(3), ACCENT_CORAL)

    # === 两列卡片 ===
    col_w = (W - Inches(0.2)) / 2
    col_left = L
    col_right = L + col_w + Inches(0.2)
    card_top = Inches(2.7)
    card_h = Inches(9.5)  # 撑到页脚前

    # 找正/负要点
    pos_bullets = [b for b in slide_data["bullets"] if b.startswith("✅")]
    neg_bullets = [b for b in slide_data["bullets"] if b.startswith("❌")]

    # 左卡：正
    add_rect(slide, col_left, card_top, col_w, card_h, POSITIVE_BG)
    # 左侧标签
    add_rect(slide, col_left, card_top, col_w, Inches(0.7), POSITIVE_GREEN)
    add_textbox(slide,
                col_left, card_top,
                col_w, Inches(0.7),
                "✓ 可以做", font_size=22, bold=True,
                color=RGBColor(0xFF, 0xFF, 0xFF),
                align=PP_ALIGN.CENTER)

    # 右卡：负
    add_rect(slide, col_right, card_top, col_w, card_h, RISK_BG)
    add_rect(slide, col_right, card_top, col_w, Inches(0.7), RISK_RED)
    add_textbox(slide,
                col_right, card_top,
                col_w, Inches(0.7),
                "✕ 绝对不能", font_size=22, bold=True,
                color=RGBColor(0xFF, 0xFF, 0xFF),
                align=PP_ALIGN.CENTER)

    # 左卡内容
    row_h = Inches(1.4)
    for i, b in enumerate(pos_bullets):
        row_top = card_top + Inches(0.9) + row_h * i
        body = b.replace("✅", "", 1).strip()
        add_rect(slide, col_left + Inches(0.25), row_top + Pt(8),
                 Inches(0.22), Inches(0.22), POSITIVE_GREEN)
        add_textbox(slide,
                    col_left + Inches(0.58), row_top,
                    col_w - Inches(0.75), row_h,
                    body, font_size=22, color=TEXT_PRIMARY_DARK, line_spacing=1.3)

    # 右卡内容
    for i, b in enumerate(neg_bullets):
        row_top = card_top + Inches(0.9) + row_h * i
        body = b.replace("❌", "", 1).strip()
        add_rect(slide, col_right + Inches(0.25), row_top + Pt(8),
                 Inches(0.22), Inches(0.22), RISK_RED)
        add_textbox(slide,
                    col_right + Inches(0.58), row_top,
                    col_w - Inches(0.75), row_h,
                    body, font_size=22, color=TEXT_PRIMARY_DARK, line_spacing=1.3)

    add_footer_bar(slide, page_num, total, sources_note)


def _make_story(slide, slide_data, page_num, total, sources_note, slide_idx):
    """故事页（slide 6 专属）：案例 + 引用语大号卡片。"""
    add_bg(slide, SURFACE_LIGHT)
    _add_content_decorations(slide, slide_idx)

    L = MARGIN_L + Inches(0.18)
    W = CONTENT_W - Inches(0.18)

    # kicker
    add_textbox(slide,
                L, Inches(0.6), W, Inches(0.5),
                slide_data["kicker"],
                font_size=14, bold=True, color=ACCENT_CORAL)

    # 标题
    add_textbox(slide,
                L, Inches(1.15), W, Inches(1.2),
                slide_data["title"],
                font_size=40, bold=True, color=TEXT_PRIMARY_DARK,
                line_spacing=1.12)

    # 装饰线
    add_rect(slide, L, Inches(2.4), Inches(1.2), Pt(3), ACCENT_CORAL)

    # 故事要点区域（紧凑一点）
    bullets = slide_data["bullets"]
    row_h = Inches(0.85)
    top_start = Inches(2.7)

    for i, bullet in enumerate(bullets):
        top = top_start + row_h * i
        if bullet.startswith("→"):
            add_textbox(slide, L + Pt(4), top + Pt(2), Inches(0.3), row_h,
                        "→", font_size=26, bold=True, color=ACCENT_TEAL)
            body = bullet
            body_color = ACCENT_TEAL
        else:
            add_rect(slide, L + Pt(4), top + Pt(10), Inches(0.12), Inches(0.12), ACCENT_CORAL)
            body = bullet
            body_color = TEXT_PRIMARY_DARK
        add_textbox(slide, L + Inches(0.3), top, W - Inches(0.3), row_h,
                    body, font_size=26, color=body_color, line_spacing=1.3)

    # 大号引用语卡（撑到底部）
    quote = slide_data.get("quote", "")
    if quote:
        quote_top = top_start + row_h * len(bullets) + Inches(0.25)
        card_h = Inches(3.0)
        # 卡片
        add_rect(slide, L - Inches(0.05), quote_top, W + Inches(0.1), card_h,
                 RGBColor(0x1B, 0x2A, 0x3B))
        # 大号引号
        add_textbox(slide, L + Inches(0.15), quote_top + Pt(4),
                    Inches(0.8), Inches(0.8),
                    "「", font_size=60, bold=True,
                    color=ACCENT_CORAL)
        add_textbox(slide,
                    L + Inches(0.15), quote_top + Inches(0.7),
                    W - Inches(0.3), card_h - Inches(0.8),
                    quote + "」",
                    font_size=22, color=RGBColor(0xDD, 0xE6, 0xEE),
                    line_spacing=1.4)

    add_footer_bar(slide, page_num, total, sources_note)


def _make_timeline(slide, slide_data, page_num, total, sources_note, slide_idx):
    """时间线页（slide 7 空腹应激反应）。"""
    add_bg(slide, SURFACE_LIGHT)
    _add_content_decorations(slide, slide_idx)

    L = MARGIN_L + Inches(0.18)
    W = CONTENT_W - Inches(0.18)

    # kicker
    add_textbox(slide,
                L, Inches(0.6), W, Inches(0.5),
                slide_data["kicker"],
                font_size=14, bold=True, color=ACCENT_CORAL)

    # 标题
    add_textbox(slide,
                L, Inches(1.15), W, Inches(1.1),
                slide_data["title"],
                font_size=38, bold=True, color=TEXT_PRIMARY_DARK,
                line_spacing=1.12)

    # 装饰线
    add_rect(slide, L, Inches(2.35), Inches(1.2), Pt(3), ACCENT_CORAL)

    # 时间线轴（竖线）
    axis_x = L + Inches(0.4)
    add_rect(slide, axis_x, Inches(2.7), Pt(2), Inches(9.5), WATERMARK_HAIRLINE)

    # 遍历要点，用不同颜色标记
    bullets = slide_data["bullets"]
    row_h = Inches(1.95)
    top_start = Inches(2.65)

    # 定义每个阶段的色
    stage_colors = [
        ACCENT_TEAL,       # 稳定
        POSITIVE_GREEN,    # 好
        RGBColor(0xF5, 0xA6, 0x23),  # 橙色（接近临界）
        ACCENT_CORAL,      # 临界预警
        RISK_RED,          # 风险
    ]

    for i, bullet in enumerate(bullets):
        top = top_start + row_h * i
        color = stage_colors[i] if i < len(stage_colors) else ACCENT_TEAL

        # 节点圆
        add_circle(slide, axis_x, top + Inches(0.35), Inches(0.22), color)
        # 圆内小白点
        add_circle(slide, axis_x, top + Inches(0.35), Inches(0.08),
                   RGBColor(0xFF, 0xFF, 0xFF))

        # 文本
        add_textbox(slide,
                    axis_x + Inches(0.45), top,
                    W - Inches(0.65), row_h,
                    bullet, font_size=26, color=TEXT_PRIMARY_DARK, line_spacing=1.35)

    add_footer_bar(slide, page_num, total, sources_note)


def _make_ending(slide, slide_data, page_num, total, sources_note):
    """结尾页：深蓝底 + 大号数字序号卡 + 结语。"""
    add_bg(slide, SURFACE_DARK)
    _add_ending_decorations(slide)

    L = MARGIN_L
    W = CONTENT_W

    # kicker 标签
    add_textbox(slide,
                L, Inches(1.4), W, Inches(0.6),
                slide_data["kicker"],
                font_size=18, bold=True, color=ACCENT_CORAL)

    # 主标题
    add_textbox(slide,
                L, Inches(2.15), W, Inches(1.5),
                slide_data["title"],
                font_size=56, bold=True,
                color=RGBColor(0xFF, 0xFF, 0xFF),
                line_spacing=1.12)

    # 分隔线
    add_rect(slide, L, Inches(3.75), Inches(2.0), Pt(4), ACCENT_CORAL)

    # 三句话要点（带大号数字序号卡）
    bullets = slide_data["bullets"]
    row_h = Inches(2.0)
    top_start = Inches(4.1)

    for i, bullet in enumerate(bullets):
        top = top_start + row_h * i

        # 序号方形色块（深蓝带圆角感）
        num_bg_w = Inches(0.75)
        add_rect(slide, L, top + Inches(0.15), num_bg_w, Inches(0.75),
                 RGBColor(0x26, 0x3B, 0x52))
        # 序号文字
        add_textbox(slide,
                    L, top, num_bg_w, Inches(0.75),
                    f"{i+1}", font_size=30, bold=True,
                    color=ACCENT_CORAL, align=PP_ALIGN.CENTER)

        # 要点文字
        add_textbox(slide,
                    L + num_bg_w + Inches(0.2), top,
                    W - num_bg_w - Inches(0.2), row_h,
                    bullet, font_size=26, bold=True,
                    color=RGBColor(0xFF, 0xFF, 0xFF), line_spacing=1.3)

    # 结语引用语（卡片形式，放末尾）
    quote = slide_data.get("quote", "")
    if quote:
        # 淡色语卡
        card_top = top_start + row_h * len(bullets) + Inches(0.15)
        card_h = Inches(1.6)
        add_rect(slide, L, card_top, W, card_h, RGBColor(0x26, 0x3B, 0x52))
        # 左条
        add_rect(slide, L, card_top, Pt(4), card_h, ACCENT_CORAL)
        add_textbox(slide,
                    L + Inches(0.2), card_top + Inches(0.2),
                    W - Inches(0.4), card_h - Inches(0.4),
                    "「" + quote + "」",
                    font_size=18, color=ACCENT_TEAL, line_spacing=1.4)

    # 页脚
    add_rect(slide, MARGIN_L, Inches(12.60), CONTENT_W, Pt(2), ACCENT_CORAL)
    add_textbox(slide,
                MARGIN_L, Inches(12.68),
                Inches(5.2), Inches(0.4),
                sources_note[:48], font_size=9, color=TEXT_MUTED)
    add_textbox(slide,
                Inches(6.3), Inches(12.68),
                Inches(0.9), Inches(0.4),
                f"{page_num:02d} / {total:02d}",
                font_size=12, bold=True, color=ACCENT_CORAL,
                align=PP_ALIGN.RIGHT)


def generate_pptx(content, out_path):
    """生成 PPTX（主入口）。"""
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    slides = content["slides"]
    total = len(slides)
    sources_note = content["sources_note"]

    for i, slide_data in enumerate(slides):
        page_num = i + 1
        layout = slide_data["layout"]

        slide = prs.slides.add_slide(prs.slide_layouts[6])

        if layout == "cover":
            # 封面：装饰 + 布局
            add_bg(slide, SURFACE_DARK)
            _add_cover_decorations(slide)
            # kicker
            add_textbox(slide, MARGIN_L, Inches(1.3), CONTENT_W, Inches(0.5),
                        slide_data["kicker"],
                        font_size=14, bold=False, color=ACCENT_TEAL)
            # 大标题
            add_textbox(slide, MARGIN_L, Inches(3.2), CONTENT_W, Inches(2.5),
                        slide_data["title"],
                        font_size=68, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF),
                        line_spacing=1.08)
            # 副标题
            add_textbox(slide, MARGIN_L, Inches(6.0), CONTENT_W, Inches(1.2),
                        slide_data.get("subtitle", ""),
                        font_size=34, bold=True, color=ACCENT_CORAL,
                        line_spacing=1.15)
            # 短分隔线
            add_rect(slide, MARGIN_L, Inches(7.4), Inches(1.8), Pt(4), ACCENT_CORAL)
            # 描述点
            for j, bullet in enumerate(slide_data["bullets"]):
                add_textbox(slide,
                            MARGIN_L, Inches(7.75 + j * 0.55),
                            CONTENT_W, Inches(0.5),
                            "◆  " + bullet,
                            font_size=22, color=RGBColor(0xD6, 0xE2, 0xEE))
            # 底部
            add_textbox(slide, MARGIN_L, Inches(12.0), Inches(3.0), Inches(0.5),
                        f"北京  ·  {content['date_cn']}",
                        font_size=12, color=TEXT_MUTED)
            add_textbox(slide,
                        Inches(5.8), Inches(12.7), Inches(1.1), Inches(0.4),
                        f"01 / {total:02d}",
                        font_size=11, bold=True, color=ACCENT_TEAL,
                        align=PP_ALIGN.RIGHT)

        elif layout == "ending":
            _make_ending(slide, slide_data, page_num, total, sources_note)

        else:
            # 根据 slide_idx 选择专用布局
            slide_idx = i

            # slide 4（索引3）→ 双列对比
            if slide_idx == 3:
                _make_dual_column(slide, slide_data, page_num, total, sources_note, slide_idx)
            # slide 6（索引5）→ 故事页（dark quote card）
            elif slide_idx == 5:
                _make_story(slide, slide_data, page_num, total, sources_note, slide_idx)
            # slide 7（索引6）→ 时间线
            elif slide_idx == 6:
                _make_timeline(slide, slide_data, page_num, total, sources_note, slide_idx)
            else:
                _make_content(slide, slide_data, page_num, total, sources_note, slide_idx)

    prs.save(str(out_path))
    print(f"✓ PPTX 已生成: {out_path}")
    return prs


# ===================== 导出函数（保持不变）=====================

def export_pptx_to_pdf(pptx_path, pdf_path):
    cmd = ["libreoffice", "--headless", "--convert-to", "pdf",
           "--outdir", str(pdf_path.parent), str(pptx_path)]
    subprocess.run(cmd, check=True, timeout=180)
    print(f"✓ PDF 已生成: {pdf_path}")


def export_pptx_to_ppt(pptx_path, ppt_path):
    cmd = ["libreoffice", "--headless", "--convert-to", "ppt",
           "--outdir", str(ppt_path.parent), str(pptx_path)]
    subprocess.run(cmd, check=True, timeout=180)
    print(f"✓ PPT 已生成: {ppt_path}")


def split_pdf_to_pngs(pdf_path, out_dir):
    prefix = "slide"
    subprocess.run(
        ["pdftoppm", "-r", "150", "-png", str(pdf_path), str(out_dir / prefix)],
        check=True, timeout=120
    )
    pngs = sorted(out_dir.glob(f"{prefix}-*.png"))
    for idx, p in enumerate(pngs, start=1):
        p.rename(out_dir / f"{idx:02d}_slide.png")
    print(f"✓ {len(pngs)} 张 PNG 已生成: {out_dir}/")
    return pngs


def generate_article(content, out_dir):
    """生成短文 TXT / DOCX / DOC（逻辑不变）。"""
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

    full_text = f"{article['title']}\n\n{article['body']}\n"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(full_text)
    print(f"✓ TXT 已生成: {txt_path}")

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1.2)
        section.right_margin = Inches(1.2)

    h = doc.add_heading(article["title"], level=0)
    for run in h.runs:
        run.font.size = Pt(22)
        run.font.bold = True
        run.font.color.rgb = DocRGB(0x1B, 0x2A, 0x3B)

    sub = doc.add_paragraph()
    sub_run = sub.add_run("2026.12.10 · 生活健康科普")
    sub_run.font.size = Pt(11)
    sub_run.font.color.rgb = DocRGB(0x77, 0x88, 0x99)
    sub.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    paras = article["body"].strip().split("\n")
    for para_text in paras:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(24)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(para_text.strip())
        run.font.size = Pt(12)
        run.font.name = FONT_CN

    doc.add_paragraph()
    src = doc.add_paragraph()
    src_run = src.add_run(content["sources_note"])
    src_run.font.size = Pt(9)
    src_run.font.color.rgb = DocRGB(0x77, 0x88, 0x99)

    doc.save(str(docx_path))
    print(f"✓ DOCX 已生成: {docx_path}")

    cleanup_office_metadata(docx_path)
    print("✓ DOCX 元数据已清理")

    subprocess.run(
        ["libreoffice", "--headless", "--convert-to", "doc",
         "--outdir", str(out_dir), str(docx_path)],
        check=True, timeout=120
    )
    print(f"✓ DOC 已生成: {doc_path}")


def cleanup_office_metadata(file_path):
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        with zipfile.ZipFile(str(file_path), "r") as z:
            z.extractall(tmp)

        core_xml = tmp / "docProps" / "core.xml"
        if core_xml.exists():
            text = core_xml.read_text(encoding="utf-8")
            for tag in ["dc:creator", "dc:description", "cp:lastModifiedBy",
                        "dc:publisher", "dc:contributor"]:
                text = re.sub(
                    rf"<{tag}>.*?</{tag}>", f"<{tag}/>", text, flags=re.DOTALL
                )
            core_xml.write_text(text, encoding="utf-8")

        app_xml = tmp / "docProps" / "app.xml"
        if app_xml.exists():
            text = app_xml.read_text(encoding="utf-8")
            text = re.sub(
                r"<Application>.*?</Application>", "<Application/>", text,
                flags=re.DOTALL
            )
            app_xml.write_text(text, encoding="utf-8")

        new_zip = file_path.with_suffix(file_path.suffix + ".tmp")
        with zipfile.ZipFile(str(new_zip), "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(tmp.rglob("*")):
                if p.is_file():
                    z.write(str(p), str(p.relative_to(tmp)))
        shutil.move(str(new_zip), str(file_path))


def rename_pngs_with_titles(png_dir, slides):
    safe = lambda s: re.sub(r'[\\/:*?"<>|\s]+', '_', s)[:22]
    pngs = sorted(png_dir.glob("*.png"))
    for idx, p in enumerate(pngs, start=1):
        if idx - 1 < len(slides):
            new_name = f"{idx:02d}_{safe(slides[idx-1]['title'])}.png"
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
    event_name = content["deck_title"].split("！")[0] if "！" in content["deck_title"] else "daily"

    pptx_path = out_dir / f"{date}_{event_name}.pptx"
    ppt_path = out_dir / f"{date}_{event_name}.ppt"
    pdf_path = out_dir / f"{date}_{event_name}.pdf"

    generate_pptx(content, pptx_path)
    cleanup_office_metadata(pptx_path)
    print("✓ PPTX 元数据已清理")

    export_pptx_to_ppt(pptx_path, ppt_path)
    export_pptx_to_pdf(pptx_path, pdf_path)
    split_pdf_to_pngs(pdf_path, out_dir)
    rename_pngs_with_titles(out_dir, content["slides"])
    generate_article(content, out_dir)

    print("\n=== 最终交付物 ===")
    for f in sorted(out_dir.iterdir()):
        if f.is_file():
            size_kb = f.stat().st_size / 1024
            print(f"  {f.name:<45s} {size_kb:>8.1f} KB")


if __name__ == "__main__":
    main()
