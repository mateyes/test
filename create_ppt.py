#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Create vertical (portrait) PPT about One Piece Kumamoto Revival Project
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor as RgbColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os

# Create presentation with vertical (portrait) layout
prs = Presentation()
prs.slide_width = Inches(7.5)
prs.slide_height = Inches(13.333)  # 9:16 ratio for mobile

# Color scheme - One Piece inspired
COLOR_RED = RgbColor(0xC4, 0x1E, 0x3A)      # One Piece red
COLOR_DARK = RgbColor(0x1A, 0x1A, 0x2E)     # Dark navy
COLOR_GOLD = RgbColor(0xFF, 0xD7, 0x00)     # Gold accent
COLOR_WHITE = RgbColor(0xFF, 0xFF, 0xFF)
COLOR_LIGHT = RgbColor(0xFF, 0xF5, 0xE6)    # Warm light
COLOR_GRAY = RgbColor(0x66, 0x66, 0x66)

def add_background(slide, color):
    """Add solid background color to slide"""
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_text_box(slide, left, top, width, height, text, font_size=28, bold=False, 
                 color=COLOR_DARK, alignment=PP_ALIGN.LEFT, font_name='Microsoft YaHei',
                 italic=False):
    """Add a text box to the slide"""
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.italic = italic
    p.font.color.rgb = color
    p.font.name = font_name
    p.alignment = alignment
    return txBox

def add_rect(slide, left, top, width, height, fill_color, line_color=None):
    """Add a rectangle shape"""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color:
        shape.line.color.rgb = line_color
    else:
        shape.line.fill.background()
    return shape

def add_circle(slide, left, top, size, fill_color):
    """Add a circle shape"""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(left), Inches(top), Inches(size), Inches(size)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    return shape

# ============================================================
# Slide 1: Title Slide
# ============================================================
slide1 = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout
add_background(slide1, COLOR_RED)

# Decorative circle
add_circle(slide1, 5.5, 0.5, 4, RgbColor(0xE8, 0x3C, 0x5A))
add_circle(slide1, 6.0, 11.0, 3, RgbColor(0xA0, 0x15, 0x30))

# Top accent bar
add_rect(slide1, 0, 0, 7.5, 0.3, COLOR_GOLD)

# Main title
add_text_box(slide1, 0.8, 2.0, 5.9, 2.5, 
             "海贼王铜像计划", font_size=54, bold=True, 
             color=COLOR_WHITE, alignment=PP_ALIGN.CENTER)

# Subtitle
add_text_box(slide1, 0.8, 4.5, 5.9, 1.5,
             "草帽一伙点亮震后故乡", font_size=36, bold=False,
             color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

# Decorative line
add_rect(slide1, 2.5, 6.2, 2.5, 0.06, COLOR_GOLD)

# Small info
add_text_box(slide1, 0.8, 7.0, 5.9, 1.2,
             "一个漫画家的故乡情怀\n一座城市的重生故事", font_size=24,
             color=COLOR_LIGHT, alignment=PP_ALIGN.CENTER)

# Bottom info
add_text_box(slide1, 0.8, 11.5, 5.9, 1.0,
             "2026年12月2日 热点追踪", font_size=20,
             color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

# ============================================================
# Slide 2: Today's Hot News
# ============================================================
slide2 = prs.slides.add_slide(prs.slide_layouts[6])
add_background(slide2, COLOR_WHITE)

# Top colored bar
add_rect(slide2, 0, 0, 7.5, 0.15, COLOR_RED)

# Section title
add_text_box(slide2, 0.6, 0.5, 6.3, 0.8,
             "📰 今日热点", font_size=32, bold=True,
             color=COLOR_RED, alignment=PP_ALIGN.LEFT)

add_rect(slide2, 0.6, 1.3, 1.5, 0.05, COLOR_GOLD)

# News content
add_text_box(slide2, 0.6, 1.8, 6.3, 1.2,
             "2026年11月30日，日本熊本县知事宣布：", 
             font_size=24, color=COLOR_DARK)

add_text_box(slide2, 0.6, 3.2, 6.3, 2.0,
             "为推动熊本地震灾后重建，\n将再次增设《海贼王》角色铜像！",
             font_size=30, bold=True, color=COLOR_RED, alignment=PP_ALIGN.CENTER)

add_text_box(slide2, 0.6, 5.5, 6.3, 3.5,
             "这是继2018-2022年设置10座铜像之后，\n\n尾田荣一郎老师与家乡的再度携手。\n\n"
             "目前具体角色、数量和地点尚未确定，\n但消息一出已经让海贼迷们兴奋不已！",
             font_size=22, color=COLOR_DARK, alignment=PP_ALIGN.CENTER)

# Bottom card
add_rect(slide2, 0.6, 9.5, 6.3, 2.8, COLOR_LIGHT)
add_text_box(slide2, 0.8, 9.7, 5.9, 2.4,
             "🎯 为什么这值得关注？\n\n• 10年前的灾难，至今仍在重建中\n"
             "• 漫画如何成为治愈的力量\n• 一个故事如何改变一座城市",
             font_size=20, color=COLOR_DARK)

# ============================================================
# Slide 3: The Disaster Background
# ============================================================
slide3 = prs.slides.add_slide(prs.slide_layouts[6])
add_background(slide3, COLOR_DARK)

# Header bar
add_rect(slide3, 0, 0, 7.5, 0.15, COLOR_GOLD)

# Section number circle
add_circle(slide3, 0.5, 0.5, 1.0, COLOR_RED)
add_text_box(slide3, 0.5, 0.5, 1.0, 1.0,
             "01", font_size=32, bold=True, color=COLOR_WHITE, alignment=PP_ALIGN.CENTER)

add_text_box(slide3, 1.8, 0.6, 5.0, 1.0,
             "那一天，天摇地动", font_size=32, bold=True,
             color=COLOR_GOLD, alignment=PP_ALIGN.LEFT)

# Content card
add_rect(slide3, 0.5, 2.0, 6.5, 10.5, RgbColor(0x2A, 0x2A, 0x3E))

add_text_box(slide3, 0.8, 2.3, 5.9, 1.5,
             "🇯🇵 2016年4月14-16日",
             font_size=26, bold=True, color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

add_text_box(slide3, 0.8, 3.8, 5.9, 2.5,
             "日本历史上首次同一地区\n连续发生两次7级以上强震\n（M6.5 + M7.3）",
             font_size=26, color=COLOR_WHITE, alignment=PP_ALIGN.CENTER)

# Stat boxes
add_rect(slide3, 0.8, 6.8, 5.9, 0.03, COLOR_GOLD)

stats = [
    ("💀 遇难人数", "273人"),
    ("🏠 全毁房屋", "约8,000栋"),
    ("🏛️ 半毁房屋", "约34,000栋"),
    ("🏔️ 熊本城", "城墙倒塌，天守阁受损"),
]

for i, (label, value) in enumerate(stats):
    y_pos = 7.1 + i * 0.85
    add_text_box(slide3, 1.0, y_pos, 3.0, 0.7,
                 label, font_size=20, color=COLOR_LIGHT)
    add_text_box(slide3, 4.0, y_pos, 2.7, 0.7,
                 value, font_size=20, bold=True, color=COLOR_RED, alignment=PP_ALIGN.RIGHT)

add_rect(slide3, 0.8, 10.6, 5.9, 0.03, COLOR_GOLD)

add_text_box(slide3, 0.8, 10.8, 5.9, 1.2,
             "尾田荣一郎的老家熊本县，\n一夜之间伤痕累累……",
             font_size=20, color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

# ============================================================
# Slide 4: Oda's Response
# ============================================================
slide4 = prs.slides.add_slide(prs.slide_layouts[6])
add_background(slide4, COLOR_WHITE)

add_rect(slide4, 0, 0, 7.5, 0.15, COLOR_RED)

# Section number
add_circle(slide4, 0.5, 0.5, 1.0, COLOR_GOLD)
add_text_box(slide4, 0.5, 0.5, 1.0, 1.0,
             "02", font_size=32, bold=True, color=COLOR_DARK, alignment=PP_ALIGN.CENTER)

add_text_box(slide4, 1.8, 0.6, 5.0, 1.0,
             "漫画家的故乡情怀", font_size=32, bold=True,
             color=COLOR_RED, alignment=PP_ALIGN.LEFT)

add_rect(slide4, 0.5, 2.0, 6.5, 5.5, COLOR_LIGHT)

add_text_box(slide4, 0.8, 2.3, 5.9, 1.0,
             "👤 关于尾田荣一郎",
             font_size=24, bold=True, color=COLOR_DARK)

info_lines = [
    "• 1975年出生于熊本县",
    "• 从小热爱漫画，少年时就立志成为漫画家",
    "• 1997年开始连载《海贼王》ONE PIECE",
    "• 世界发行量最大的漫画作品之一",
    "• 被誉为\"海贼之父\"",
]

for i, line in enumerate(info_lines):
    add_text_box(slide4, 0.8, 3.4 + i * 0.65, 5.9, 0.6,
                 line, font_size=18, color=COLOR_DARK)

add_rect(slide4, 0.5, 7.8, 6.5, 4.5, COLOR_RED)

add_text_box(slide4, 0.8, 8.0, 5.9, 1.0,
             "💝 他为家乡做了什么？",
             font_size=26, bold=True, color=COLOR_GOLD)

actions = [
    "① 捐献个人资金支持灾区重建",
    "② 与熊本县政府合作策划铜像项目",
    "③ 亲自参与每个角色铜像的设计",
    "④ 将漫画中的\"和之国篇\"改为\"火之国篇\"",
    "⑤ 让草帽一伙在漫画中\"回到\"熊本救灾",
]

for i, action in enumerate(actions):
    add_text_box(slide4, 0.8, 9.1 + i * 0.55, 5.9, 0.5,
                 action, font_size=17, color=COLOR_WHITE)

# ============================================================
# Slide 5: The 10 Statues - Overview
# ============================================================
slide5 = prs.slides.add_slide(prs.slide_layouts[6])
add_background(slide5, COLOR_DARK)

add_rect(slide5, 0, 0, 7.5, 0.15, COLOR_GOLD)

add_circle(slide5, 0.5, 0.5, 1.0, COLOR_RED)
add_text_box(slide5, 0.5, 0.5, 1.0, 1.0,
             "03", font_size=32, bold=True, color=COLOR_WHITE, alignment=PP_ALIGN.CENTER)

add_text_box(slide5, 1.8, 0.6, 5.0, 1.0,
             "10座铜像的奇幻旅程", font_size=32, bold=True,
             color=COLOR_GOLD, alignment=PP_ALIGN.LEFT)

add_rect(slide5, 0.5, 2.0, 6.5, 10.5, RgbColor(0x2A, 0x2A, 0x3E))

add_text_box(slide5, 0.8, 2.3, 5.9, 1.0,
             "🗿 10座金色铜像 · 9个城市",
             font_size=24, bold=True, color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

add_text_box(slide5, 0.8, 3.4, 5.9, 1.0,
             "2018年 - 2022年，历时4年",
             font_size=20, color=COLOR_LIGHT, alignment=PP_ALIGN.CENTER)

add_rect(slide5, 0.8, 4.6, 5.9, 0.03, COLOR_GOLD)

# Character grid - left column
characters_left = [
    ("🥊 Luffy 路飞", "熊本市 · 县厅前\n2018.11"),
    ("🦌 Chopper 乔巴", "熊本市 · 动物园\n2020.11"),
    ("🍳 Sanji 山智", "益城町 · 学校旁\n2019.11"),
    ("🏹 Usopp 乌索普", "阿苏市 · 车站前\n2019.12"),
    ("🎸 Brook 布鲁克", "御船町 · 博物馆\n2020.11"),
]

# Character grid - right column  
characters_right = [
    ("⚔️ Zoro 索隆", "小川市 · 公园内\n2022.01"),
    ("🗺️ Nami 娜美", "西原村 · 农产市场\n2021.07"),
    ("📖 Robin 罗宾", "南阿苏 · 纪念馆\n2021.10"),
    ("🔧 Franky 弗兰奇", "高森町 · 车站旁\n2020.11"),
    ("🐋 Jinbe 甚平", "宇土市 · 海岸公园\n2022.07"),
]

for i, (char, loc) in enumerate(characters_left):
    y = 5.0 + i * 1.5
    add_text_box(slide5, 1.0, y, 2.8, 0.6,
                 char, font_size=17, bold=True, color=COLOR_GOLD)
    add_text_box(slide5, 1.0, y + 0.6, 2.8, 0.7,
                 loc, font_size=13, color=COLOR_LIGHT)

for i, (char, loc) in enumerate(characters_right):
    y = 5.0 + i * 1.5
    add_text_box(slide5, 4.0, y, 2.8, 0.6,
                 char, font_size=17, bold=True, color=COLOR_GOLD)
    add_text_box(slide5, 4.0, y + 0.6, 2.8, 0.7,
                 loc, font_size=13, color=COLOR_LIGHT)

# ============================================================
# Slide 6: Character-Region Matchup Stories
# ============================================================
slide6 = prs.slides.add_slide(prs.slide_layouts[6])
add_background(slide6, COLOR_WHITE)

add_rect(slide6, 0, 0, 7.5, 0.15, COLOR_RED)

add_circle(slide6, 0.5, 0.5, 1.0, COLOR_GOLD)
add_text_box(slide6, 0.5, 0.5, 1.0, 1.0,
             "04", font_size=32, bold=True, color=COLOR_DARK, alignment=PP_ALIGN.CENTER)

add_text_box(slide6, 1.8, 0.6, 5.0, 1.0,
             "巧妙的角色配搭", font_size=32, bold=True,
             color=COLOR_RED, alignment=PP_ALIGN.LEFT)

add_text_box(slide6, 0.5, 1.6, 6.5, 1.0,
             "🎯 每个角色的选择都有深意 —— 能力与城市特色完美对应！",
             font_size=18, color=COLOR_DARK, alignment=PP_ALIGN.CENTER)

matches = [
    ("🌬️ 娜美 → 西原村", "娜美操控天气，西原的风力发电机在地震中受损，希望她能带来\"复苏的风\""),
    ("⚔️ 索隆 → 小川市", "小川剑道盛行，地震中多间道馆损毁，索隆成了\"武术复兴\"的象征"),
    ("📖 罗宾 → 南阿苏", "罗宾是历史学家，铜像设在地震纪念馆旁，呼应她寻找\"历史真相\"的设定"),
    ("🏹 乌索普 → 阿苏市", "乌索普擅长培育植物种子，阿苏广阔的草原等他帮助\"重获生机\""),
    ("🍳 山智 → 益城町", "山智举着餐盘，为震后重建的学校中央厨房\"送上温暖的一餐\""),
    ("🔧 弗兰奇 → 高森町", "半机械人弗兰奇象征重建力量，高森铁路震后7年才全面修复"),
]

for i, (title, desc) in enumerate(matches):
    y_pos = 2.8 + i * 1.6
    add_rect(slide6, 0.5, y_pos, 6.5, 1.4, COLOR_LIGHT)
    add_text_box(slide6, 0.8, y_pos + 0.1, 5.9, 0.5,
                 title, font_size=18, bold=True, color=COLOR_RED)
    add_text_box(slide6, 0.8, y_pos + 0.6, 5.9, 0.8,
                 desc, font_size=14, color=COLOR_DARK)

# ============================================================
# Slide 7: The Making of Statues
# ============================================================
slide7 = prs.slides.add_slide(prs.slide_layouts[6])
add_background(slide7, COLOR_DARK)

add_rect(slide7, 0, 0, 7.5, 0.15, COLOR_GOLD)

add_circle(slide7, 0.5, 0.5, 1.0, COLOR_RED)
add_text_box(slide7, 0.5, 0.5, 1.0, 1.0,
             "05", font_size=32, bold=True, color=COLOR_WHITE, alignment=PP_ALIGN.CENTER)

add_text_box(slide7, 1.8, 0.6, 5.0, 1.0,
             "铜像诞生记", font_size=32, bold=True,
             color=COLOR_GOLD, alignment=PP_ALIGN.LEFT)

add_rect(slide7, 0.5, 2.0, 6.5, 10.5, RgbColor(0x2A, 0x2A, 0x3E))

add_text_box(slide7, 0.8, 2.3, 5.9, 1.0,
             "🧑‍🎨 雕塑家：丸山辰平（Tappei Maruyama）",
             font_size=20, bold=True, color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

add_text_box(slide7, 0.8, 3.3, 5.9, 1.0,
             "日本富山县高冈市 —— 传统青铜工艺之乡",
             font_size=16, color=COLOR_LIGHT, alignment=PP_ALIGN.CENTER)

add_rect(slide7, 0.8, 4.5, 5.9, 0.03, COLOR_GOLD)

steps = [
    ("① 尾田画原稿", "先画角色的各种姿势参考图"),
    ("② 做小黏土稿", "按比例做小型黏土模型确认效果"),
    ("③ 做真人大小黏土", "1:1大小精细塑形，尾田亲自审核修改"),
    ("④ 翻砂铸造", "黏土模型覆沙，注入熔融青铜"),
    ("⑤ 打磨上色", "打磨抛光，呈现金色光泽"),
    ("⑥ 安装就位", "运到熊本，在选定地点安装"),
]

for i, (title, desc) in enumerate(steps):
    y = 4.8 + i * 1.25
    add_text_box(slide7, 1.0, y, 5.5, 0.5,
                 title, font_size=18, bold=True, color=COLOR_GOLD)
    add_text_box(slide7, 1.0, y + 0.5, 5.5, 0.6,
                 desc, font_size=15, color=COLOR_LIGHT)

add_rect(slide7, 0.8, 12.4, 5.9, 0.03, COLOR_GOLD)
add_text_box(slide7, 0.8, 12.5, 5.9, 0.5,
             "💡 有趣细节：布鲁克的手指姿势是《海贼王》动画OP的第一个和弦！",
             font_size=13, color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

# ============================================================
# Slide 8: The Impact
# ============================================================
slide8 = prs.slides.add_slide(prs.slide_layouts[6])
add_background(slide8, COLOR_WHITE)

add_rect(slide8, 0, 0, 7.5, 0.15, COLOR_RED)

add_circle(slide8, 0.5, 0.5, 1.0, COLOR_GOLD)
add_text_box(slide8, 0.5, 0.5, 1.0, 1.0,
             "06", font_size=32, bold=True, color=COLOR_DARK, alignment=PP_ALIGN.CENTER)

add_text_box(slide8, 1.8, 0.6, 5.0, 1.0,
             "奇迹般的效果", font_size=32, bold=True,
             color=COLOR_RED, alignment=PP_ALIGN.LEFT)

add_text_box(slide8, 0.5, 1.6, 6.5, 1.0,
             "📊 旅游业数据说话",
             font_size=24, bold=True, color=COLOR_DARK, alignment=PP_ALIGN.CENTER)

# Big numbers
add_rect(slide8, 0.5, 2.8, 3.0, 3.0, COLOR_RED)
add_text_box(slide8, 0.5, 2.9, 3.0, 2.0,
             "2.14倍", font_size=48, bold=True,
             color=COLOR_WHITE, alignment=PP_ALIGN.CENTER)
add_text_box(slide8, 0.5, 4.8, 3.0, 0.8,
             "2023年熊本外国游客\n相比2019年增长",
             font_size=14, color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

add_rect(slide8, 4.0, 2.8, 3.0, 3.0, COLOR_GOLD)
add_text_box(slide8, 4.0, 2.9, 3.0, 2.0,
             "🏆 No.1", font_size=42, bold=True,
             color=COLOR_DARK, alignment=PP_ALIGN.CENTER)
add_text_box(slide8, 4.0, 4.8, 3.0, 0.8,
             "全日本游客增长\n最快的都道府县",
             font_size=14, color=COLOR_DARK, alignment=PP_ALIGN.CENTER)

# Additional info
add_rect(slide8, 0.5, 6.2, 6.5, 6.8, COLOR_LIGHT)

impacts = [
    ("🎌 圣地巡礼热潮", "海贼迷从世界各地赶来，打卡10座铜像的\"巡礼之旅\"成为热门"),
    ("🏪 周边产业兴起", "各地开设海贼王主题咖啡店、纪念品店、限定商品"),
    ("🚗 带动地方交通", "原本偏僻的乡村因铜像变得热闹，公交线路也因此增加"),
    ("😊 心理疗愈效果", "孩子们看到熟悉的动漫角色，笑容重新回到灾区"),
    ("🐻 熊本熊联名", "熊本熊也加入了海贼王的联名活动，萌上加萌！"),
]

for i, (title, desc) in enumerate(impacts):
    y = 6.5 + i * 1.2
    add_text_box(slide8, 0.8, y, 5.9, 0.5,
                 title, font_size=18, bold=True, color=COLOR_RED)
    add_text_box(slide8, 0.8, y + 0.5, 5.9, 0.6,
                 desc, font_size=14, color=COLOR_DARK)

# ============================================================
# Slide 9: What's Next
# ============================================================
slide9 = prs.slides.add_slide(prs.slide_layouts[6])
add_background(slide9, COLOR_RED)

add_rect(slide9, 0, 0, 7.5, 0.15, COLOR_GOLD)

# Decorative circles
add_circle(slide9, 5.5, 0.3, 3.5, RgbColor(0xE8, 0x3C, 0x5A))
add_circle(slide9, 0.5, 11.5, 3, RgbColor(0xA0, 0x15, 0x30))

add_text_box(slide9, 0.6, 0.8, 6.3, 1.5,
             "🔮 接下来会是谁？",
             font_size=44, bold=True, color=COLOR_WHITE, alignment=PP_ALIGN.CENTER)

add_text_box(slide9, 0.6, 2.3, 6.3, 1.2,
             "2026年新增铜像计划",
             font_size=28, color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

add_rect(slide9, 2.0, 3.8, 3.5, 0.05, COLOR_GOLD)

# Mystery box
add_rect(slide9, 1.0, 4.3, 5.5, 4.5, COLOR_DARK)

add_text_box(slide9, 1.3, 4.5, 4.9, 1.0,
             "❓ 三大悬念",
             font_size=26, bold=True, color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

questions = [
    "① 会新增哪些角色？\n   (草帽一伙已经齐了，难道是...？)",
    "② 设置在哪些受灾地区？\n   (这次轮到哪个城市被\"选中\"？)",
    "③ 还会有什么惊喜企划？\n   (联动活动？限定周边？)",
]

for i, q in enumerate(questions):
    y = 5.7 + i * 1.2
    add_text_box(slide9, 1.3, y, 4.9, 1.0,
                 q, font_size=17, color=COLOR_WHITE)

# Bottom message
add_text_box(slide9, 0.6, 9.2, 6.3, 1.0,
             "\"海贼团从不抛弃任何一个伙伴，\n尾田老师也不会抛弃他的故乡\"",
             font_size=22, italic=True, color=COLOR_GOLD, alignment=PP_ALIGN.CENTER)

add_text_box(slide9, 0.6, 10.5, 6.3, 2.0,
             "让我们一起期待\n下一位登场的伙伴！⚓🏴‍☠️",
             font_size=32, bold=True, color=COLOR_WHITE, alignment=PP_ALIGN.CENTER)

# ============================================================
# Save presentation
# ============================================================
output_path = "/workspace/github/mateyes/test/20261202/海贼铜像与熊本复兴.pptx"
prs.save(output_path)
print(f"PPTX saved: {output_path}")
print(f"Total slides: {len(prs.slides)}")
