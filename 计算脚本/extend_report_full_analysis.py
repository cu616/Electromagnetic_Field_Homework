# -*- coding: utf-8 -*-
"""给已有的《题目11_建模与计算结果.docx》追加详细假设、PPT对齐、误差分析章节。
可重复执行：若检测到 4.7 节已存在则直接退出。
生成基础报告仍用 make_report_docx.py；本脚本在其后补上完整分析。"""
from pathlib import Path
import csv, shutil
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'结果'
DOC=ROOT/'题目11_建模与计算结果.docx'

def readcsv(name):
    with open(OUT/name, encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))

def shade(cell, hexfill):
    pr=cell._tc.get_or_add_tcPr(); e=OxmlElement('w:shd'); e.set(qn('w:fill'), hexfill); pr.append(e)

def main():
    doc=Document(DOC)
    if any(p.text.strip().startswith('4.7 题目约束') for p in doc.paragraphs):
        print('already extended; skip'); return
    anchor=next(p for p in doc.paragraphs if p.text.strip()=='五、结论')
    app=next(p for p in doc.paragraphs if p.text.strip().startswith('附录 A'))
    def P(text=''):
        p=doc.add_paragraph(text); anchor._p.addprevious(p._p); return p
    def H(text, level=2):
        p=doc.add_paragraph(text, style=f'Heading {level}'); anchor._p.addprevious(p._p); return p
    def T(headers, rows, widths=None, fs=8.5):
        t=doc.add_table(rows=1+len(rows), cols=len(headers)); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
        if widths:
            t.autofit=False
            for r in t.rows:
                for i,w in enumerate(widths): r.cells[i].width=Cm(w)
        for i,h in enumerate(headers):
            c=t.rows[0].cells[i]; c.text=str(h); shade(c,'DCEAF3')
        for ri,row in enumerate(rows):
            for ci,v in enumerate(row): t.rows[ri+1].cells[ci].text=str(v)
        for r in t.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    for run in p.runs:
                        run.font.size=Pt(fs); run.font.name='Times New Roman'; run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体')
        anchor._p.addprevious(t._tbl)
        P('')
        return t
    # 4.7
    H('4.7 题目约束、缺失条件与假设的完整清单',2)
    P('§2.1 中列出的 TM、极板尺寸、板厚 6.2 mm、与 TM 的间隙（X 向 5 mm，其余 4 mm）、支撑板厚度 2 mm 和 εr=2.1、框架尺寸与壁厚都来自题目参数表；几何自洽性检验（25+5+6.2+2=76.4/2，25+4+6.2+2=74.4/2）说明表中的 76.4×74.4×74.4 只能是内腔尺寸，外廓为 80.4×78.4×78.4。这些是确定性数据或由尺寸链基本唯一确定的量。')
    P('题目未说明的几何、边界与工作条件，我们采用的假设及其影响汇总如下。未被量化的项不能当成“已证明无关”。')
    T(['未明项','本模型的假设 / 判定','对求解目标的影响'], [
      ['同面内极板间距与中心位置','参数表未给。由三维图与尺寸链反推方案 A：X 4、Y 4、Z 口 3.17 mm（Z 口贴到 48 长外缘 y=±24）；另建 B（全 2 mm）与 C（48×48 规则）作敏感性。','TM–极板互电容多数变化 ±1%–2.5%，Y 注入最大约 −12.4%~+10.5%；相邻极板互电容可变化约 30 倍。固定网格补算：B−A 对六项刚度影响 +3.6%~+16.0%，C−A 为 −6.0%~+10.9%，但六项仍均为负。详见 4.7.1。'],
      ['是否带屏蔽槽 / 格栅','题目未提，主结果采用裸腔（按参数表直接建模）；旧 Z 布局的屏蔽变体只作偏差说明、不进入主结果。','这是与示例偏差的可能主因（旧变体曾把 TM–极板互电容偏差从约 +26%~+44% 缩到约 ±5%），数值影响大；但变体是旧布局、未按新几何重算，仅能说明量级。'],
      ['支撑板范围 / 形状','题目只给厚度 2 mm 与 εr=2.1；假设 6 块 50×50×2 mm 板贴六个内壁、位于极板背后。','会影响边缘场、极板自电容和部分互电容；本轮未做定量敏感性，属首要待确认项。不能宣称结果对它不敏感。'],
      ['外框架尺寸是内腔还是外廓','按尺寸链判定为内腔；外廓 = 80.4×78.4×78.4。','若把它当外廓再扣 2 mm，支撑板高度无处安放；因此几乎唯一，不属于可自由取舍的假设。'],
      ['外框架的电边界','内腔六面壁接地（0 V），并建成 2 mm 金属壳域；壳内 E=0。','它定义了 19×19 麦克斯韦矩阵的参考地；壳域 vs 仅接地边界差 <0.4%（网格差异）。没有明确写接地是题目的一处省略。'],
      ['TM 的电学状态','设为悬浮导体、净电荷 Q=0；用 Schur 消元得到 C_red。','决定悬浮电位 φTM 与缩减矩阵的写法；若改成接地等边界，力/刚度数值会改变。是本模型的核心电边界选择。'],
      ['施加电压的工作点','6 块注入极板各 1 V、12 块感应极板 0 V；力/刚度按 V² 缩放。','题目只说“每个极板上施加有电压”，未给实际值。改变电压组合会改变各向力和刚度；固定几何下数值随 V² 缩放。'],
      ['材料与几何理想化','空气 εr=1；理想导体；极板为理想直角长方体，未建倒角、公差、接触电阻、温度漂移。','在该课程题的精度下作为标准理想化处理；对边缘场有小的未定量影响，尚未纳入误差预算。'],
      ['示例“电容矩阵（举例）”','仅作量级参照，不当成逐项验收基准。放大照片后发现其电极标签疑似 17 极板+TM，与题干的 18 极板矛盾。','若它确实为 17 极板示例，就不能用来验证本 18 极板模型；这是题目材料内部的冲突，需向老师确认。详见 4.8。']
    ],widths=[2.6,7.2,6.4],fs=8.3)
    H('4.7.1 同面间距假设对刚度的定量影响（补充）',3)
    P('此前只对 A/B/C 三套模型比较了电容矩阵。为了直接看“缺失的同面间距会怎样改变最终求解目标”，本轮对 B、C 模型也各补了一组固定网格 Deformed Geometry 小步长中心差分：零变形基线 + 六个自由度各 ±0.0625 mm（转动 ±0.125°），与 A 在相同振幅下比较；不再重建几何、不重划网格。B/C 的零变形 TM 自电容分别在 30.637 / 30.780 pF，与已记录的 B/C 名义矩阵一致。')
    abc=readcsv('10_间距假设对刚度影响_A_B_C.csv')
    T(['自由度','A 主方案','B 全 2 mm','C 48×48','B−A','C−A'], [[r['dof'],f"{float(r['A_main']):.3e}",f"{float(r['B_all2mm']):.3e}",f"{float(r['C_48x48']):.3e}",f"{float(r['B_vs_A_pct']):+.1f}%",f"{float(r['C_vs_A_pct']):+.1f}%"] for r in abc], widths=[1.2,2.4,2.4,2.4,2.2,2.2], fs=8.6)
    P('结论：同面间距会明显改变具体刚度（B 对 A 的影响幅度 +3.6%~+16.0%，C 对 A 为 −6.0%~+10.9%，最敏感为 x 与 θy）；六项仍全部为负，故“负刚度”的定性结论稳健，但 A 的具体数值不能被说成与同面间距无关。该 +/− 范围来自单一步长（0.0625 mm / 0.125°）对比，未对 B/C 做多步长收敛，不能当成严格置信区间。原始 B/C 矩阵见 结果/10_间距假设刚度复核_BC原始矩阵.npz。')
    # 4.8
    H('4.8 与 PPT 电容矩阵（举例）的对齐：发现一处电极数分歧',2)
    P('把原始幻灯片照片放大后逐行核对“表 敏感探头电容矩阵（举例）”：可辨的列 / 行标签为 前注、后注、下注、上注1、上注2、前感2、后感2、前感1、后感1、下感1、上感1、下感2、上感2、左感2、右感2、左感1、右感1、TM。按名称分为约 5 个“注”类 + 12 个“感”类极板 + TM，即约 17 块极板、18 个导体。而题干文字写“18 个极板”，参数表 + 三维图给出的是 6 注入 + 12 感应 + TM，19 个导体、19×19 矩阵。两者的导体数、命名与位置分组均不同。')
    T(['对照口径','本题文字 + 参数表 + 三维图','PPT“举例”矩阵（照片可辨）'], [['极板数','18：6 块注入 + 12 块感应','约 17：5 个“注”类 + 12 个“感”类'],['导体总数','19：18 极板 + TM','约 18：17 极板 + TM'],['矩阵阶数','19×19','照片似乎为 18×18'],['命名方式','X1–X18，X/Y/Z 方位 + 注入/感应','前/后/下/上注；前/后感、上/下/左/右感；TM']], widths=[2.2,5.4,7.0], fs=8.6)
    P('需谨慎：照片有屏幕纹理和模糊，以上“17 块”是按可辨标签的高分辨率人工转录，提交前应以原始 PPT/老师原话再确认；但“前/后/上/下/左/右”的命名与本题 X/Y/Z 命名不一致是清楚的。且表格标题明确写了“举例”，不是老师给出的标准答案。')
    P('量级对照：按此前 OCR 转录的五类均值，主模型 A 的 TM–极板互电容比示例组均值高 +26%~+44%（X 感应约+29%、Y 注入+30%、Y 感应+32%、Z 感应+26%、Z 注入+44%）；宏观排序（注入较小、感应较大）相近，但示例的极板数不同，这种“分类均值”只能作量级讨论，不能当逐项校验。自电容分布也不同：照片可辨示例对角元约 8.10–30.92 pF，而本模型极板自电容为 2.51–7.99 pF、TM 自电容 30.918 pF。此前记录把示例对角元范围写成 8.09–24.05 pF，是 OCR 漏读了约 30.92 pF 的多行，应以高分辨率照片为准。')
    P('建模正确性判断：对题干文字和参数表，本模型自洽且通过数值检查（C 对称性 3.2×10⁻⁵ pF、最小特征值 2.266 pF、固定网格零变形差 4.33×10⁻⁵ pF、刚度小步长散布 ≤0.52%），在“18 极板（6+12）+ 悬浮 TM”的口径下建模是正确的。对 PPT“举例”矩阵，不能据此判本模型算错，因为示例疑似来自不同电极数/不同命名的结构；也不能声称已逐项吻合。若老师确认示例才是验收标准，则需先补齐该示例的 17 电极结构尺寸，不能用当前 18 极板几何复现。处理建议：报告注明“举例矩阵仅作量级参照”，不为了靠近它而调参；请老师确认题干 18 极板与示例 17 极板哪个为准。详见 结果/09_PPT示例矩阵对齐记录.md。')
    # 4.9
    H('4.9 理论—仿真对比、合理近似与误差范围',2)
    P('完整式：Fξ=½ φᵀ(∂C/∂ξ)φ，kξ=−½ φᵀ(∂²C/∂ξ²)φ（悬浮 TM 用 C_red）。以下计算均用固定网格小步长的完整 19×19 导数与 1 V 注入工作点；简化式用“只保留 TM–极板互电容项”或“平行板 c_iT/g_i²”的版本。')
    P('（1）刚度：完整 C_red 虚位移 vs 旧平行板近似（数值来自 08_理论近似与误差分析.md）。')
    t08=readcsv('08_刚度近似与分项.csv')
    T(['自由度','完整值（1 V 注入）','旧平行板近似','近似/完整幅值比','以完整值为基准的误差','小步长散布'], [[r['dof'],f"{float(r['k_fixedmesh_fit']):.3e}",('—' if not r['k_simple_analytic'] else f"{float(r['k_simple_analytic']):.3e}"),('—' if not r['k_simple_analytic'] else f"{float(r['k_simple_analytic'])/float(r['k_fixedmesh_fit']):.3f}"),('—' if not r['simple_vs_fit_pct'] else (f"{float(r['simple_vs_fit_pct']):+.1f}%")),r['spread_pct']+'%'] for r in t08], widths=[1.1,2.6,2.3,2.2,2.5,1.7], fs=8.4)
    P('x 的平行板近似幅值只有完整值的 0.503 倍（低估约 50%）；y、z 分别高估约 13.6%、9.3%。原因是该式把每个面的 c_iT/g_i² 直接相加，漏掉了其他极板间互电容项、对框架项以及 TM 电位随位移的变化；x 向的偏差最大，因为它只有四块感应板、没有 x 面注入板，Y/Z 注入极板经边缘场对 x 向刚度有显著贡献。')
    P('（2）刚度二次型的“对角/交叉项”分解（注入端口基底）：在 1 V 注入工作点下把 6 个注入端口的矩阵元拆开，得到对角项占比：x 59.0%、y 116.2%、z 122.3%、θx 117.4%、θy 94.7%、θz 114.2%；对应交叉项占比分别为 41.0%、−16.2%、−22.3%、−17.4%、5.3%、−14.2%。两者之和为完整值，说明“只取对角项”也不够，需保留完整二次型。')
    P('（3）静电力：完整公式 vs 只保留 TM–极板项的简化式（S2–S9）：')
    f08=readcsv('08_力公式场景对比.csv')
    T(['场景','方向','完整值','简化式（18板全加）','相对误差'], [[r['scenario'],r['dof'],f"{float(r['full_force_or_moment']):.3e}",f"{float(r['simple_all18']):.3e}",f"{float(r['rel_all_pct']):+.1f}%"] for r in f08], widths=[1.2,1.3,2.5,2.7,2.0], fs=8.6)
    P('简化力公式对所有 S2–S9 均给出正确符号和数量级，但幅值高估约 8.9%–33.6%。因此它适合作为手算检查、数量级判断和推导验证，不适合作为最终定量结果；定量应使用完整矩阵公式。')
    P('（4）误差预算：固定网格推荐拟合与最小步长中心差的相对差 ≤0.186%；小步长内散布 ≤0.52%；网格等级 3 的离散误差约 1%（26 域无框架模型 4 级收敛；外框实体与无框架差 <0.4%）；零变形矩阵与已提交 01 矩阵最大差 4.33×10⁻⁵ pF；原始 C 的对称性偏差约 3.2×10⁻⁵ pF（相对 ~1e-6）。在模型 A 固定几何、1 V 工作点下，数值误差粗略预算约 1%–2% 量级。')
    P('（5）与模型形式假设相比：同面间距假设可使刚度改变约 6%–16%（见 4.7.1，已超过数值误差）；屏蔽结构在旧变体上可改变 TM–极板互电容约 20%–40%（旧布局，仅量级）；支撑板形状的影响尚未定量，可能也是 >10% 量级的待确认项。故“数值误差 1–2%”只适用于固定 A 几何；不能把它当作对所有缺失条件都成立的总误差。')
    P('（6）推荐：定量结果用完整式 ½φᵀ(∂C/∂ξ)φ（或 C_red 等价式）和固定网格虚位移；简化 TM–极板式用于手算检查（误差约 9%–34% 的力、至多 50% 的 x 刚度）；旧 c/g² 平行板式只做最低量级的估算。对较大位移，线性刚度本身需替换为完整 C(ξ) 曲线并做非线性反演。')
    # 4.10
    H('4.10 同类研究与工程背景对照',2)
    P("（1）LISA Pathfinder：46 mm 立方检验质量、约 4 mm 间隙、18 个电极（6 个注入 + 12 个感应；6 对差分感应），通过 6 路电容桥组合得到 3 平动 + 3 转动。ESA 及 LISA 官方资料：sci.esa.int/web/lisa-pathfinder/-/43744-latest-lisa-pathfinder-hardware-is-a-little-gem；lisa-mission.org 的 “Capacitive sensors and actuators”。")
    P('（2）Brandt & Fichter (2009, J. Phys.: Conf. Ser. 154 012008)：对 LISA Pathfinder 惯性传感器做 6DoF 静电力与力矩有限元分析，并提取 TM、18 个电极与外壳间的电容；发现有限元值与理想平行板模型有显著差异。这支持本报告用完整 FE 电容矩阵，而不是只用 c=εA/g。DOI:10.1088/1742-6596/154/1/012008。')
    P('（3）Lan 等 (2024, IEEE Sensors Journal 24(8) 12514–12527)：在 COMSOL 中建敏感探头模型、提取电容矩阵，得到各自由度位移—差分电容曲线与等效电路，并优化电极尺寸/注入与感应效率。方法与本报告“C 矩阵→虚位移→灵敏度”的流程一致。DOI:10.1109/JSEN.2024.3368211。')
    P('（4）Yang 等 (2025, IEEE Sensors Journal 25(17) 32831–32850)：用静电场能量法提取全部电容，构建不定导纳矩阵与集总电路，分析多自由度位移耦合、零偏和场路耦合；说明六自由度传感器除了电容矩阵还必须考虑通道耦合。DOI:10.1109/JSEN.2025.3591927。')
    P('（5）Tan 等 (2025, Measurement 256 118288)：普通电容差分式在多轴全量程下可能非线性/串扰大；其逆电容差分式在所研究结构上把最大非线性 50.02% 降到 0.29%、串扰 603.2%FS 降到 8.78%FS。提醒我们：本报告的六路线性串扰仅在小位移、1 V 注入下有效，大行程要用完整 C(ξ) 和非线性解耦。DOI:10.1016/j.measurement.2025.118288。')
    P('（6）相关专利 US12442847B2（同族 CN117540679B）：通过 N(N+1)/2 组电荷激励和静电场能量提取完整电容矩阵，再以不定导纳矩阵和电路分析耦合。它是“电容矩阵提取 + 多自由度耦合”的直接参考；本模型的 N=19，理论上可用 190 组独立激励核对，稳态源扫描自动完成了等价工作。')
    P('对照结论：我们的方法路线（多导体静电场→完整 C 矩阵→悬浮 TM 的 Schur 消元→虚功/虚位移→六自由度刚度）与同类研究一致；不足是尚未进行实际读出电路/噪声/校准与大量程非线性分析。可借鉴的方向是：①用场—路耦合和差分通道做六自由度读出；②用逆电容差分或标定矩阵改善大行程；③把电极尺寸与间隙作为设计变量做灵敏度/优化。',)
    # additional conclusion paragraphs before appendix
    p4=doc.add_paragraph('（4）补充完成了假设敏感性、理论—仿真对照与误差分析：在固定 A 几何、1 V 注入下，数值误差预算约 1%–2%；旧平行板近似不能作最终刚度（x 误差约 50%），简化 TM–极板力公式对 S2–S9 高估约 8.9%–33.6%。同面间距 B/C 对刚度可影响约 6%–16%，六项仍全为负。')
    app._p.addprevious(p4._p)
    p5=doc.add_paragraph('（5）PPT“举例”矩阵可辨约 17 块电极 + TM，与题干的 18 极板结构不一致；因此在当前证据下它只能作量级参考，不能用来判本模型算错，也不能声称逐项吻合。需向老师确认示例与题干的电极数口径；若示例为准，须补其结构尺寸后重建。')
    app._p.addprevious(p5._p)
    # references at end
    doc.add_heading('参考文献与依据', level=1)
    refs=[
      'ESA Science & Technology. Latest LISA Pathfinder hardware is a little gem. https://sci.esa.int/web/lisa-pathfinder/-/43744-latest-lisa-pathfinder-hardware-is-a-little-gem',
      'LISA mission. Capacitive sensors and actuators. http://lisa-mission.org/articles/lisa-pathfinder/lpf-technology/ltp-lisa-technology-package/gravitational-reference-system-1/',
      'Brandt N., Fichter W. Revised electrostatic model of the LISA Pathfinder inertial sensor. J. Phys.: Conf. Ser. 154 (2009) 012008. DOI:10.1088/1742-6596/154/1/012008',
      'Lan J., Gui L., Lang L., et al. High-Precision Capacitive Displacement Sensor for Gravitational Wave Detection: Sensitive Probe Modeling, Analysis, and Optimization. IEEE Sensors Journal 24(8) (2024) 12514–12527. DOI:10.1109/JSEN.2024.3368211',
      'Yang H., Ma H., Zhang H., et al. Analysis, Measurement, and Optimization for Displacement Degree-of-Freedom Coupling of Inertial Reference Sensor Applying to Spaceborne Gravitational Wave Detection. IEEE Sensors Journal 25(17) (2025) 32831–32850. DOI:10.1109/JSEN.2025.3591927',
      'Tan R., Zhao L., Xia Y., et al. High linearity and low crosstalk decoupling equation for a capacitive six degrees of freedom motion sensor. Measurement 256 (2025) 118288. DOI:10.1016/j.measurement.2025.118288',
      '美国专利 US12442847B2 / 同族 CN117540679B：Method for Parameter Extraction of Sensitive Probe and Degree-of-Freedom Coupling Calculation of Capacitive Displacement Sensor. https://patents.google.com/patent/US12442847B2/en',
      'Wang C., Bai Y., Hu M., et al. Development and experimental investigation of a high-precision capacitive displacement transducer of the inertial sensor for TianQin. Class. Quantum Grav. 40 (2023) 205010. DOI:10.1088/1361-6382/acf8a8',
      '本项目数据：结果/07_固定网格刚度复核.md；08_理论近似与误差分析.md；09_PPT示例矩阵对齐记录.md；10_间距假设对刚度影响.md。'
    ]
    for i,r in enumerate(refs,1): doc.add_paragraph(f'[{i}] {r}')
    for q in doc.paragraphs:
        t=q.text.strip()
        if t.startswith('把 TM–极板互电容'):
            q.add_run('（注：4.8 节放大复核发现示例可辨电极数与题干 18 极板不一致，以下分组均值仅作量级参考，不作严格验证。）')
        elif t.startswith('同面间距敏感性：'):
            q.add_run('（注：按 4.8 节，示例矩阵疑似 17 极板；此处的“与示例吻合”仅作弱参考，主方案仍依据参数表与尺寸链。）')
        elif t.startswith('讨论：本模型的边缘场增益'):
            q.add_run('以上解释基于旧转录分组，仅作量级讨论；对齐分歧见 4.8。')
    doc.save(DOC)
    print('extended report saved:',DOC)

if __name__=='__main__': main()