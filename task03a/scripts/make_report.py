"""生成开发报告 report.docx（任务 03：一阶倒立摆小车的建模与控制）。

用法：
    python make_report.py            # 输出到 ..\\docs\\report.docx
    python make_report.py -o out.docx

依赖：python-docx、Pillow（图片尺寸探测）。
"""

import argparse
import json
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(HERE, "..", "docs"))
FIGS = os.path.join(DOCS, "figs")

STATIC_TOC = None

BODY_FONT = "微软雅黑"
HEAD_FONT = "微软雅黑"


THEME_ATTRS = ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme")


def force_fonts(rfonts, name):
    """把 rFonts 钉死到某一字体，并清掉 Word 主题字体属性（主题属性优先级更高）。"""
    for attr in THEME_ATTRS:
        if rfonts.get(qn(attr)) is not None:
            del rfonts.attrib[qn(attr)]
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def set_cn_font(run, name):
    run.font.name = name
    force_fonts(run._element.rPr.rFonts, name)


def style_fonts(document):
    # 文档默认字体：全部统一为 BODY_FONT，避免 Word 主题字体（Calibri / 等线）混进来
    styles_el = document.styles.element
    rpr_default = styles_el.find(qn("w:docDefaults")).find(qn("w:rPrDefault")).find(qn("w:rPr"))
    rfonts = rpr_default.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr_default.insert(0, rfonts)
    force_fonts(rfonts, BODY_FONT)

    normal = document.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(10.5)
    normal.font.bold = False
    force_fonts(normal.element.rPr.rFonts, BODY_FONT)
    normal.paragraph_format.line_spacing = 1.4
    normal.paragraph_format.space_after = Pt(6)

    for name, size in (("Title", 22), ("Heading 1", 15), ("Heading 2", 12.5), ("Heading 3", 11)):
        st = document.styles[name]
        st.font.name = HEAD_FONT
        st.font.size = Pt(size)
        st.font.color.rgb = RGBColor(0x1F, 0x3B, 0x57)
        force_fonts(st.element.rPr.rFonts, HEAD_FONT)
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)


def para(document, text, bold=False, size=None, align=None, italic=False, color=None):
    p = document.add_paragraph()
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    set_cn_font(run, BODY_FONT)
    return p


def bullet(document, text):
    p = document.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.75)
    pf.first_line_indent = Cm(-0.4)
    pf.space_after = Pt(3)
    run = p.add_run("•　" + text)
    run.bold = False
    run.font.size = Pt(10.5)
    set_cn_font(run, BODY_FONT)
    return p


def code_block(document, text):
    for line in text.strip("\n").split("\n"):
        p = document.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.2
        p.paragraph_format.left_indent = Cm(0.6)
        run = p.add_run(line if line else " ")
        run.bold = False
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
        set_cn_font(run, BODY_FONT)


def table(document, header, rows, widths=None, font_size=9):
    t = document.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    # 固定布局，否则 Word/WPS 会按内容重新分配列宽，导致换行难看
    tblPr = t._tbl.tblPr
    layout = tblPr.makeelement(qn("w:tblLayout"), {qn("w:type"): "fixed"})
    tblPr.append(layout)

    hdr = t.rows[0].cells
    # 表头在跨页时重复，且单行不被拆到两页
    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(trPr.makeelement(qn("w:tblHeader"), {}))
    for i, h in enumerate(header):
        hdr[i].text = ""
        run = hdr[i].paragraphs[0].add_run(h)
        run.bold = True
        run.font.size = Pt(font_size)
        set_cn_font(run, HEAD_FONT)
        hdr[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in rows:
        cells = t.add_row().cells
        cells[0]._tc.getparent().get_or_add_trPr().append(
            cells[0]._tc.getparent().get_or_add_trPr().makeelement(qn("w:cantSplit"), {})
        )
        for i, v in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(v))
            run.font.size = Pt(font_size)
            set_cn_font(run, BODY_FONT)
            if i > 0:
                cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if widths:
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    document.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(document, filename, caption, width_cm=14.5):
    path = os.path.join(FIGS, filename)
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width_cm))
    cp = document.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cp.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    set_cn_font(run, BODY_FONT)


def page_break(document):
    document.add_page_break()


def add_field(paragraph, instr, placeholder="（请按 Ctrl+A 后 F9 更新）"):
    """插入一个 Word 域（如 TOC、PAGE），打开文档后可更新。"""
    r1 = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    r1._r.append(begin)

    r2 = paragraph.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    r2._r.append(it)

    r3 = paragraph.add_run()
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    r3._r.append(sep)

    if placeholder:
        ph = paragraph.add_run(placeholder)
        ph.font.size = Pt(9)
        ph.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    r5 = paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    r5._r.append(end)


def setup_page(document):
    """页眉（报告标题）+ 页脚（页码），封面页不显示。"""
    settings = document.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)

    section = document.sections[0]
    section.different_first_page_header_footer = True

    hp = section.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = hp.add_run("一阶倒立摆小车的建模与控制 · 开发报告")
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x77, 0x77, 0x77)
    set_cn_font(run, BODY_FONT)

    fp = section.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lead = fp.add_run("第 ")
    lead.font.size = Pt(9)
    add_field(fp, " PAGE ", placeholder="1")
    tail = fp.add_run(" 页")
    tail.font.size = Pt(9)


def cover(document):
    """封面：题目 + 姓名/学号。"""
    for _ in range(5):
        document.add_paragraph()

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("一阶倒立摆小车的建模与控制")
    run.bold = True
    run.font.size = Pt(28)
    run.font.color.rgb = RGBColor(0x1F, 0x3B, 0x57)
    set_cn_font(run, HEAD_FONT)

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("—— Webots 仿真环境下的建模、算法实现与鲁棒性分析 ——")
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    set_cn_font(run, HEAD_FONT)

    for _ in range(6):
        document.add_paragraph()

    info = [
        ("姓　　名", "郝锐哲"),
        ("学　　号", "2026111224"),
    ]
    for k, v in info:
        p = document.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(12)
        r0 = p.add_run(k + "：")
        r0.font.size = Pt(13)
        set_cn_font(r0, HEAD_FONT)
        r1 = p.add_run(v)
        r1.font.size = Pt(13)
        set_cn_font(r1, BODY_FONT)
        r1.underline = True

    page_break(document)


def build(document):
    # ---------------- 封面 ----------------
    cover(document)

    document.add_heading("摘要", level=1)
    para(document,
         "本报告在 Webots 中搭建了小车—摆杆（一阶倒立摆）系统，给出物理参数、标定实验与线性化模型，"
         "设计并实现了串级 PD 与 LQR 两种控制算法。在 0.3 m 阶跃输入下，串级 PD 的最大倾角 2.60°、"
         "上升时间 0.96 s、峰值推力 1.66 N；LQR 的最大倾角 2.15°、上升时间 1.26 s、峰值推力 3.06 N。"
         "两者稳态误差均小于 1 mm。脉冲扰动（推小车 2 N / 4 N）下系统分别在 1.7 s / 1.9 s 内完全恢复，"
         "最大倾角 1.43° / 2.93°。参数摄动（摆杆质量 ±50%、小车质量 ±50%、摆杆长度 ±20%）全部保持稳定，"
         "唯一可见退化出现在小车质量翻倍时（调节时间 +38%、2% 超调、5 mm 稳态误差），"
         "摆杆加重到 2 kg（10 倍）时因执行器饱和而失控，标定了系统物理上限。")
    p = document.add_paragraph()
    run = p.add_run("关键词：")
    run.bold = True
    run.font.size = Pt(10.5)
    set_cn_font(run, HEAD_FONT)
    run = p.add_run("倒立摆；串级 PD；LQR；Webots 仿真；鲁棒性；参数整定")
    run.font.size = Pt(10.5)
    set_cn_font(run, BODY_FONT)

    page_break(document)

    # ---------------- 目录 ----------------
    tp = document.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = tp.add_run("目　录")
    run.bold = True
    run.font.size = Pt(16)
    run.font.color.rgb = RGBColor(0x1F, 0x3B, 0x57)
    set_cn_font(run, HEAD_FONT)
    tp.paragraph_format.space_after = Pt(12)
    if STATIC_TOC:
        for title, page in STATIC_TOC:
            ep = document.add_paragraph()
            pf = ep.paragraph_format
            pf.tab_stops.add_tab_stop(Cm(15.8), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            pf.space_after = Pt(0)
            indent = "　　" if title[:2].strip() and any(ch.isdigit() for ch in title[:3]) and "." in title[:4] else ""
            r1 = ep.add_run(indent + title)
            r1.font.size = Pt(10)
            set_cn_font(r1, BODY_FONT)
            r2 = ep.add_run("\t" + str(page))
            r2.font.size = Pt(10)
            set_cn_font(r2, BODY_FONT)
    else:
        toc_para = document.add_paragraph()
        add_field(toc_para, ' TOC \\o "1-3" \\h \\z \\u ', placeholder="（在 Word 中全选后按 F9 生成目录）")

    page_break(document)

    # ---------------- 1 任务与交付 ----------------
    document.add_heading("1　任务与交付物", level=1)
    document.add_heading("1.1　任务要求", level=2)
    para(document,
         "在 Webots 中完成一个一阶倒立摆小车的建模与控制。控制算法不限。"
         "要求：给出小车与摆杆的物理参数和简化模型，画出控制框图；至少实现并对比两种控制算法，说明选择理由；"
         "给出阶跃、脉冲扰动和参数摄动下的响应曲线。提交 Git 仓库链接（保留完整 commit 记录）、"
         "Webots world 文件、控制代码、开发文档与录屏。")

    document.add_heading("1.2　完成情况", level=2)
    table(document,
          ["任务要求", "交付内容", "状态"],
          [
              ["物理参数与简化模型", "§3；docs/model.md", "完成"],
              ["控制框图", "§4；figs/block_diagram.png", "完成"],
              ["两种算法实现与对比", "§5–7；串级 PD + LQR", "完成"],
              ["阶跃响应曲线", "§7；figs/pd_vs_lqr.png", "完成"],
              ["脉冲扰动曲线", "§8；figs/impulse_cart.png", "完成"],
              ["参数摄动曲线", "§9；figs/perturb_*.png", "完成"],
              ["World 文件", "worlds/cart_pole.wbt", "完成"],
              ["控制代码", "controllers/cart_pole/{cart_pole,model}.py", "完成"],
              ["开发文档", "本报告 + docs/model.md", "完成"],
              ["录屏", "§8 视频；docs/video/*.mp4", "完成"],
              ["Git 提交记录", "分阶段提交（10 次）", "完成"],
          ],
          widths=[4.6, 9.0, 2.2])

    # ---------------- 2 环境 ----------------
    document.add_heading("2　仿真环境与工程结构", level=1)
    document.add_heading("2.1　软件环境", level=2)
    bullet(document, "Webots R2023b（安装于 D:\\WebotsR2023b，Windows）")
    bullet(document, "控制器语言：Python 3（仅使用 Webots 自带 controller 模块与标准库，无第三方依赖）")
    bullet(document, "离线绘图与分析：matplotlib + numpy（生成报告中全部曲线图）")
    para(document, "无头批量化仿真的启动方式：", bold=True)
    code_block(document,
               "webots.exe --batch --mode=fast --no-rendering --stdout --stderr \\\n"
               "    --port=<端口> task03a/worlds/cart_pole.wbt")
    para(document,
         "必须在仓库根目录用相对路径启动（传绝对路径会报 “webots: too many arguments.”）；"
         "每次仿真需要换一个 --port，否则会与已打开的 GUI 实例冲突。")

    document.add_heading("2.2　工程结构", level=2)
    code_block(document,
               "task03a/\n"
               "├── worlds/cart_pole.wbt          世界文件（小车、摆杆、关节、传感器、相机视角）\n"
               "├── controllers/cart_pole/\n"
               "│   ├── cart_pole.py              控制主程序（PD / LQR 可切换，含扰动与数据记录）\n"
               "│   └── model.py                  物理建模：A/B、离散化、LQR 求解（纯标准库）\n"
               "├── scripts/                      仿真驱动、绘图、框图、报告生成\n"
               "├── data/                         每次仿真的 CSV 数据与中间图\n"
               "└── docs/\n"
               "    ├── model.md                  建模与调参全记录\n"
               "    ├── report.docx               本报告\n"
               "    └── figs/                     所有插图")

    # ---------------- 3 模型 ----------------
    document.add_heading("3　物理参数与简化模型", level=1)
    document.add_heading("3.1　几何与质量参数", level=2)
    table(document,
          ["部件", "几何尺寸", "质量", "说明"],
          [
              ["小车", "0.20 × 0.10 × 0.20 m", "0.50 kg", "沿水平导轨平移，无轮"],
              ["摆杆", "0.02 × 0.50 × 0.02 m", "0.20 kg", "均质细杆，铰接在小车顶部"],
              ["铰点高度", "距小车中心 0.06 m", "—", "摆杆质心距铰点 l = 0.25 m"],
              ["导轨", "行程 ±1 m（设计值）", "—", "滑块关节 + 直线电机"],
              ["地面", "4 × 0.1 × 4 m", "—", "静止刚体，摩擦默认"],
          ],
          widths=[2.6, 4.6, 2.4, 6.0])
    para(document,
         "世界文件中的质量以密度给出：摆杆 Physics { density 1000 }（体积 2e-4 m³ → 0.2 kg），"
         "小车 Physics { density 125 }（体积 4e-3 m³ → 0.5 kg）。"
         "改用密度而非质量，可避免 Webots 报 “Both 'density' and 'mass' specified” 警告。")

    document.add_heading("3.2　关节、传感器与执行器", level=2)
    table(document,
          ["设备", "类型", "关键参数", "用途"],
          [
              ["SliderJoint + LinearMotor", "移动副 + 直线电机", "maxForce 10 N，行程 ±1 m", "驱动小车（力控）"],
              ["HingeJoint + RotationalMotor", "转动副 + 转动电机", "maxTorque 2 N·m，限位 ±1.57 rad", "推起摆杆 / 施加扰动"],
              ["cart_pos", "PositionSensor", "1 ms 采样", "小车位置 x"],
              ["pole_angle", "PositionSensor", "1 ms 采样", "摆杆角度 θ"],
              ["basicTimeStep", "仿真步长", "1 ms", "控制器与物理同步"],
          ],
          widths=[4.4, 3.6, 4.6, 3.4])

    document.add_heading("3.3　坐标系：必须显式声明 NUE", level=2)
    para(document,
         "Webots 的 WorldInfo 默认 coordinateSystem 为 ENU（X 东、Y 北、Z 上，重力沿 −Z）。"
         "本工程按“Y 向上”的直觉搭建（地面 y = −0.05、小车 y = +0.05、摆杆沿 +Y），"
         "若不声明坐标系，摆杆会变成“水平躺着”，铰链轴与重力平行，重力矩恒为零——表现为摆杆永远不动。"
         "因此世界文件首部显式写入：")
    code_block(document, 'WorldInfo {\n    coordinateSystem "NUE"   # X 北、Y 上、Z 东\n    basicTimeStep 1\n}')
    para(document,
         "另一个坑：Solid.translation 是相对父 Solid 原点的偏移，铰链的 anchor 只移动转轴位置、"
         "不会移动子物体。摆杆初版写成 translation 0 0.25 0，导致铰点落在杆身内部（有效摆长变成 0.19 m），"
         "改为 0 0.31 0 后标定出的摆长才是设计的 0.25 m。")

    document.add_heading("3.4　标定实验", level=2)
    para(document,
         "为确认仿真参数与解析模型一致，做了四组隔离实验（均用 GPS / PositionSensor 直接测量）：")
    table(document,
          ["实验", "隔离条件", "测量结果", "理论值", "结论"],
          [
              ["推力标定", "摆杆锁死，施加 +1 N", "d²x/dt² = 1.44 m/s²", "1/(M+m) = 1.43", "力控准确"],
              ["自由摆", "小车锁死，θ0 = 0.03 rad", "d²θ/dt²/θ = 29.4 s^-2", "3g/(2l) = 29.4", "重力矩正确"],
              ["耦合项", "摆杆自由，施加 +1 N", "d²x/dt² ≈ 1.86 m/s²", "1.82", "小车—摆杆耦合正确"],
              ["耦合项", "同上", "d²θ/dt² ≈ 5.6 rad/s²", "5.45", "近似线性，误差 3%"],
          ],
          widths=[2.4, 4.4, 4.0, 3.2, 3.0])
    para(document,
         "符号约定（标定确认）：θ > 0 表示摆杆顶端偏向 −X；推力 F > 0 使小车沿 +X 加速、并使 θ 增大。")

    document.add_heading("3.5　动力学方程与线性化", level=2)
    para(document,
         "对小车—摆杆系统（小车质量 M、摆杆质量 m、摆长 l、转动惯量 I = m(4l²/3)/4），"
         "以 x、θ 为广义坐标，忽略摩擦，可写成：")
    code_block(document,
               "(M + m)·d²x/dt² + m·l·cosθ·d²θ/dt² − m·l·sinθ·dθ/dt² = F\n"
               "m·l·cosθ·d²x/dt² + (I + m·l²)·d²θ/dt² − m·g·l·sinθ = 0")
    para(document,
         "在 θ = 0 附近线性化（sinθ ≈ θ, cosθ ≈ 1, dθ/dt² ≈ 0），并代入 M = 0.5、m = 0.2、l = 0.25、g = 9.81，"
         "得到状态空间模型（状态取 [x, dx/dt, θ, dθ/dt]^T）：")
    code_block(document,
               "A = [[0, 1, 0, 0], [0, 0, 2.6755, 0], [0, 0, 0, 1], [0, 0, 37.4564, 0]]\n"
               "B = [0, 1.8182, 0, 5.4545]^T")
    para(document,
         "特征多项式为 s²(s² − 37.4564)，开环极点为 0、0、±6.12 rad/s——两个积分极点（小车位置、速度）"
         "和一个右半平面极点（摆杆的倒立不稳定极点），可控性矩阵秩为 4，系统完全可控。")

    # ---------------- 4 框图 ----------------
    document.add_heading("4　控制框图", level=1)
    figure(document, "block_diagram.png", "图 1　控制框图：(a) 串级 PD；(b) LQR")
    para(document,
         "串级 PD 的外环把位置误差转换为“期望倾角 θ_ref”，内环把倾角误差转换为推力。"
         "这样分工的理由是：小车—摆杆是非最小相位系统——想让小车向右走，必须先让摆杆向右倒，"
         "再由内环把小车“追”过去。外环输出推力是不可能的（会立刻把杆推倒）。"
         "LQR 没有内外环之分，四个状态各配一个增益，等价于“内外环一起被最优分配”。")

    # ---------------- 5 PD ----------------
    document.add_heading("5　算法一：串级 PD", level=1)

    document.add_heading("5.1　结构：为什么是两层", level=2)
    code_block(document,
               "θ_ref = KX·(x_ref − x) + KDX·dx/dt\n"
               "F     = KTH·(θ_ref − θ) − KDTH·dθ/dt        (限幅 ±10 N)")
    para(document,
         "倒立摆只有一个执行器（推小车），却要同时管两个量（小车位置与摆杆角度），这就是“欠驱动”。"
         "串级 PD 的分工是：内环只管“让摆杆追上我指定的倾角 θ_ref”，响应要快；"
         "外环只管“通过改变 θ_ref 让小车挪到目标位置”，响应要慢。"
         "只要内环比外环快一个数量级以上（本设计约 10 倍），外环就可以把内环当成一个“已经跟上的执行器”来设计，"
         "两层可以分开调——这正是后面调参能一条一条拧的前提。")

    document.add_heading("5.2　第一版直觉参数为什么会发散", level=2)
    para(document,
         "最初的参数是凭直觉给的：KX = 0.30、KDX = 0.60、KTH = 40、KDTH = 5。跑 6 s 的结果是"
         "摆杆倒下、小车一路冲到 230 m 之外（远超 ±1 m 行程）。"
         "把四个增益代回闭环矩阵算极点，得到一对实部为正的极点 +10.71 ± 12.25j —— 系统本身就是不稳定的，"
         "发散不是数值意外，而是参数确实落在不稳定区。")
    para(document,
         "原因可以这样理解：外环把位置误差放大成 θ_ref，KX 给到 0.30 时，只要小车差 10 cm 就要求摆杆倾 0.03 rad；"
         "而内环 KTH = 40 相对偏“软”，来不及把杆摆到那个角度，外环看到位置没动就继续加大指令，"
         "两者互相催逼，杆先倒，随即失控。"
         "换句话说，欠驱动系统里“外环太急 + 内环太软”是一对致命组合，而这两个参数恰好同时踩中。")

    document.add_heading("5.3　调参方法：三条规矩", level=2)
    bullet(document, "一次只改一个数。四个增益互相耦合，同时改两处就说不清是谁起的作用。")
    bullet(document, "先内环后外环。内环决定“杆听不听话”，它不稳，外环怎么调都是在流沙上盖楼。")
    bullet(document, "每次都留指标。峰值推力、最大倾角、上升时间、调节时间、稳态误差五项全部记进 CSV 与表格，"
                     "不同参数之间比较的是数字，不是“看着还行”。")
    para(document,
         "另外把四个增益的作用按“旋钮”理解：KX 是对位置的“着急程度”，KDX 是对小车速度的阻尼，"
         "KTH 是对角度误差的“手感”，KDTH 是对杆转速的抑制。调参的过程本质上是给这四个旋钮找一组不打架的位置。")

    document.add_heading("5.4　迭代记录", level=2)
    para(document,
         "下表是 6 s、0.3 m 阶跃下逐轮实测的六组数据（每轮只动一个参数，全部来自真实仿真 CSV）。")
    table(document,
          ["轮次", "改动", "峰值推力", "最大倾角", "上升", "调节", "结论"],
          [
              ["基准", "KX .20 / KDX .20 / KTH 30 / KDTH 5", "1.81 N", "3.80°", "1.149 s", "2.320 s", "已能稳定"],
              ["1", "KTH 30 → 40", "2.37 N", "4.54°", "1.279 s", "2.210 s", "倾角更大，反直觉"],
              ["2", "KX 0.20 → 0.15", "1.35 N", "2.86°", "1.929 s", "3.870 s", "更稳但慢 1.5 s"],
              ["3", "KX 0.20 → 0.18", "1.62 N", "3.42°", "1.409 s", "2.860 s", "折中点"],
              ["4", "KDTH 5 → 8（KX 0.18）", "1.66 N", "2.60°", "0.959 s", "3.550 s", "倾角最小、起速最快"],
              ["5", "KDX 0.20 → 0.25", "1.68 N", "2.33°", "2.279 s", "4.610 s", "接近过程被拖死"],
              ["6", "KDX 0.20 → 0.30", "1.70 N", "2.25°", "2.979 s", "> 6 s", "6 s 内进不了误差带"],
          ],
          widths=[1.2, 6.2, 2.1, 2.1, 1.9, 1.9, 3.4], font_size=8.5)
    figure(document, "pd_tuning.png", "图 2　四组典型参数下的阶跃响应（KTH 过大、KX 偏小、最终参数）", width_cm=13.5)

    document.add_heading("5.5　从数据里读出来的四件事", level=2)
    bullet(document,
           "KTH 不是“扶正力度”。加大 KTH 直觉上应该把杆压得更紧，实测反而使最大倾角从 3.80° 涨到 4.54°。"
           "因为 KTH 真正决定的是内环对外环指令 θ_ref 的服从程度：它越大，小车为了摆到 θ_ref 加减速越猛，"
           "杆反而被甩得更开。真正压倾角的是 KDTH（阻尼）。")
    bullet(document,
           "KX 是“倾角 与 到位速度”的单一权衡旋钮。0.15 / 0.18 / 0.20 三组曲线形状完全一样，只是整体缩放："
           "KX 小 → 杆摆得少、到位慢；KX 大 → 反之。选 0.18 是在 2.60° 倾角与 3.55 s 到位之间取的中道。")
    bullet(document,
           "KDX 有硬上限。超过 0.20 之后，小车速度的阻尼会拖慢整个接近过程：0.25 时调节时间翻到 4.61 s，"
           "0.30 时 6 s 内根本进不了 ±2% 误差带。所以这个旋钮只能微调，不能当主旋钮用。")
    bullet(document,
           "KDTH 是双面的。它把倾角从 3.42° 压到 2.60°、上升时间从 1.409 s 砍到 0.959 s，"
           "但代价是末段更容易冲过头，调节时间从 2.86 s 涨到 3.55 s。")

    document.add_heading("5.6　最终参数", level=2)
    table(document,
          ["参数", "取值", "作用", "选它的理由"],
          [
              ["KX", "0.18", "位置误差 → 期望倾角", "倾角与速度的折中点"],
              ["KDX", "0.20", "速度阻尼（外环）", "再大就拖慢到位"],
              ["KTH", "30.0", "角度误差 → 推力", "再大反而甩得更开"],
              ["KDTH", "8.0", "角速度阻尼（内环）", "压倾角最有效的一档"],
          ],
          widths=[2.2, 2.0, 5.0, 7.8])
    para(document,
         "这组参数的实测指标：峰值推力 1.66 N、最大倾角 2.60°、超调 0%、上升 0.96 s、调节 3.55 s、稳态误差 0.5 mm。"
         "内环对角速度的增益为 KTH·KDTH = 240 N/(rad/s)，即摆杆角速度超过 0.042 rad/s 推力就饱和——"
         "这是第 8 章“角冲量”实验失效的直接原因，也是这组参数唯一的“软肋”。")

    # ---------------- 6 LQR ----------------
    document.add_heading("6　算法二：LQR", level=1)

    document.add_heading("6.1　求解与数值", level=2)
    code_block(document,
               "J = ∫ (x^TQx + R·u²) dt ,   u = −K·x ,   K = R^-1 B^T P\n"
               "Q = diag(1, 0.1, 10, 1) ,   R = 0.01")
    para(document,
         "求解 Riccati 方程采用 Kleinman 迭代（Ackermann 法给出稳定初值，再用 Lyapunov 方程迭代），"
         "结果与 scipy.linalg.solve_continuous_are 的差为 2e-13。解得：")
    code_block(document,
               "K = [ −10.0000,  −11.8665,  71.0314,  15.1775 ]\n"
               "闭环极点 = −55.43,  −3.20,  −1.29 ± 1.16j")

    document.add_heading("6.2　Q 与 R 是怎么定的", level=2)
    para(document,
         "LQR 不调增益，只调“你在乎什么”。四个状态各给一个权重，执行器给一个代价权重，解出来的 K 就是唯一答案。"
         "本设计的选择依据有三条：")
    bullet(document,
           "杆比车重要。θ 的权重给 10，x 的权重只给 1。理由是物理后果不对称：车偏 10 cm 只是任务没过，"
           "杆倒 0.3 rad 就是系统崩溃。")
    bullet(document,
           "推力便宜但有上限。R = 0.01 取得很小，因为 ±10 N 的执行器相对额定需求（1.7 N 左右）有余量，"
           "“多用力换快响应”是划算的；但上限在那儿，所以不能取到 0。")
    bullet(document,
           "速度权重给最小（0.1）。速度是差分算出来的，噪声最大，权重一大就会把噪声放大成抖动。")
    para(document,
         "这组 Q/R 对应的闭环极点是 −55.43、−3.20、−1.29 ± 1.16j：一对快极点（内环，约 55 rad/s）"
         "和一对关于积分状态的慢极点（外环，约 1.7 rad/s），快慢比约 30 倍，说明 LQR 自己算出了“分层”结构——"
         "这正是 PD 靠手工分离带宽想做同一件事。")

    document.add_heading("6.3　把 K 翻译成“串级 PD 的语言”", level=2)
    para(document,
         "为了和 PD 对照，可以把 K 的四个元素按 PD 的角色重新解读（下标 d 表示对时间求导；量纲不同，只看相对大小）：")
    table(document,
          ["角色", "串级 PD 的等效增益", "LQR 的对应元素", "解读"],
          [
              ["角度 → 推力（内环比例）", "KTH = 30", "Kθ = 71.0", "LQR 内环硬一倍多，所以杆压得更死"],
              ["角速度 → 推力（内环阻尼）", "KTH·KDTH = 240", "Kdθ = 15.2", "LQR 阻尼相对轻，靠大比例项撑住"],
              ["位置误差 → 推力（外环）", "−KTH·KX = −5.4", "Kx = −10.0", "LQR 外环推力更大，但被内环钳住"],
              ["速度 → 推力（外环阻尼）", "KTH·KDX = 6.0", "Kdx = −11.9", "LQR 更愿意刹车，到位更慢"],
          ],
          widths=[4.6, 4.2, 3.2, 5.0], font_size=8.5)
    para(document,
         "对照下来结论很清楚：LQR 的“最优”其实就是按 Q/R 把资源更多分给了角度通道，"
         "所以实测最大倾角 2.15°（PD 是 2.60°），代价是到位更慢（1.26 s vs 0.96 s）、推力更大（3.06 N vs 1.66 N）。"
         "两者没有高下之分，只是被调成了两种性格——这一点在第 7 章的对比表里可以直接看出来。")

    # ---------------- 7 对比 ----------------
    document.add_heading("7　阶跃响应对比", level=1)
    para(document, "测试条件：目标位置在 t = 1.0 s 由 0 阶跃到 0.3 m，两算法使用同一套指标定义。")
    table(document,
          ["指标", "串级 PD", "LQR", "说明"],
          [
              ["峰值推力", "1.66 N", "3.06 N", "均为上限 10 N 的 17% / 31%"],
              ["最大倾角", "2.60°", "2.15°", "LQR 更看重 θ"],
              ["超调", "0 %", "2.9 %", "PD 无超调"],
              ["上升时间（10→90%）", "0.96 s", "1.26 s", "PD 更快"],
              ["调节时间（±2%）", "3.55 s", "3.63 s", "相当"],
              ["稳态误差", "0.5 mm", "0.1 mm", "均满足 < 1 mm"],
          ],
          widths=[4.4, 3.2, 3.2, 6.6])
    figure(document, "pd_vs_lqr.png", "图 3　0.3 m 阶跃响应：串级 PD 与 LQR 对比")
    para(document,
         "两条曲线形状几乎一致：都是“先向反方向退一点（约 −0.05 m）让杆倒向目标方向，再追上去”。"
         "这印证了倒立摆运动的固有特征——先“反向蓄势”，再看谁把倾角压得更紧。")

    # ---------------- 8 脉冲 ----------------
    document.add_heading("8　脉冲扰动", level=1)
    para(document,
         "在 t = 3.0 s 给小车一次持续 0.1 s 的推力脉冲（相当于侧面推一把），目标位置保持 0，增益不变。")
    table(document,
          ["指标", "标称（2 N，Δv ≈ 0.29 m/s）", "加强（4 N，Δv ≈ 0.57 m/s）"],
          [
              ["摆杆最大倾角", "1.43°", "2.93°"],
              ["小车最大偏移", "3.7 cm", "7.3 cm"],
              ["峰值推力", "2.28 N", "4.57 N"],
              ["θ 回到 ±1° 内", "0.22 s", "1.16 s"],
              ["x 回到 ±1 cm 内", "1.72 s", "1.88 s"],
              ["终态误差", "0.1 mm / 0.01°", "0.3 mm / 0.02°"],
          ],
          widths=[4.8, 6.4, 6.2])
    figure(document, "impulse_cart.png", "图 4　推小车型脉冲扰动响应（两档强度）")
    para(document,
         "两档均完全恢复且无残余振荡；冲击加倍后各项指标按比例增长约 2 倍，属线性区正常表现。")

    document.add_heading("8.1　边界：直接给摆杆角冲量", level=2)
    table(document,
          ["扰动", "摆杆峰值倾角", "小车最大偏移", "8 s 时状态"],
          [
              ["0.05 N·m × 0.05 s（Δω ≈ 0.15 rad/s）", "9.2°", "56.8 cm", "θ = −5.8°，缓慢回升"],
              ["0.1 N·m × 0.05 s（Δω ≈ 0.3 rad/s）", "18.5°", "114 cm", "θ = −38°，已倒下"],
              ["同上，改用 LQR", "15.9°", "149 cm", "θ = −11.7°，未恢复"],
          ],
          widths=[6.4, 3.6, 3.4, 4.0])
    figure(document, "impulse_pole.png", "图 5　摆杆角冲量（超出鲁棒边界）")
    para(document,
         "失效机理：内环角速度增益 KTH·KDTH = 240 N/(rad/s)，摆杆被“拧”一下后控制器以 10 N 满力反推，"
         "小车被推出 0.3–0.5 m/s 的速度；而外环回中模态较慢（闭环极点 −1.29 ± 1.16j，时间常数约 0.8 s），"
         "来不及在小车跑远前把状态拉回线性区，越走越偏。"
         "这属于当前增益的鲁棒边界，而非实现错误。")

    # ---------------- 9 参数摄动 ----------------
    document.add_heading("9　参数摄动", level=1)
    para(document,
         "增益完全不动（KX 0.18 / KDX 0.20 / KTH 30 / KDTH 8），只改世界文件中的物理参数，"
         "跑同一个 0.3 m 阶跃。变体世界的生成方法见 11.2 节。")

    document.add_heading("9.1　摆杆质量 0.1 / 0.2 / 0.3 / 0.4 kg", level=2)
    table(document,
          ["摆杆质量", "峰值力", "最大倾角", "超调", "上升", "调节", "稳态误差"],
          [
              ["0.1 kg", "1.63 N", "2.57°", "0 %", "0.98 s", "3.53 s", "0.2 mm"],
              ["0.2 kg（额定）", "1.66 N", "2.60°", "0 %", "0.96 s", "3.55 s", "0.5 mm"],
              ["0.3 kg", "1.68 N", "2.63°", "0 %", "0.94 s", "3.53 s", "1.0 mm"],
              ["0.4 kg", "1.69 N", "2.66°", "0.1 %", "0.92 s", "3.49 s", "1.7 mm"],
          ],
          widths=[3.4, 2.2, 2.6, 1.8, 1.8, 1.8, 2.2])
    figure(document, "perturb_mass.png", "图 6　摆杆质量摄动：四条曲线几乎重合")
    para(document,
         "原因：均质杆绕轴转动的角加速度与自身质量无关——d²θ/dt² = (3/2l)(d²x/dt²·cosθ − g·sinθ) 中质量与惯量被约掉，"
         "质量只能通过“反作用到小车”这条弱路径影响系统，故 ±50% 几乎无感。")

    document.add_heading("9.2　小车质量 0.25 / 0.5 / 1.0 kg", level=2)
    table(document,
          ["小车质量", "峰值力", "最大倾角", "超调", "上升", "调节", "稳态误差"],
          [
              ["0.25 kg", "1.55 N", "2.46°", "0 %", "1.03 s", "3.33 s", "0.1 mm"],
              ["0.5 kg（额定）", "1.66 N", "2.60°", "0 %", "0.96 s", "3.55 s", "0.5 mm"],
              ["1.0 kg", "1.80 N", "2.80°", "2.0 %", "0.79 s", "4.91 s", "4.9 mm"],
          ],
          widths=[3.4, 2.2, 2.6, 1.8, 1.8, 1.8, 2.2])
    figure(document, "perturb_cart.png", "图 7　小车质量摄动：翻倍时出现可见退化")
    para(document,
         "这是三组摄动中唯一出现可见退化的：车质量翻倍后，同样的 1.7 N 只能产生一半加速度，"
         "外环到位变慢（调节时间 +38%）、出现 2% 超调与 5 mm 稳态误差，但系统仍然稳定、仍然完成任务。")

    document.add_heading("9.3　摆杆长度 0.4 / 0.5 / 0.6 m", level=2)
    table(document,
          ["摆杆长度", "峰值力", "最大倾角", "调节时间", "稳态误差"],
          [
              ["0.4 m", "1.58 N", "2.54°", "3.66 s", "0.1 mm"],
              ["0.5 m（额定）", "1.66 N", "2.60°", "3.55 s", "0.5 mm"],
              ["0.6 m", "1.73 N", "2.65°", "3.43 s", "0.9 mm"],
          ],
          widths=[3.6, 2.4, 2.8, 2.6, 2.4])
    para(document, "长度改变的是“倒得多快”（3g/2l），但外环本就在按倾角补偿，闭环后差异仅 3%。")
    figure(document, "perturb_len.png", "图 8　摆杆长度摄动：0.4 / 0.5 / 0.6 m", width_cm=13.5)

    document.add_heading("9.4　边界：摆杆 2 kg（10 倍）", level=2)
    para(document,
         "同一组增益下直接失控：推力打满 10 N、摆杆倒到限位 1.57 rad、小车冲到 1.0 m。"
         "说明执行器余量（额定峰值 1.7 N 对比上限 10 N，约 6 倍）是最后一道护城河——"
         "参数摄动吃掉的余量一旦超过它，任何增益都救不回来。")

    # ---------------- 10 总结 ----------------
    document.add_heading("10　鲁棒性总结与局限", level=1)
    bullet(document, "对“推小车”型扰动余量充足：2 N 与 4 N 两档均在 2 s 内完全恢复，无残余振荡。")
    bullet(document, "对“拧摆杆”型扰动余量很小：角速度超过约 0.15 rad/s 即进入缓慢恢复区，0.3 rad/s 会倒下。")
    bullet(document, "参数摄动 ±50%（质量）与 ±20%（长度）全部稳定；小车质量翻倍是唯一可见退化点。")
    bullet(document, "阈值为执行器饱和：摆杆 2 kg 时 F 打满 10 N 仍不足以维持平衡。")
    para(document,
         "局限与后续可改进项：① 角冲量响应可通过降低内环导数增益、提高推力上限或加入前馈改善，"
         "代价是阶跃响应的倾角会变大；② 当前世界未设置导轨硬限位，极端情况下小车可跑出 ±1 m 设计行程；"
         "③ 控制器使用有限差分 + 一阶低通估计速度，采样噪声与延迟未建模。")

    # ---------------- 11 复现 ----------------
    document.add_heading("11　复现方法", level=1)
    document.add_heading("11.1　运行一次仿真", level=2)
    code_block(document,
               "# 在仓库根目录、PowerShell 下执行\n"
               "& task03a\\scripts\\run_sim.ps1 -Tune '{\"algo\":\"pd\",\"x_step\":0.3}' -Port 1450\n\n"
               "# 指定算法（LQR）\n"
               "& task03a\\scripts\\run_sim.ps1 -Tune '{\"algo\":\"lqr\"}' -Port 1451\n\n"
               "# 脉冲扰动（推小车 4 N × 0.1 s）\n"
               "& task03a\\scripts\\run_sim.ps1 -Tune '{\"kick_force\":4.0,\"kick_duration\":0.1,\"x_step\":0,\"t_end\":8}' -Port 1452")
    para(document, "结果写在 task03a\\data\\sim.csv，列为 t, x, dx/dt, θ, dθ/dt, x_ref, F, θ_ref。")

    document.add_heading("11.2　参数摄动变体", level=2)
    para(document, "复制 cart_pole.wbt 后只改一处物理参数，再用 -World 指到变体文件：")
    code_block(document,
               "# 摆杆密度 1000 → 0.2 kg；改 500/1500/2000 得到 0.1/0.3/0.4 kg\n"
               "# 小车密度 125  → 0.5 kg；改 62.5/250    得到 0.25/1.0 kg\n"
               "# 摆杆长度：size 0.02 0.5 0.02 → 0.02 0.4 0.02 或 0.02 0.6 0.02\n"
               "#           同时 translation 0 0.31 0 → 0 0.26 0 或 0 0.36 0\n\n"
               "& task03a\\scripts\\run_sim.ps1 -Tune '{\"x_step\":0.3}' -Port 1453 \\\n"
               "    -World task03a/worlds/_perturb_m3.wbt")
    para(document, "变体世界必须放在 task03a\\worlds\\ 下，Webots 才能在其上层目录找到 controllers\\。")

    document.add_heading("11.3　绘图与报告", level=2)
    code_block(document,
               "python task03a\\scripts\\plot.py data\\sim_pd.csv data\\sim_lqr.csv -o docs\\figs\\pd_vs_lqr.png\n"
               "python task03a\\scripts\\impulse.py data\\sim_impulse_cart2.csv -o docs\\figs\\impulse_cart.png\n"
               "python task03a\\scripts\\blockdiagram.py -o docs\\figs\\block_diagram.png\n"
               "python task03a\\scripts\\make_report.py -o docs\\report.docx")

    # ---------------- 12 结论 ----------------
    document.add_heading("12　结论", level=1)
    para(document,
         "1）在 Webots 中正确搭建倒立摆系统的关键是坐标系（显式 NUE）与铰点几何（translation 相对父节点），"
         "两处错误都会表现为“摆杆永远不动”，与控制器无关。")
    para(document,
         "2）串级 PD 与 LQR 在 0.3 m 阶跃下性能接近：PD 更快更省力（0.96 s / 1.66 N），"
         "LQR 倾角更小、稳态更准（2.15° / 0.1 mm），说明在本任务中“结构（双环 + 阻尼）”比“参数来源”更关键。")
    para(document,
         "3）系统对“推小车”型扰动与常规参数摄动有良好鲁棒性；对“拧摆杆”型角冲量与极端参数（摆杆 2 kg）失效，"
         "根本限制是 10 N 的推力上限——峰值需求仅 1.7 N，余量约 6 倍。")
    para(document,
         "4）工程内所有结论均由 CSV 数据支撑，可用 11 节的命令完整复现。")

    # ---------------- 参考文献 ----------------
    document.add_heading("参考文献", level=1)
    refs = [
        "[1] Cyberbotics Ltd. Webots User Guide R2023b[EB/OL]. https://cyberbotics.com/doc/guide/index, 2026-11.",
        "[2] Cyberbotics Ltd. Webots Reference Manual: WorldInfo、HingeJoint、SliderJoint 节点定义[EB/OL]. "
        "D:\\WebotsR2023b\\resources\\nodes\\, 2026-11.",
        "[3] Åström K J, Furuta K. Swinging up a pendulum by energy control[J]. Automatica, 2000, 36(2): 287-295.",
        "[4] 胡寿松. 自动控制原理[M]. 7 版. 北京: 科学出版社, 2019.",
        "[5] Anderson B D O, Moore J B. Optimal Control: Linear Quadratic Methods[M]. "
        "Englewood Cliffs: Prentice-Hall, 1990.",
        "[6] Tedrake R. Underactuated Robotics: Algorithms for Walking, Running, Swimming, Flying, and "
        "Manipulation (Course Notes for MIT 6.832)[EB/OL]. https://underactuated.mit.edu/, 2026-11.",
    ]
    for r in refs:
        p = document.add_paragraph(r)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.first_line_indent = Cm(-0.74)
        p.paragraph_format.left_indent = Cm(0.74)
        for run in p.runs:
            run.font.size = Pt(9.5)
            set_cn_font(run, BODY_FONT)

    # ---------------- 附录 ----------------
    document.add_heading("附录 A　交付文件清单", level=1)
    table(document,
          ["路径", "内容", "说明"],
          [
              ["task03a/worlds/cart_pole.wbt", "Webots 世界文件", "小车、摆杆、双关节、传感器、相机视角"],
              ["task03a/controllers/cart_pole/cart_pole.py", "控制主程序", "PD / LQR 可切换，含扰动注入与 CSV 记录"],
              ["task03a/controllers/cart_pole/model.py", "建模与 LQR 求解", "A/B 推导、离散化、Riccati（纯标准库）"],
              ["task03a/scripts/", "工具脚本", "run_sim / plot / impulse / blockdiagram / animate / make_report"],
              ["task03a/data/", "实验数据", "全部仿真 CSV（阶跃、脉冲、参数摄动）"],
              ["task03a/docs/model.md", "建模与调参全记录", "开发过程中的原始记录，供报告溯源"],
              ["task03a/docs/report.pdf", "本报告（PDF）", "—"],
              ["task03a/docs/figs/", "插图", "框图与全部曲线图"],
          ],
          widths=[6.4, 4.0, 6.6], font_size=8.5)

    document.add_heading("附录 B　符号表", level=1)
    table(document,
          ["符号", "含义", "取值 / 单位"],
          [
              ["M", "小车质量", "0.50 kg"],
              ["m", "摆杆质量", "0.20 kg"],
              ["l", "支点到摆杆质心距离", "0.25 m"],
              ["L", "摆杆全长", "0.50 m"],
              ["I", "摆杆绕质心转动惯量", "mL²/12 = 4.17e-3 kg·m²"],
              ["x, dx/dt, d²x/dt²", "小车位置、速度、加速度", "m, m/s, m/s²"],
              ["θ, dθ/dt, d²θ/dt²", "摆杆角度、角速度、角加速度", "rad（0 为竖直向上）"],
              ["F", "小车推力（控制量）", "N，限幅 ±10 N"],
              ["Ts", "离散化周期（控制周期）", "1 ms"],
          ],
          widths=[3.4, 6.4, 6.6], font_size=8.5)
    para(document,
         "注：θ 的符号约定为“摆杆顶端偏向 −X 时 θ > 0”，推力 F > 0 使小车沿 +X 加速并增大 θ，"
         "该约定由第 3.4 节的四组标定实验实测确认。")


def collect_headings(document, mark=False):
    """收集 Heading 1/2 段落；mark=True 时在段尾插入 1pt 白色标记，供 PDF 回读页码。"""
    heads = []
    for p in document.paragraphs:
        name = p.style.name
        if name not in ("Heading 1", "Heading 2"):
            continue
        level = int(name[-1])
        heads.append([p.text, level])
        if mark:
            run = p.add_run(f"Zz{len(heads) - 1}zZ")
            run.font.size = Pt(1)
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            run.font.name = "Arial"
    return heads


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=os.path.join(DOCS, "report.docx"))
    ap.add_argument("--toc-json", default=None, help="静态目录 JSON：[[标题, 页码], ...]")
    ap.add_argument("--mark", action="store_true", help="插入页码测量标记")
    ap.add_argument("--dump-headings", default=None, help="把标题列表写到 JSON")
    args = ap.parse_args()
    global STATIC_TOC
    if args.toc_json:
        with open(args.toc_json, encoding="utf-8") as f:
            STATIC_TOC = json.load(f)

    document = Document()
    section = document.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.2)

    style_fonts(document)
    setup_page(document)
    build(document)
    heads = collect_headings(document, mark=args.mark)
    if args.dump_headings:
        with open(args.dump_headings, "w", encoding="utf-8") as f:
            json.dump(heads, f, ensure_ascii=False, indent=1)
    document.save(args.out)
    print(f"[docx] {args.out}  headings={len(heads)}")


if __name__ == "__main__":
    main()













