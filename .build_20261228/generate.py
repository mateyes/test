#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读取 content_<日期>.json，确定性渲染竖版 PPT / PDF / PNG / 短文。仅排版，不生成事实。"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

W, H = 7.5, 13.3333
M = 0.78

PAPER = RGBColor(0xF4, 0xEF, 0xE5)
HAIR = RGBColor(0xD8, 0xCE, 0xBB)
INK = RGBColor(0x16, 0x22, 0x1D)
DARK = RGBColor(0x12, 0x26, 0x21)
ACCENT = RGBColor(0xC0, 0x45, 0x2C)
SAGE = RGBColor(0x6E, 0x8A, 0x76)
CREAM = RGBColor(0xEC, 0xE3, 0xD2)
MUTED = RGBColor(0x7C, 0x74, 0x66)
CREAM_MUTED = RGBColor(0x9C, 0xB3, 0xA5)

FONT = "Noto Sans CJK SC"
SERIF = "Noto Serif CJK SC"


def style_run(run, size, color, bold=False, font=FONT, italic=False, spc=None):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    f.name = font
    rpr = f._rPr
    for tag in ("a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rpr, qn(tag))
        el.set("typeface", font)
    if spc is not None:
        rpr.set("spc", str(spc))


def textbox(slide, x, y, w, h, lines, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    """lines: [{'t':str,'size':..,'color':..,'bold':..,'font':..,'line':1.3,'after':0,'spc':..}]"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ln.get("align", align)
        p.line_spacing = ln.get("line", 1.3)
        p.space_after = Pt(ln.get("after", 0))
        p.space_before = Pt(ln.get("before", 0))
        r = p.add_run()
        r.text = ln["t"]
        style_run(r, ln["size"], ln["color"], ln.get("bold", False),
                  ln.get("font", FONT), ln.get("italic", False), ln.get("spc"))
    return tb


def rect(slide, x, y, w, h, color):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def ring(slide, x, y, w, h, color, width=0.9):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.background()
    s.line.color.rgb = color
    s.line.width = Pt(width)
    s.shadow.inherit = False
    return s


def background(slide, color):
    rect(slide, -0.02, -0.02, W + 0.04, H + 0.04, color)


def footer(slide, page, total, source, dark=False):
    rect(slide, M, 12.16, W - 2 * M, 0.008, RGBColor(0x2E, 0x46, 0x3E) if dark else HAIR)
    if source:
        textbox(slide, M, 12.27, 4.7, 0.5,
                [{"t": source, "size": 10, "color": CREAM_MUTED if dark else MUTED, "line": 1.25}])
    textbox(slide, W - M - 1.0, 12.27, 1.0, 0.3,
            [{"t": f"{page:02d} / {total:02d}", "size": 11,
              "color": CREAM_MUTED if dark else MUTED, "spc": 60}],
            align=PP_ALIGN.RIGHT)


def head(slide, kicker, title, dark=False, title_size=40):
    textbox(slide, M, 0.92, 5.0, 0.35,
            [{"t": kicker, "size": 12, "color": SAGE, "spc": 240, "bold": True}])
    lines = [{"t": t, "size": title_size, "color": CREAM if dark else INK,
              "bold": True, "line": 1.16} for t in title.split("\n")]
    textbox(slide, M, 1.36, W - 2 * M, 1.62, lines, anchor=MSO_ANCHOR.BOTTOM)
    rect(slide, M, 3.14, 0.92, 0.055, ACCENT)


def rows(slide, bullets, y0=3.72, y1=12.0, size=26, color=INK, accent=SAGE,
         indexed=True, row_h_max=1.72, marker_color=None):
    n = len(bullets)
    row_h = min(row_h_max, (y1 - y0) / n)
    start = y0 + (y1 - y0 - n * row_h) / 2
    line_color = RGBColor(0x2E, 0x46, 0x3E) if color == CREAM else HAIR
    for i, b in enumerate(bullets):
        y = start + i * row_h
        rect(slide, M, y, W - 2 * M, 0.007, line_color)
        ty, th = y + 0.04, row_h - 0.08
        if indexed:
            textbox(slide, M, ty, 0.5, th,
                    [{"t": f"{i + 1:02d}", "size": 11.5, "color": accent, "bold": True, "spc": 40}],
                    anchor=MSO_ANCHOR.MIDDLE)
            tx, tw = M + 0.62, W - 2 * M - 0.62
        else:
            rect(slide, M + 0.02, y + row_h / 2 - 0.05, 0.1, 0.1, marker_color or ACCENT)
            tx, tw = M + 0.42, W - 2 * M - 0.42
        textbox(slide, tx, ty, tw, th, [{"t": b, "size": size, "color": color, "line": 1.38}],
                anchor=MSO_ANCHOR.MIDDLE)


def build(content, out_pptx):
    slides = content["slides"]
    total = len(slides)
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    blank = prs.slide_layouts[6]

    for idx, s in enumerate(slides, start=1):
        sl = prs.slides.add_slide(blank)
        layout = s["layout"]
        src = s.get("source") or ""

        if layout == "cover":
            background(sl, DARK)
            ring(sl, 4.35, -1.55, 6.3, 6.3, RGBColor(0x2C, 0x48, 0x40), 1.0)
            ring(sl, 5.55, 0.35, 3.2, 3.2, RGBColor(0x25, 0x3E, 0x37), 0.8)
            textbox(sl, M, 1.92, 4.6, 0.35,
                    [{"t": s["kicker"], "size": 12, "color": SAGE, "spc": 300, "bold": True}])
            textbox(sl, M, 2.42, 5.95, 2.55,
                    [{"t": t, "size": 50, "color": CREAM, "bold": True, "line": 1.18}
                     for t in s["title"].split("\n")])
            rect(sl, M, 5.62, 1.0, 0.06, ACCENT)
            textbox(sl, M, 5.94, 5.7, 2.1,
                    [{"t": s["bullets"][0], "size": 24, "color": CREAM, "line": 1.5, "after": 14},
                     {"t": s["bullets"][1], "size": 24, "color": CREAM_MUTED, "line": 1.5}])
            rect(sl, M, 9.42, 0.62, 0.008, RGBColor(0x33, 0x4F, 0x47))
            textbox(sl, M, 9.62, 5.0, 0.6,
                    [{"t": "Helicobacter pylori", "size": 24, "color": RGBColor(0x46, 0x67, 0x5C),
                      "font": SERIF, "italic": True}])
            textbox(sl, M, 10.95, 5.0, 0.9,
                    [{"t": f"{content['date_cn']} · {content.get('location', '')}",
                      "size": 12, "color": SAGE, "spc": 120, "after": 8},
                     {"t": f"手机竖版阅读 · 共 {total} 页", "size": 10.5,
                      "color": RGBColor(0x7A, 0x8F, 0x83)}])
            footer(sl, idx, total, "", dark=True)

        elif layout == "stat":
            background(sl, PAPER)
            head(sl, s["kicker"], s["title"])
            textbox(sl, M - 0.05, 3.46, 6.0, 1.55,
                    [{"t": s["stat_value"], "size": 92, "color": ACCENT, "bold": True, "line": 1.0}],
                    anchor=MSO_ANCHOR.TOP)
            textbox(sl, M, 5.12, 5.6, 1.15,
                    [{"t": t, "size": 24, "color": INK, "line": 1.34}
                     for t in s["stat_label"].split("\n")])
            rows(sl, s["bullets"], y0=7.05, y1=11.95, size=24, indexed=False, row_h_max=1.5)
            footer(sl, idx, total, src)

        elif layout == "story":
            background(sl, DARK)
            head(sl, s["kicker"], s["title"], dark=True, title_size=34)
            rect(sl, M, 3.62, 0.05, 1.52, ACCENT)
            textbox(sl, M + 0.36, 3.58, 5.15, 1.6,
                    [{"t": s["quote"], "size": 26, "color": CREAM, "font": SERIF, "line": 1.42}])
            textbox(sl, M + 0.38, 5.08, 5.1, 0.3,
                    [{"t": s.get("quote_src", ""), "size": 11, "color": CREAM_MUTED}])
            rect(sl, M, 5.52, W - 2 * M, 0.008, RGBColor(0x2E, 0x46, 0x3E))
            rows(sl, s["bullets"], y0=5.78, y1=11.85, size=24, color=CREAM,
                 accent=SAGE, indexed=False, row_h_max=1.22)
            footer(sl, idx, total, src, dark=True)

        elif layout == "ending":
            background(sl, DARK)
            ring(sl, -2.75, 9.35, 5.0, 5.0, RGBColor(0x2C, 0x48, 0x40), 0.9)
            head(sl, s["kicker"], s["title"], dark=True, title_size=44)
            rows(sl, s["bullets"], y0=4.0, y1=11.65, size=25, color=CREAM,
                 accent=SAGE, indexed=True, row_h_max=1.85)
            footer(sl, idx, total, src, dark=True)

        else:  # content
            background(sl, PAPER)
            head(sl, s["kicker"], s["title"])
            rows(sl, s["bullets"], y0=3.72, y1=11.95, size=26)
            footer(sl, idx, total, src)

    prs.core_properties.title = content["deck_title"]
    prs.core_properties.author = "内容编辑部"
    prs.core_properties.comments = ""
    prs.save(out_pptx)
    return total


def sanitize(name):
    return re.sub(r'[\\/:*?"<>|\s]+', "", name).strip("_")


def page_titles(content):
    out = []
    for s in content["slides"]:
        t = s["title"].replace("\n", "")
        out.append(sanitize(t)[:16])
    return out


def run(cmd, **kw):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print(r.stdout, r.stderr, file=sys.stderr)
        raise SystemExit(f"命令失败: {cmd}")
    return r


def main():
    build_dir = Path(__file__).resolve().parent
    content = json.loads((build_dir / "content_20261228.json").read_text(encoding="utf-8"))
    date = content["date"]
    event = sanitize(content["title"])
    art_title = sanitize(content["article"]["title"])
    out = Path("/workspace/github/mateyes/test") / date
    out.mkdir(parents=True, exist_ok=True)

    pptx_path = out / f"{date}_{event}.pptx"
    total = build(content, pptx_path)

    env_home = {"HOME": "/tmp", "PATH": "/usr/local/bin:/usr/bin:/bin"}
    import os
    env = {**os.environ, **env_home}

    run(f'cd "{out}" && soffice --headless --norestore --convert-to ppt:"MS PowerPoint 97" '
        f'--outdir "{out}" "{pptx_path.name}"', env=env)
    run(f'cd "{out}" && soffice --headless --norestore --convert-to pdf '
        f'--outdir "{out}" "{pptx_path.name}"', env=env)

    pdf_path = out / f"{date}_{event}.pdf"
    tmp_png = build_dir / "png"
    if tmp_png.exists():
        shutil.rmtree(tmp_png)
    tmp_png.mkdir(parents=True)
    run(f'pdftoppm -png -r 150 "{pdf_path}" "{tmp_png}/p"')
    pngs = sorted(tmp_png.glob("p-*.png"))
    assert len(pngs) == total, f"PNG 数量 {len(pngs)} != 页数 {total}"
    titles = page_titles(content)
    for i, p in enumerate(pngs, start=1):
        shutil.copy(p, out / f"{i:02d}_{titles[i - 1]}.png")

    # 短文：TXT + DOCX -> DOC
    txt_path = out / f"{date}_{art_title}.txt"
    txt_path.write_text(content["article"]["title"] + "\n\n" + content["article"]["body"] + "\n",
                        encoding="utf-8")
    docx_path = out / f"{date}_{art_title}.docx"
    write_docx(content, docx_path)
    run(f'cd "{out}" && soffice --headless --norestore --convert-to doc:"MS Word 97" '
        f'--outdir "{out}" "{docx_path.name}"', env=env)

    write_index(content, out, total)
    shutil.copy(build_dir / "content_20261228.json", out / f"content_{date}.json")
    print(f"OK pages={total} -> {out}")


def write_docx(content, path):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn as dqn
    from docx.shared import Pt as DPt

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Noto Serif CJK SC"
    st.font.size = DPt(12)
    st.element.rPr.rFonts.set(dqn("w:eastAsia"), "Noto Serif CJK SC")

    h = doc.add_paragraph()
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = h.add_run(content["article"]["title"])
    r.bold = True
    r.font.size = DPt(18)
    r.font.name = "Noto Sans CJK SC"
    r._element.rPr.rFonts.set(dqn("w:eastAsia"), "Noto Sans CJK SC")

    for para in content["article"]["body"].split("\n\n"):
        p = doc.add_paragraph(para)
        p.paragraph_format.first_line_indent = DPt(24)
        p.paragraph_format.line_spacing = 1.6
        p.paragraph_format.space_after = DPt(6)

    tail = doc.add_paragraph()
    tail.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    tr = tail.add_run(content["sources_note"])
    tr.font.size = DPt(9)
    doc.save(path)


def write_index(content, out, total):
    import html
    date = content["date"]
    items = []
    for p in sorted(out.glob("*.png")):
        t = p.stem.split("_", 1)[1] if "_" in p.stem else p.stem
        items.append(
            f'<figure><img src="{html.escape(p.name)}" alt="{html.escape(t)}" loading="lazy">'
            f'<figcaption>{html.escape(t)}</figcaption></figure>'
        )
    srcs = "".join(
        f'<li>{html.escape(s["name"])}（{html.escape(s["date"])}）</li>' for s in content["sources"]
    )
    page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(content['deck_title'])} · {date}</title>
<style>
  :root{{--paper:#f4efe5;--ink:#16221d;--accent:#c0452c;--sage:#6e8a76;}}
  *{{box-sizing:border-box;}}
  body{{margin:0;background:#0f1c18;color:var(--ink);
    font-family:"Noto Sans CJK SC","PingFang SC",sans-serif;}}
  header{{padding:56px 22px 26px;max-width:560px;margin:0 auto;color:#ece3d2;}}
  header .k{{font-size:12px;letter-spacing:.28em;color:var(--sage);}}
  header h1{{font-size:30px;line-height:1.3;margin:14px 0 10px;}}
  header p{{color:#9cb3a5;font-size:13px;line-height:1.7;margin:0;}}
  main{{max-width:560px;margin:0 auto;padding:0 12px 60px;}}
  figure{{margin:0 0 14px;}}
  img{{width:100%;display:block;border-radius:10px;}}
  figcaption{{font-size:12px;color:#7a8f83;padding:8px 4px 0;}}
  footer{{max-width:560px;margin:0 auto;padding:0 22px 70px;color:#7a8f83;font-size:12px;line-height:1.8;}}
  footer h2{{font-size:12px;letter-spacing:.2em;color:var(--sage);margin:0 0 8px;}}
  footer ul{{padding-left:18px;margin:0;}}
</style></head>
<body>
<header>
  <div class="k">每日热点 · 科普</div>
  <h1>{html.escape(content['deck_title'])}</h1>
  <p>{html.escape(content['date_cn'])} · {html.escape(content.get('location',''))} · 共 {total} 页</p>
</header>
<main>
{''.join(items)}
</main>
<footer>
  <h2>资料来源</h2>
  <ul>{srcs}</ul>
</footer>
</body></html>"""
    (out / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
