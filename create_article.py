# -*- coding: utf-8 -*-
"""Create short article in TXT and Word formats"""

# 短文内容（约500字）
article_title = "草帽一伙登陆熊本：一场用漫画治愈地震伤痕的奇幻旅程"

article_content = """草帽一伙登陆熊本：一场用漫画治愈地震伤痕的奇幻旅程

你能想象吗？当路飞、索隆、娜美这些陪伴我们长大的动漫角色，突然出现在一个城市的街头——不是在屏幕里，而是实实在在的金色铜像！

2016年4月，日本熊本县遭遇了历史罕见的连环强震。短短三天内，两次7级以上大地震轮番袭来，273人遇难，四万多栋房屋倒塌。连著名的熊本城也未能幸免，千年古城墙轰然崩塌。

就在这个时候，熊本出生的"海贼之父"尾田荣一郎站了出来。作为土生土长的熊本人，他决定用自己的方式帮助家乡重建。

他做了一个浪漫到骨子里的决定——让草帽一伙"回到"熊本！

从2018年开始，历时四年，尾田荣一郎与熊本县政府合作，在受灾最严重的9个城市，安置了10座1:1大小的金色铜像。你知道吗？每个角色的选择都藏着小心思：

娜美站在西原村的风力发电机旁——因为她能操控天气，当地村民希望她能带来"复苏之风"。
索隆守在小川市的剑道馆前——这里曾是地震重灾区，他要陪孩子们一起重拾剑道。
弗兰奇坐镇高森町的火车站——那辆在地震中被砸毁的铁路，花了整整七年才修好。
而布鲁克的吉他手指，精确地摆出了《海贼王》动画OP第一个和弦的姿势！

这哪里是普通的雕像？这分明是尾田写给家乡的一封情书！

奇迹发生了：2023年，熊本的外国游客数量暴增2.14倍，成为全日本增长最快的都道府县。原本冷清的小村庄，因为一座铜像，变成了海贼迷们的"圣地巡礼"目的地。咖啡馆开起来了，纪念品店排起了长队，孩子们的笑容也多了起来。

就在今年11月30日，熊本县知事又宣布了一个大消息——他们要新增更多海贼王铜像！

"海贼团从不抛弃任何一个伙伴，尾田老师也不会抛弃他的故乡。"

在废墟上，靠漫画重建一座城市——这听起来像极了《海贼王》里才会出现的剧情。但它真的在现实里发生了。

也许这就是好故事的魔力：它不只是用来消遣的，它还能在最艰难的时刻，告诉你——别怕，有人跟你一起航行。
"""

# 保存为TXT
txt_path = "/workspace/github/mateyes/test/20261202/海贼铜像与熊本复兴_短文.txt"
with open(txt_path, 'w', encoding='utf-8') as f:
    f.write(article_content)
print(f"TXT saved: {txt_path}")

# 保存为Word文档
try:
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    
    doc = Document()
    
    # 设置标题
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_para.add_run(article_title)
    run.font.size = Pt(22)
    run.font.bold = True
    
    # 添加空行
    doc.add_paragraph()
    
    # 按段落分割并添加正文
    paragraphs = article_content.split('\n\n')
    for i, para in enumerate(paragraphs):
        if i == 0:  # 跳过第一行标题（已经单独处理）
            continue
        p = doc.add_paragraph(para.strip())
        p.paragraph_format.line_spacing = 1.5
        for run in p.runs:
            run.font.size = Pt(14)
    
    docx_path = "/workspace/github/mateyes/test/20261202/海贼铜像与熊本复兴_短文.docx"
    doc.save(docx_path)
    print(f"Word saved: {docx_path}")
    
except ImportError:
    print("python-docx not installed, installing...")
    import subprocess
    subprocess.run(['pip', 'install', 'python-docx', '-q'])
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    
    doc = Document()
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_para.add_run(article_title)
    run.font.size = Pt(22)
    run.font.bold = True
    doc.add_paragraph()
    
    paragraphs = article_content.split('\n\n')
    for i, para in enumerate(paragraphs):
        if i == 0:
            continue
        p = doc.add_paragraph(para.strip())
        p.paragraph_format.line_spacing = 1.5
        for run in p.runs:
            run.font.size = Pt(14)
    
    docx_path = "/workspace/github/mateyes/test/20261202/海贼铜像与熊本复兴_短文.docx"
    doc.save(docx_path)
    print(f"Word saved: {docx_path}")

print("Article creation complete!")
