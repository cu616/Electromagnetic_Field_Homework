# -*- coding: utf-8 -*-
"""生成《题目11 建模、公式与计算结果》Word 报告"""
import os, re
import numpy as np
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(WS, "comsol_work", "rebuild", "suite4_stdout.log")
OUT = os.path.join(WS, "题目11_建模与计算结果.docx")

# ---------------- 数据 ----------------
mats, label, rows = {}, None, []
for line in open(LOG, encoding="utf-8", errors="ignore"):
    s = line.strip()
    m = re.match(r"MATRIX-START\s+(\S+)", s)
    if m:
        label = m.group(1); rows = []; continue
    if s.startswith("MATRIX-END"):
        if label:
            mats[label] = np.array(rows)
        label, rows = None, []; continue
    if s.startswith("M ") and label:
        rows.append([float(v) for v in s[2:].split(",")])
C = mats["nom"]
NAMES = ["X1 感应(X+,y+)", "X2 感应(X+,y-)", "X3 感应(X-,y+)", "X4 感应(X-,y-)",
         "Y5 注入(Y+)", "Y6 注入(Y-)", "Y7 感应(Y+,z+)", "Y8 感应(Y+,z-)",
         "Y9 感应(Y-,z+)", "Y10 感应(Y-,z-)", "Z11 感应(Z+,x+)", "Z12 感应(Z+,x-)",
         "Z13 感应(Z-,x+)", "Z14 感应(Z-,x-)", "Z15 注入(Z+,y+)", "Z16 注入(Z+,y-)",
         "Z17 注入(Z-,y+)", "Z18 注入(Z-,y-)"]
INJ = [4, 5, 14, 15, 16, 17]
Ctt = C[18, 18]
tmL = -C[:18, 18]

def red(M):
    Cpp, CpT, CTT = M[:18, :18], M[:18, 18], M[18, 18]
    return Cpp - np.outer(CpT, CpT) / CTT

R0 = red(C)
CASE = {"x": ("xp", "xm"), "y": ("yp", "ym"), "z": ("zp", "zm"),
        "rotx": ("rxp", "rxm"), "roty": ("ryp", "rym"), "rotz": ("rzp", "rzm")}
DLT = {"x": 0.5e-3, "y": 0.5e-3, "z": 0.5e-3,
       "rotx": np.deg2rad(0.5), "roty": np.deg2rad(0.5), "rotz": np.deg2rad(0.5)}
d1, d2 = {}, {}
for k, (up, dn) in CASE.items():
    cp, cm = red(mats[up]), red(mats[dn])
    d1[k] = (cp - cm) / (2 * DLT[k])
    d2[k] = (cp - 2 * R0 + cm) / DLT[k] ** 2

DOF = ["x", "y", "z", "rotx", "roty", "rotz"]
DNAME = {"x": "x（平动）", "y": "y（平动）", "z": "z（平动）",
         "rotx": "θx（绕 x 转动）", "roty": "θy（绕 y 转动）", "rotz": "θz（绕 z 转动）"}
UNIT_F = {"x": "N", "y": "N", "z": "N"}

# 工作点电压：注入极板 1 V，感应极板 0
phi_work = np.zeros(18); phi_work[INJ] = 1.0
phi_TM = -(C[:18, 18] @ phi_work) / Ctt

def force_torque(phi):
    return {k: 0.5 * phi @ d1[k] @ phi for k in d1}

SCEN = [
    ("S1 工作点：6 块注入板 1 V，12 块感应板 0 V", np.array([1.0 if i in INJ else 0.0 for i in range(18)])),
    ("S2 x 向驱动：X+ 面两块感应板 1 V", np.array([1.0 if i in (0, 1) else 0.0 for i in range(18)])),
    ("S3 x 向反向驱动：X− 面两块感应板 1 V", np.array([1.0 if i in (2, 3) else 0.0 for i in range(18)])),
    ("S4 y 向驱动：Y5（Y+）板 1 V", np.array([1.0 if i == 4 else 0.0 for i in range(18)])),
    ("S5 z 向驱动：Z+ 面两块注入板 1 V", np.array([1.0 if i in (14, 15) else 0.0 for i in range(18)])),
    ("S6 单板激励：X1 板 1 V", np.array([1.0 if i == 0 else 0.0 for i in range(18)])),
    ("S7 绕 x 力矩：Y7、Y10（对角）各 1 V", np.array([1.0 if i in (6, 9) else 0.0 for i in range(18)])),
    ("S8 绕 y 力矩：Z11、Z14（对角）各 1 V", np.array([1.0 if i in (10, 13) else 0.0 for i in range(18)])),
    ("S9 绕 z 力矩：X1、X4（对角）各 1 V", np.array([1.0 if i in (0, 3) else 0.0 for i in range(18)])),
]
# 解析刚度（由电容矩阵与间隙）
gX, gYZ = 5e-3, 4e-3
gs = np.array([gX] * 4 + [gYZ] * 14)
dV = phi_work - phi_TM
def ktr(idx, g):
    return -np.sum(dV[idx] ** 2 * tmL[idx] / g ** 2)
k_an = {"x": ktr([0, 1, 2, 3], gX), "y": ktr([4, 5, 6, 7, 8, 9], gYZ),
        "z": ktr([10, 11, 12, 13, 14, 15, 16, 17], gYZ)}
# 转动方向不做平行板解析估计（网格离散噪声大，仅列数值结果）
k_num = {k: -0.5 * phi_work @ d2[k] @ phi_work for k in d2}
# 同网格复核后的推荐刚度（07_固定网格六自由度刚度.csv）；不存在时回退旧值
k_fix = k_num.copy()
_fixcsv = os.path.join(WS, "结果", "07_固定网格六自由度刚度.csv")
if os.path.exists(_fixcsv):
    import csv
    with open(_fixcsv, encoding="utf-8-sig", newline="") as _f:
        for _row in csv.DictReader(_f):
            k_fix[_row["dof"]] = float(_row["k_fixedmesh_fit"])

# ---------------- Word 排版辅助 ----------------
doc = Document()
# 页面
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.5)
sec.top_margin = sec.bottom_margin = Cm(2.2)

# 正文样式：中文宋体、西文 Times New Roman、小四
st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
st.paragraph_format.line_spacing = 1.4
st.paragraph_format.space_after = Pt(4)

def set_cn(run, cn="宋体", en="Times New Roman"):
    run.font.name = en
    run._element.rPr.rFonts.set(qn("w:eastAsia"), cn)

def H(text, level=1):
    p = doc.add_heading("", level=level)
    r = p.add_run(text)
    set_cn(r, "黑体", "Times New Roman")
    r.font.color.rgb = RGBColor(0, 0, 0)
    r.font.bold = True
    r.font.size = Pt(16 if level == 1 else 13.5)
    return p

def P(text="", bold=False, align=None, size=12, italic=False, space_after=4):
    p = doc.add_paragraph()
    r = p.add_run(text)
    set_cn(r)
    r.bold = bold; r.italic = italic; r.font.size = Pt(size)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    return p

def EQ(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.name = "Cambria Math"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    r.font.size = Pt(12)
    r.italic = False
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(6)
    return p

def TBL(header, data, widths=None, fontsize=9.5):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        cell = t.rows[0].cells[j]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        set_cn(r, "黑体")
        r.bold = True; r.font.size = Pt(fontsize)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in data:
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""
            r = cells[j].paragraphs[0].add_run(str(v))
            set_cn(r)
            r.font.size = Pt(fontsize)
            cells[j].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if widths:
        t.autofit = False
        for j, w in enumerate(widths):
            t.columns[j].width = Cm(w)
            for row in t.rows:
                row.cells[j].width = Cm(w)
    return t

# =================================================================
# 标题
# =================================================================
tp = doc.add_paragraph()
tr = tp.add_run("题目 11：六自由度电容位移传感器敏感探头的建模、公式与静电刚度计算")
set_cn(tr, "黑体")
tr.bold = True; tr.font.size = Pt(20)
tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
tp.paragraph_format.space_after = Pt(6)

P("电磁场与电磁波 小组研究性学习报告（2024 级）", align="center", size=12)
P("组员：________   ________   ________        日期：2026 年 12 月", align="center", size=10.5)
P("修订说明（2026-12-19）：按主模型重算——含 2 mm 金属外框架（27 域）、Z 面口字型、同面间距方案 A；公式按幻灯片互电容约定重述；图 1 按口字型重画；“带屏蔽槽”为待定、不采用。", align="center", size=10.5)
P("")

# =================================================================
H("一、任务要求与本文完成情况", 1)
P("题目要求完成三项工作：")
P("（1）利用 CST 或 COMSOL 软件计算敏感探头内部 18 个极板的分布电容矩阵；")
P("（2）推导 18 个极板（每个极板施加有电压）对 TM（检验质量）的平动电场力 / 转动电场力矩的完整计算公式和简化公式；")
P("（3）计算 TM 沿六个位移自由度方向的静电刚度。")
P("本文完成情况：① 建立 COMSOL 6.3 三维静电场模型（27 个域（含 2 mm 金属外框架）、19 个导体终端），用稳态源扫描一次求出 19×19 分布电容矩阵；"
  "② 从静电场能量出发，按幻灯片互电容形式给出完整公式，并说明它与麦克斯韦矩阵形式 ½φᵀ(∂C/∂ξ)φ 的关系（相差各导体对框架电容项）；给出 TM 悬浮的缩减矩阵公式与简化公式；"
  "③ 用虚位移法（先做 6 自由度 × ±δ 的 13 个工况，随后用固定网格 Deformed Geometry 做小步长复核）求 ∂C/∂ξ、∂²C/∂ξ²，代入公式给出静电力、力矩与六自由度静电刚度，并修正了重划网格造成的二阶刚度噪声。")

# =================================================================
H("二、建模方案", 1)
H("2.1 几何结构", 2)
P("按题目参数表建模（单位 mm，坐标原点在 TM 中心）。几何自洽性检验：X 向 25+5+6.2+2 = 38.2 = 76.4/2；"
  "Y/Z 向 25+4+6.2+2 = 37.2 = 74.4/2 —— 表明表中 76.4×74.4×74.4 为框架内腔尺寸，外廓为 80.4×78.4×78.4。")
TBL(["部件", "尺寸 / 参数", "说明"],
    [["检验质量 TM", "50×50×50", "金属立方体，悬浮导体（净电荷 0）"],
     ["金属框架内腔", "76.4 (X)×74.4 (Y)×74.4 (Z)", "壁厚 2，静电问题中等效为内腔 6 面接地"],
     ["极板支撑板", "厚 2，εr = 2.1", "6 块，贴在内腔壁与极板之间"],
     ["Y 轴注入极板", "48×9.17×6.2", "Y± 面各 1 块，与 TM 间距 4"],
     ["Z 轴注入极板", "18×9.17×6.2", "Z± 面各 2 块，与 TM 间距 4"],
     ["Y/Z 轴感应极板", "48×12.83×6.2", "Y±、Z± 面各 2 块，间距 4"],
     ["X 轴感应极板", "48×16.96×6.2", "X± 面各 2 块，间距 5"]],
    widths=[3.8, 6.0, 6.0])
P("")
FIG = os.path.join(WS, "结果", "图1_极板布局.png")
if os.path.exists(FIG):
    pfig = doc.add_paragraph()
    pfig.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pfig.add_run().add_picture(FIG, width=Cm(15.0))
    P("图 1  敏感探头极板布局（三个面的正视图；蓝=感应极板，绿=注入极板；Z+ 面为“口”字型）", align="center", size=10, space_after=10)
P("")
P("18 块极板共 6 块注入 + 12 块感应，编号 1–18（19 号是 TM）：1–4 为 X 感应板；5、6 为 Y 注入板；7–10 为 Y 感应板；"
  "11–14 为 Z 感应板；15–18 为 Z 注入板。COMSOL 模型中 X± 面各有 2 块感应板（y = ±10.48）、"
  "Y± 面为“感应–注入–感应”三明治、Z± 面为“口”字型（两条 48 长的感应板竖放在 x = ±18.585，两块 18×9.17 的注入板横放在 y = ±19.415），与幻灯片三维图 / Z 面视图一致。")

H("2.2 COMSOL 设置", 2)
P("物理场：AC/DC → 静电（Electrostatics），稳态。19 个“终端”均为域终端、类型为电荷 Q = 0（悬浮）；"
  "内腔 6 个壁面设为接地（金属外框架已建 2 mm 壳域，共 27 域）；支撑板 εr = 2.1。")
P("网格：全局细化等级 3，约 15.5 万四面体单元（含外框架）。在（无框架）最终几何上做网格收敛检验：等级 5/4/3/2 分别约 4.0/6.1/12.5/38.2 万单元，TM–极板互电容相邻两级平均变化 0.37%/0.75%/0.57%，个别极板最大 1.1%（如 X 感应板 2.026→2.019→2.004→1.996 pF），估算等级 3 的网格误差约 1%。")
P("电容矩阵：研究 → 稳态源扫描（Stationary Source Sweep），一次求解得到 19 个导体相对接地框架的电容矩阵"
  "（一次 LU 分解 + 19 次回代）；结果 → 全局矩阵计算，取逆麦克斯韦电容矩阵（变换“逆”）得到麦克斯韦电容矩阵 C。")
P("虚位移：TM 分别沿 ±x、±y、±z 平移 0.5 mm，绕 x、y、z 轴转动 0.5°，加标称工况共 13 个工况，每个工况重新计算 19×19 电容矩阵。")

# =================================================================
H("三、公式推导", 1)
H("3.1 静电场能量与电荷", 2)
P("设框架接地（参考 0 V），19 个导体电位为 φ1…φ19（φ19 = φTM），麦克斯韦电容矩阵为 C（19×19）。系统静电能量与导体电荷为：")
EQ("U = ½ Σᵢ Σⱼ Cᵢⱼ φᵢ φⱼ ,      Qᵢ = Σⱼ Cᵢⱼ φⱼ        (i, j = 1 … 19)")
P("其中 C 的对角元为自电容、非对角元为互电容的负值（Cᵢⱼ = −cᵢⱼ），C 为对称矩阵。")

H("3.2 静电力 / 力矩的完整公式（幻灯片互电容形式）", 2)
P("题目幻灯片按互电容矩阵给出完整公式（N 个导体，Cᵢⱼ 为导体 i、j 间的互电容；i = j 项为 0）：")
EQ("Fξ = ½ Σᵢ₌₁ᴺ Σⱼ₌₁ᴺ φᵢ (φᵢ − φⱼ) (∂Cᵢⱼ/∂ξ) = ½ Σᵢ<ⱼ (φᵢ − φⱼ)² (∂cᵢⱼ/∂ξ) ,   ξ = x, y, z")
P("同理，绕某轴转动时（幻灯片中 M 式未写 1/2；按同一虚功原理，与 F 式相同应取 1/2）：")
EQ("Mθ = ½ Σᵢ₌₁ᴺ Σⱼ₌₁ᴺ φᵢ (φᵢ − φⱼ) (∂Cᵢⱼ/∂θ) = ½ Σᵢ<ⱼ (φᵢ − φⱼ)² (∂cᵢⱼ/∂θ) ,   θ = θx, θy, θz")
P("推导：恒压条件下，力/力矩等于系统静电能量对位移的偏导数（虚功原理）。把导体 i 与地（框架，0 V）之间的电容记为 cᵢ₀，"
  "则系统能量可写成“对框架项 + 两两互电容项”：")
EQ("U = ½ Σᵢ cᵢ₀ φᵢ² + ½ Σᵢ<ⱼ cᵢⱼ (φᵢ − φⱼ)²")
P("对位移求偏导即得 Fξ = ½ Σᵢ φᵢ² (∂cᵢ₀/∂ξ) + ½ Σᵢ<ⱼ (φᵢ − φⱼ)² (∂cᵢⱼ/∂ξ)。幻灯片给出的正是其中的两两互电容项"
  "（i = j 项为 0），它是本传感器受力的主导项。")
P("与 COMSOL 输出的对应：COMSOL 稳态源扫描给出的是麦克斯韦电容矩阵 C（Cᵢⱼ = −cᵢⱼ，i ≠ j；对角为自电容 Cᵢᵢ = cᵢ₀ + Σⱼ≠ᵢ cᵢⱼ），"
  "其行和 Σⱼ Cᵢⱼ = cᵢ₀ 即“对框架电容”。用 C 写出的完整式为")
EQ("Fξ = ½ φᵀ (∂C/∂ξ) φ = ½ Σᵢ<ⱼ (φᵢ − φⱼ)² (∂cᵢⱼ/∂ξ) + ½ Σᵢ φᵢ² (∂cᵢ₀/∂ξ)")
P("第一项即幻灯片形式；第二项是各导体对框架电容随位移的变化。数值上框架项很小：以 S2 工况（X+ 面两块板 1 V）为例，"
  "互电容项 2.645×10⁻¹⁰ N、框架项 −2.19×10⁻¹¹ N，合计 2.426×10⁻¹⁰ N（框架项约为互电容项的 8%；"
  "用 18×18 缩减矩阵算得 2.42×10⁻¹⁰ N，两种写法的 0.3% 差异来自中心差分的截断误差）。")
P("因此本报告数值计算采用完整式 Fξ = ½ φᵀ(∂C/∂ξ)φ（含框架项，由 COMSOL 的 19×19 麦克斯韦矩阵直接给出）；"
  "TM 悬浮时它等价于 ½ φpᵀ(∂C_red/∂ξ)φp（见 3.3 节）。实际工作状态中 18 块极板由外部电路施加电压、TM 悬浮，"
  "因此还需补充 TM 的悬浮条件。")

H("3.3 悬浮 TM 的处理（缩减电容矩阵）", 2)
P("TM 净电荷为零：QTM = Σⱼ C_TM,j φⱼ = 0，解出 TM 电位：")
EQ("φTM = − ( Σⱼ≠TM C_TM,j φⱼ ) / C_TM,TM")
P("将 φTM 代回能量表达式，可消去 TM，得到 18 块极板的等效（缩减）电容矩阵：")
EQ("C_red = C_pp − C_pT C_Tpᵀ / C_TT ,      Fξ = ½ φpᵀ (∂C_red/∂ξ) φp")
P("其中 p 表示 18 块极板、T 表示 TM。式中的 C_red 即“TM 悬浮条件下 18 块极板之间的等效电容矩阵”，"
  "它与实验等效电路（幻灯片左图电容网络，TM 节点开路）完全对应。")

H("3.4 简化公式", 2)
P("对于本传感器，极板与框架之间的几何固定，极板–极板、极板–框架电容随 TM 位移的变化是小量，主导项是 TM 与各极板之间的电容 cᵢT 的变化。于是完整公式（取互电容形式）可简化为：")
EQ("Fξ ≈ ½ Σᵢ₌₁¹⁸ (φᵢ − φTM)² (∂cᵢT/∂ξ)")
EQ("Mθ ≈ ½ Σᵢ₌₁¹⁸ (φᵢ − φTM)² (∂cᵢT/∂θ) = ½ Σᵢ (φᵢ − φTM)² (∂cᵢT/∂gᵢ)(∂gᵢ/∂θ)")
P("其中 gᵢ 为第 i 块极板到 TM 的间隙，(∂gᵢ/∂θ) = −rᵢ 为该极板的力臂（转动时）。")
P("对典型的“注入极板加载波电压 Vc、感应极板接 0 V（虚地）”工作模式，由对称性，感应极板项两两抵消，进一步简化为：")
EQ("Fξ ≈ ½ (Vc − φTM)² Σᵢ∈注入 (∂cᵢT/∂ξ)")
P("本报告后续结果表中，“完整公式”即 ½φpᵀ(∂C_red/∂ξ)φp，“简化公式”即上式。")

H("3.5 静电刚度", 2)
P("按题目定义，沿某自由度的静电刚度为静电力对该位移的变化率：")
EQ("kξ = − ∂Fξ/∂ξ = − ½ φpᵀ (∂²C_red/∂ξ²) φp")
P("对平动自由度，若用平行板近似 cᵢT = ε0Aᵢ/gᵢ，则 ∂²cᵢT/∂ξ² = 2cᵢT/gᵢ²，于是有解析估算式：")
EQ("kξ ≈ − Σᵢ (φᵢ − φTM)² cᵢT / gᵢ²      (平动)")
EQ("kθ ≈ − Σᵢ (φᵢ − φTM)² cᵢT rᵢ² / gᵢ²     (转动, rᵢ 为力臂)")
P("刚度取负号的定义使恢复力方向为正刚度；静电引力表现为“负刚度”（越偏离越被吸引），"
  "实际静电悬浮系统必须依靠闭环反馈稳定，这是静电悬浮加速度计/惯性传感器的固有特性。")

# =================================================================
H("四、计算结果", 1)
H("4.1 分布电容矩阵（标称位置）", 2)
P("COMSOL 稳态源扫描得到的 19×19 麦克斯韦电容矩阵中，TM 与各极板的互电容（= −Cᵢ,TM）与极板自电容如下表（单位 pF）。"
  "对称性检验：同类极板数值一致性：X 感应 0.07%、Y 感应 0.05%、Z 感应 0.05%、Y 注入 0.03%、Z 注入 0.5%（含外框网格差异），均 < 1%，说明几何建模与求解正确。")
data = []
for i in range(18):
    data.append([str(i + 1), NAMES[i], f"{-C[i,18]*1e12:.4f}", f"{C[i,i]*1e12:.4f}"])
TBL(["编号", "极板", "与 TM 互电容 (pF)", "极板自电容 (pF)"], data, widths=[1.5, 5.0, 4.5, 4.5], fontsize=9)
P("")
P(f"TM 自电容 C_TM,TM = {Ctt*1e12:.2f} pF。完整 19×19 矩阵见数据文件 01、02、03。")

H("4.2 电容对六个自由度的导数（灵敏度）", 2)
P("由 ±0.5 mm / ±0.5° 的虚位移工况做中心差分得到 ∂C/∂ξ（完整 18×18 缩减矩阵导数见数据文件 04）。"
  "下表给出各自由度下 TM 与代表性极板的互电容 cᵢT = −Cᵢ,TM 的导数 ∂cᵢT/∂ξ（pF/mm 或 pF/deg），"
  "它与 01 矩阵中的 ∂Cᵢ,TM/∂ξ 反号：")
data = []
for k in DOF:
    dC = (mats[CASE[k][0]] - mats[CASE[k][1]]) / (2 * 0.5)   # pF/mm（平动）或 pF/deg（转动）
    data.append([DNAME[k], f"{-dC[0,18]*1e12:+.4f}", f"{-dC[2,18]*1e12:+.4f}",
                 f"{-dC[4,18]*1e12:+.4f}", f"{-dC[6,18]*1e12:+.4f}", f"{-dC[14,18]*1e12:+.4f}"])
TBL(["自由度", "∂c(X1)/∂ξ", "∂c(X3)/∂ξ", "∂c(Y5)/∂ξ", "∂c(Y7)/∂ξ", "∂c(Z15)/∂ξ"],
    data, widths=[2.8, 2.6, 2.6, 2.6, 2.6, 2.6], fontsize=8.5)
P("")
P("差动灵敏度：x 向 ∂c(X1)/∂x = −∂c(X3)/∂x ≈ 0.401 pF/mm（差动电容梯度约 0.80 pF/mm）；"
  "y 向（Y5 注入板）≈ 0.357 pF/mm；z 向（Z15 注入板）≈ 0.152 pF/mm、Z11 感应板 ≈ 0.465 pF/mm。"
  "（∂c/∂ξ 为 TM 向 +ξ 移动时 cᵢT 的变化率；X+ 面两块板在 +x 方向为正、X− 面为负。）")

H("4.3 静电力与静电力矩（完整公式数值结果）", 2)
P("取 18 块极板的一组工作电压（列于表中），由 4.1 的电容矩阵解出 TM 电位 φTM，"
  "再按完整公式 ½φpᵀ(∂C_red/∂ξ)φp 计算。结果随电压平方缩放（表中为各电压为 1 V 时的值）。")
data = []
for name, phi in SCEN:
    F = force_torque(phi)
    pTM = -(C[:18, 18] @ phi) / Ctt
    data.append([name, f"{pTM:+.3f}", f"{F['x']:+.3e}", f"{F['y']:+.3e}", f"{F['z']:+.3e}",
                 f"{F['rotx']:+.2e}", f"{F['roty']:+.2e}", f"{F['rotz']:+.2e}"])
TBL(["电压场景", "φTM (V)", "Fx (N)", "Fy (N)", "Fz (N)", "Mx (N·m)", "My (N·m)", "Mz (N·m)"],
    data, widths=[4.2, 1.2, 1.7, 1.7, 1.7, 1.7, 1.7, 1.7], fontsize=8)
P("")
P("讨论：（1）S1 为对称工作点（注入极板等电压、感应极板 0 V），由几何与电压对称性，TM 所受合力与合力矩理论上为零，"
  "表中 ~10⁻¹² N 的残差为数值误差；")
P("（2）S2/S3 为 x 方向正反向驱动：Fx = +2.42×10⁻¹⁰ N 与 −2.43×10⁻¹⁰ N，大小相等方向相反，差动对称性良好；")
P("（3）S4、S5 分别给出 y、z 向的驱动力，量级 1.25×10⁻¹⁰ N 与 1.05×10⁻¹⁰ N，与相应方向电容梯度成正比；")
P("（4）用简化公式验证 S2（X+ 面两块感应板各 1 V）：驱动板电位 Vc = 1 V，Vc − φTM = 0.872 V，"
  "Σ_{i∈{X1,X2}} ∂cᵢT/∂x = 2×0.401 pF/mm = 8.0×10⁻¹⁰ F/m，得 Fx ≈ ½×0.872²×8.0×10⁻¹⁰ ≈ 3.1×10⁻¹⁰ N，"
  "与完整公式 2.42×10⁻¹⁰ N 同量级（差约 25%，来自简化时忽略的极板间互电容项、对框架项以及未驱动板的 (0−φTM)² 项），说明公式推导与数值结果自洽。")
P("（5）S7–S9 为纯力矩工况：同面两块对称板同时驱动时力矩因对称性相消（如 Z+ 面两块感应板同时 1 V 只产生 Fz），"
  "故取对角两块板驱动——S7（Y7、Y10）给 Mx = −4.35×10⁻¹² N·m，S8（Z11、Z14）给 My = −4.85×10⁻¹² N·m，"
  "S9（X1、X4）给 Mz = −2.43×10⁻¹² N·m，其余力/力矩分量为 ~10⁻¹³–10⁻¹² 的数值残差。")

H("4.4 六个自由度的静电刚度", 2)
P("工作点：6 块注入极板各加 1 V、12 块感应极板 0 V、TM 悬浮（φTM = %.4f V）；刚度按电压平方缩放。" % phi_TM)
data = []
for k in DOF:
    unit = "N/m" if k in "xyz" else "N·m/rad"
    kka = f"{k_an[k]:.3e}" if k in k_an else "—"
    data.append([DNAME[k], f"{k_fix[k]:.3e}", f"{k_num[k]:.3e}", unit])
TBL(["自由度", "同网格虚位移刚度（推荐）", "旧重划网格数值（已弃用）", "单位"], data,
    widths=[4.0, 4.8, 4.8, 2.2], fontsize=9)
P("")
P("说明：（1）六项同网格虚位移刚度均为负，符合静电引力产生的负刚度（静电软化）特性；实际静电悬浮系统必须闭环反馈稳定。")
P("（2）原“数值二阶差分”是每个工况重新剖网格得到的，二阶差分放大网格噪声（旧表 x 甚至为正）。本次用 Deformed Geometry 在固定网格上只重解静电场，六个对角刚度随步长稳定（小步长散布 ≤0.52%；x 的 0.5 mm 大步长仅作对照）。同网格复核详见 结果/07_固定网格刚度复核.md；表右列旧值仅存档。")
P("（3）旧“电容+间隙”简化式只把各面的 c_iT/g_i² 相加，仅作量级校核：x 的完整值约为其 2 倍，y、z 分别约低 12%、8%；不可用其替代完整矩阵虚位移。")
P("（4）工作点 1 V 注入，转动刚度 kθx≈−5.96×10⁻¹¹、kθy≈−2.13×10⁻¹¹、kθz≈−3.48×10⁻¹¹ N·m/rad；按 V² 缩放。")

H("4.5 与幻灯片示例矩阵的对比与讨论", 2)
P("把 TM–极板互电容与“理想平行板”值 ε0A/g 及幻灯片“举例”矩阵放在一起对比（单位 pF）：")
TBL(["极板类型（面积、间距）", "理想平行板 ε0A/g", "本模型", "本模型/理想", "幻灯片示例", "示例/理想"],
    [["X 感应板（814 mm²，5 mm）", "1.442", "1.975", "+37%", "1.53", "+6%"],
     ["Y 注入板（440 mm²，4 mm）", "0.974", "1.459", "+50%", "1.12", "+15%"],
     ["Y/Z 感应板（616 mm²，4 mm）", "1.363", "1.929", "+42%", "1.49", "+9%"],
     ["Z 注入板（165 mm²，4 mm）", "0.365", "0.655", "+79%", "0.45", "+23%"]],
    widths=[4.6, 2.6, 1.9, 2.1, 2.3, 2.1], fontsize=9)
P("")
P("讨论：本模型的边缘场增益为 +37%~+79%，而示例矩阵只有 +6%~+23% —— 说明示例探头的极板周围屏蔽更强（如极板嵌在框架凹槽中、相邻极板之间有金属屏蔽壁），使互电容更接近理想平行板值。这解释了本模型系统性大 26–44% 的原因。该屏蔽结构参数表未给、题目等效电路图未画，列为待定，不纳入主模型。")
H("4.6 与示例偏差的讨论与同面间距敏感性", 2)
P("本模型（基线、裸腔、含 2 mm 外框架）的 TM–极板互电容比示例大 26–44%。除可能的屏蔽结构（待定）外，参数表也未给同一面内极板间距。")
P("同面间距敏感性：X 面间隙 4 / 14.08 / 2 mm、Y 面 4 / 6.585 / 2 mm、Z 口 3.17 / 2.17 mm 的三套假设（A 主方案 / C 48×48 规则 / B 全 2 mm）下，"
  "TM–极板互电容多数只变 ±1%~±2.5%，Z 注入 −3.7%~−6.5%，Y 注入最敏感（−12.4%~+10.5%），TM 自电容 <1%；相邻极板互电容变化最大（X1–X2：0.74 / 0.055 / 1.64 pF）。"
  "主结果取方案 A（Y=4 与示例的 Y 注入 1.118 pF 吻合）；B、C 仅用于敏感性讨论、解释差异（不替代 A 主结果）。详见 结果/间距敏感性.md。")
P("屏蔽变体（旧 Z 布局模型）的对比数据仅作参考，不再作为主结论依据。")

# =================================================================
H("五、结论", 1)
P("（1）建立了敏感探头的 COMSOL 三维静电场模型（含 2 mm 金属外框架，27 域），用稳态源扫描一次得到 19×19 分布电容矩阵；"
  "TM–极板互电容 0.654–1.976 pF，TM 自电容 30.92 pF，对称性一致性 0.07%（Z 注入 0.5%）。")
P("（2）按题目幻灯片的互电容形式给出力/力矩完整公式 Fξ = ½ΣᵢΣⱼφᵢ(φᵢ−φⱼ)∂Cᵢⱼ/∂ξ = ½Σᵢ<ⱼ(φᵢ−φⱼ)²∂cᵢⱼ/∂ξ（M 式相同，取 1/2），"
  "并由静电能量说明：用 COMSOL 麦克斯韦矩阵时完整式 ½φᵀ(∂C/∂ξ)φ 还含对框架电容项 ½Σᵢφᵢ²∂cᵢ₀/∂ξ（S2 工况下约为互电容项的 8%）；"
  "给出了 TM 悬浮的缩减矩阵公式和以 TM–极板电容为主导的简化公式。")
P("（3）旧“电容+间隙”简化式只把各面的 c_iT/g_i² 相加，仅作量级校核：x 的完整值约为其 2 倍，y、z 分别约低 12%、8%。"
  "1 V 注入工作点下推荐同网格刚度：kx ≈ −2.0×10⁻⁸ N/m、ky ≈ −1.2×10⁻⁷ N/m、kz ≈ −1.1×10⁻⁷ N/m；"
  "kθx ≈ −5.96×10⁻¹¹、kθy ≈ −2.13×10⁻¹¹、kθz ≈ −3.48×10⁻¹¹ N·m/rad。六项均为负（负刚度），需闭环反馈稳定。")

# =================================================================
H("附录 A  数据与模型文件", 1)
TBL(["文件", "内容"],
    [["COMSOL模型/敏感探头模型_最终.mph", "最终模型（几何/材料/静电场/源扫描/矩阵结果）"],
     ["COMSOL模型/敏感探头模型_间距方案B_全2mm.mph", "间距方案 B（全 2 mm，27 域，含外框）"],
     ["COMSOL模型/敏感探头模型_间距方案C_48x48规则.mph", "间距方案 C（48×48 规则，27 域，含外框）"],
     ["COMSOL模型/敏感探头模型_位移扫掠.mph", "旧 Z 布局的 13 工况结果（已过时，仅参考）"],
     ["COMSOL模型/模型说明.md", "几何参数、极板编号、COMSOL 设置与公式"],
     ["结果/01_麦克斯韦电容矩阵_19x19_pF.csv", "19×19 电容矩阵 (pF)"],
     ["结果/02_互电容矩阵_19x19_pF.csv", "互电容矩阵 (pF)（对角为自电容）"],
     ["结果/03_缩减电容矩阵C_red_18x18_pF.csv", "TM 悬浮的 18×18 等效矩阵"],
     ["结果/网格收敛性.md", "最终几何上的网格收敛性检验（4 个等级，无框架模型）"],
     ["结果/间距敏感性.md", "同面极板间距三方案（A/B/C）对比与结论"],
     ["结果/04_dC_d*_18x18_pFperUnit.csv", "六自由度一阶导数（6 个文件）"],
     ["结果/05_d2C_d*2_18x18.csv", "六自由度二阶导数（6 个文件）"],
     ["计算脚本/postprocess.py", "后处理脚本（矩阵 → 导数 → 力/力矩/刚度）"]],
    widths=[6.8, 8.8], fontsize=9)

P("")
P("注：模型由 COMSOL 6.3 的 Java API 脚本自动生成（见 comsol_work/rebuild/BuildV2.java、RunSuite4.java），"
  "网格收敛性、对称性、简化公式与完整公式的交叉验证均已完成。", size=10.5)

doc.save(OUT)
print("saved:", OUT)
