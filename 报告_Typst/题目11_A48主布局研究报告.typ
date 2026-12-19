#set document(
  title: "六自由度电容位移传感器敏感探头的静电场建模、公式推导与静电刚度分析",
  author: ("电磁场与电磁波课程研究小组（2024级）",),
  date: datetime(year: 2026, month: 12, day: 19),
)

#let mainblue = rgb("#17365d")
#let midblue = rgb("#2e6da4")
#let lightblue = rgb("#eef5fb")
#let linegray = rgb("#8fa3b8")

#set page(
  paper: "a4",
  margin: (x: 2.3cm, y: 2.2cm),
  header: context {
    if counter(page).get().first() >= 1 {
      align(center, text(size: 8.5pt, fill: rgb("#4a5568"), font: ("Times New Roman", "SimSun"))[
        六自由度电容位移传感器敏感探头的静电场建模、公式推导与静电刚度分析
      ])
      v(-0.65em)
      line(length: 100%, stroke: 0.4pt + linegray)
    }
  },
  footer: context {
    if counter(page).get().first() >= 1 {
      align(center, text(size: 9pt, font: "Times New Roman")[— #counter(page).display("1") —])
    }
  },
)

#set text(font: ("Times New Roman", "SimSun"), size: 10.5pt, lang: "zh", region: "cn")
#show strong: set text(font: ("Times New Roman", "SimHei"), weight: "bold")
#show raw: set text(font: ("Consolas", "SimSun"), size: 8.8pt)
#set par(justify: true, leading: 0.88em, spacing: 0.62em, first-line-indent: (amount: 2em, all: true))
#set heading(numbering: "1.1")
#show heading.where(level: 1): it => {
  set text(font: "SimHei", size: 13.5pt, fill: mainblue, weight: "bold")
  set par(first-line-indent: 0pt)
  block(above: 1.15em, below: 0.55em, sticky: true, it)
}
#show heading.where(level: 2): it => {
  set text(font: "SimHei", size: 11.5pt, fill: mainblue, weight: "bold")
  set par(first-line-indent: 0pt)
  block(above: 0.9em, below: 0.4em, sticky: true, it)
}
#show heading.where(level: 3): it => {
  set text(font: "SimHei", size: 10.5pt, fill: mainblue)
  set par(first-line-indent: 0pt)
  block(above: 0.7em, below: 0.3em, sticky: true, it)
}

// 规范中文学术论文图表样式：表题在上、图题在下，规范三线表（无竖线）
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.where(kind: table): set figure(supplement: [表])
#show figure.where(kind: image): set figure(supplement: [图])
#show figure.caption: it => {
  set text(size: 9.2pt, font: ("Times New Roman", "SimHei"))
  set par(first-line-indent: 0pt, leading: 0.75em)
  it
}
#show figure: set block(above: 0.75em, below: 0.75em)

#set math.equation(numbering: "(1)", supplement: [式])
#set list(indent: 1.2em, body-indent: 0.5em, spacing: 0.45em)
#set enum(indent: 1.2em, body-indent: 0.5em, spacing: 0.45em)

// 标准三线表辅助函数
#let threelinetable(columns: auto, align: auto, header, ..rows) = {
  set text(size: 8.6pt)
  set par(first-line-indent: 0pt, leading: 0.72em)
  table(
    columns: columns,
    align: align,
    stroke: none,
    inset: (x: 4.5pt, y: 3.6pt),
    table.hline(stroke: 1.15pt + mainblue),
    table.header(..header),
    table.hline(stroke: 0.55pt + mainblue),
    ..rows,
    table.hline(stroke: 1.15pt + mainblue),
  )
}

#let rcite(s) = super(text(font: "Times New Roman", "[" + s + "]"))

#let notebox(body) = block(
  width: 100%,
  fill: lightblue,
  stroke: (left: 2.2pt + midblue, rest: 0.4pt + rgb("#c5d7e8")),
  inset: (x: 10pt, y: 8pt),
  radius: 1.5pt,
  {
    set par(first-line-indent: 0pt, leading: 0.82em, spacing: 0.45em)
    body
  },
)

// ===================== 封面 =====================
#page(header: none, footer: none, margin: 2.4cm)[
  #set par(first-line-indent: 0pt)
  #v(3.4cm)
  #align(center, text(size: 21pt, font: "SimHei", weight: "bold", fill: mainblue)[
    六自由度电容位移传感器敏感探头的\
    静电场建模、公式推导与静电刚度分析
  ])
  #v(0.75cm)
  #align(center, text(size: 13pt, fill: midblue, font: "SimHei")[《电磁场与电磁波》课程研究性学习报告（题目 11）])
  #v(0.45cm)
  #align(center, text(size: 10.5pt)[2024 级本科生课程研究小组])
  #v(1.5cm)
  #line(length: 56%, stroke: 0.7pt + linegray)
  #v(0.85cm)
  #align(center, text(size: 10.5pt, fill: rgb("#334155"))[
    基于 COMSOL 6.3 三维静电场有限元仿真、虚位移法与麦克斯韦应力张量法\
    对标 LISA / 天琴空间引力波惯性传感器静电力学模型
  ])
  #v(2.8cm)
  #align(center, text(size: 10.5pt)[2026 年 12 月])
]

// ===================== 摘要与目录 =====================
#counter(page).update(0)
#page(header: none, footer: none)[
  #heading(level: 1, numbering: none, outlined: false)[摘　要]

  六自由度电容位移传感器是 LISA Pathfinder、天琴等空间引力波探测任务中惯性传感器的核心敏感部件。其基本原理是将一块 50 mm 立方体金属检验质量（Test Mass，简称 TM）非接触悬浮于接地金属外壳空腔中，四周对称布置 18 块电极板（6 块注入极板与 12 块感应极板），通过分布电容变化实现六自由度微小位移检测，同时极板电压会对 TM 产生静电引力与静电刚度。针对题目原始参数未完全限定同面极板间距、极板缝隙保护环等细节的特点，本文在极板中心对称的前提下选定规整的 A48 主布局开展核心三维静电场建模与定量分析，并将理论公式与计算结果与 LISA 经典静电模型对齐，同时对未指明约束条件进行了“理论分析 + 仿真验证”的专题探索。

  基于 COMSOL 6.3 建立包含 2 mm 接地外框架、6 块 $epsilon_r = 2.1$ 介质支撑板、18 块极板与悬浮 TM 的 27 域三维模型（空气域加密至 349,355 单元，求解容差 `1e-10`），通过稳态源扫描求得严格对称正定的 19×19 麦克斯韦电容矩阵（对称误差 $3.34 times 10^(-11)$ pF，最小特征值 3.530 pF，TM 总自电容 30.800 pF）。从静电场能量出发，利用虚位移法与 Schur 消元推导了完整静电力/力矩公式、悬浮 TM 严格静电刚度公式（明确电位随动正刚度修正项 $+C_(T T)(partial phi_T \/ partial xi)^2$）及稀疏激励下零误差的精确稀疏力公式 $F_("sparse,exact")$；对照 LISA 修正平行板解析模型，提取了电容边缘增强因子 $eta_C = 1.37$–$1.68$ 与三维刚度修正因子 $eta_k = 0.69$–$1.06$。采用平滑固定网格虚位移法与独立麦克斯韦应力张量法（最高 821,943 单元）交叉验证，证实六个自由度静电刚度全为负值：在 1 V 标称注入（$phi_("TM") = +0.1735$ V）下，平动刚度 $k_x = -7.996 times 10^(-9)$、$k_y = -1.058 times 10^(-7)$、$k_z = -8.677 times 10^(-8)$ N/m，转动刚度 $k_(theta x) = -3.999 times 10^(-11)$、$k_(theta y) = -1.099 times 10^(-11)$、$k_(theta z) = -2.641 times 10^(-11)$ N·m/rad；按天琴 50 mm 检验质量（2.45 kg）与 0.6 V 载波换算得敏感轴寄生刚度 $omega_x^2 approx -3.7 times 10^(-8) " s"^(-2)$，与 LISA/天琴文献量级高度吻合。未指明约束探索表明：同面间距变动引起刚度浮动 $-9.1%$～$+10.2%$；统一 A48 基准加装接地保护环后，边缘因子 $eta_C$ 骤降至 1.03–1.07、TM 总自电容升至 33.71 pF（与幻灯片示例还原值 33.68 pF 仅差 0.1%）、敏感轴 $|k_x|$ 降低 49.0%，从正反两面印证了电磁理论预期。

  #v(0.8em)
  #par(first-line-indent: 0pt)[*关键词：*静电场；麦克斯韦电容矩阵；部分电容；虚位移法；静电刚度；LISA 惯性传感器]
]

#page(header: none, footer: none)[
  #outline(title: text(size: 14pt, font: "SimHei", fill: mainblue)[目　录], depth: 2, indent: 1.5em)
]

#counter(page).update(1)

= 引言

== 研究背景与题目任务

在空间引力波探测（如欧洲航天局 LISA Pathfinder 任务与我国天琴、太极计划）及高精度惯性导航系统中，惯性传感器的核心是一块完全非接触悬浮的立方体金属检验质量（Test Mass，简称 TM）#rcite("2,5")。TM 四周的接地金属电极腔内对称布置 18 块电极板（6 块用于施加高频载波激励电压的注入极板，12 块用于检测微小位移的感应极板）。当 TM 相对电极腔产生纳米级平动或微弧度级转动时，TM 与各极板之间的分布电容随之改变，通过对感应极板电荷做差分读出即可反演六个自由度的位移；与此同时，极板上的电压会在间隙中建立静电场，对 TM 产生吸引方向的静电力、力矩以及相应的“负静电刚度”，这一寄生刚度是影响无拖曳航天器微重力环境的关键误差源#rcite("3,4")。

围绕《电磁场与电磁波》课程研究性学习题目 11 的要求，本文需完成以下三项核心工作：
+ 利用 COMSOL 6.3 建立敏感探头的三维静电场有限元模型，求解 18 块极板与 TM 构成的 19×19 分布电容矩阵；
+ 基于静电场能量与虚位移法，推导 18 块极板对悬浮 TM 的平动静电力、转动力矩完整公式与简化公式，并与 LISA 经典静电模型对齐，用三维仿真定量评估各类简化误差；
+ 计算 TM 沿六个自由度方向的静电刚度，结合 LISA / 天琴惯性传感器研究成果检验量级与物理规律。

== 已知条件与未指明约束的梳理

仔细核对题目参数表与三维结构示意图可见，部分几何与结构细节（例如同一腔面内相邻极板的缝隙宽度、极板缝隙间是否加装接地金属保护环、支撑板平面尺寸等）并未在表中显式限定。为了保证研究既聚焦核心问题又严谨透明，本文采用“*主模型聚焦 + 未指明约束专题探索*”的研究思路：首先在极板中心对称的前提下选取最规整的 *A48 布局* 作为主模型（@tab:assumptions），系统完成电容矩阵、理论公式对齐与六自由度静电刚度的精确求解；随后在第 6 章针对各项未指明约束，分别从电磁场理论预期出发并配以统一基准的对比仿真，阐明其物理影响机制。

#figure(
  kind: table,
  caption: [题目已知条件与本文补充假设的区分],
  threelinetable(
    columns: (2.3fr, 4.9fr, 5.2fr),
    align: (left, left, left),
    ([*建模项目*], [*本文主模型（A48）设置*], [*来源与处理方式*]),
    [TM 与极板尺寸], [TM 为 50×50×50 mm 立方体；18 块极板厚 6.2 mm，长宽按表取值], [题目参数表直接给定],
    [极板与 TM 气隙], [X 方向 5 mm；Y、Z 方向 4 mm], [题目参数表直接给定（与天琴构型一致）],
    [金属外框架], [内腔净尺寸 76.4×74.4×74.4 mm，壁厚 2 mm，外廓 80.4×78.4×78.4 mm], [由表给尺寸与轴向尺寸链唯一确定（见 2.1 节）],
    [极板支撑板], [6 块 50×50×2 mm 介质板，$epsilon_r = 2.1$，位于极板与内腔壁之间], [厚度与 $epsilon_r$ 为给定；平面尺寸为合理假设，6.3 节检验其影响],
    [同面极板间隙], [X、Y 面间隙 4 mm，Z 面“口”字型间隙 2.17 mm（全极板收于 48×48 mm）], [未指明；选中心对称规整布局 A48 为主，6.1 节用 B48/C48 探索],
    [缝隙接地保护环], [主模型采用无屏蔽槽裸腔（与题目左侧等效电路图一致）], [未指明；6.2 节在统一 A48 基准下补建保护环对照模型定量检验],
    [边界与标称激励], [外框架内腔 6 壁面接地（0 V）；TM 悬浮（$Q_("TM") = 0$）；6 注入板加 1 V、12 感应板 0 V], [便于归一化求解；任意电压下力与刚度严格按 $V^2$ 缩放],
  ),
) <tab:assumptions>

= 敏感探头三维建模与静电场求解设置

== 结构参数与尺寸链自洽校验

题目参数表给出的探头各部件几何参数列于 @tab:geom。以 TM 几何中心为原点建立右手直角坐标系（X、Y 轴水平，Z 轴竖直）。

#figure(
  kind: table,
  caption: [敏感探头结构参数表（按题目给定整理）],
  threelinetable(
    columns: (2.8fr, 2.7fr, 1.9fr, 2.0fr),
    align: (left, center, center, center),
    ([*部件名称*], [*几何尺寸 / mm*], [*正对面积 / mm²*], [*与 TM 间距 / mm*]),
    [检验质量 TM], [50 × 50 × 50], [2 500（单面）], [—],
    [X 轴感应极板（4 块）], [48 × 16.96 × 6.2], [814.08], [5],
    [Y 轴注入极板（2 块）], [48 × 9.17 × 6.2], [440.16], [4],
    [Y / Z 轴感应极板（8 块）], [48 × 12.83 × 6.2], [615.84], [4],
    [Z± 轴注入极板（4 块）], [18 × 9.17 × 6.2], [165.06], [4],
    [介质支撑板（6 块）], [50 × 50 × 2（$epsilon_r = 2.1$）], [—], [紧贴极板背面],
    [金属外框架（内腔 / 壁厚）], [76.4 × 74.4 × 74.4 / 厚 2], [—], [外廓 80.4×78.4×78.4],
  ),
) <tab:geom>

建模前先沿各坐标半轴做尺寸链校验（从 TM 中心向外叠加，如 @fig:stack 所示）：
- X 方向：$"TM 半宽 " 25 + "气隙 " 5 + "极板厚 " 6.2 + "支撑板厚 " 2 = 38.2 " mm" = 76.4 \/ 2$；
- Y、Z 方向：$"TM 半宽 " 25 + "气隙 " 4 + "极板厚 " 6.2 + "支撑板厚 " 2 = 37.2 " mm" = 74.4 \/ 2$。

由此可见，表中的 76.4×74.4×74.4 mm 精确对应金属外框架的*内腔净尺寸*；若将其误作外轮廓再扣除 2 mm 壁厚，2 mm 支撑板将无处安放。因此外框架外廓取 80.4×78.4×78.4 mm，构成 2 mm 厚的金属外壳域。

#figure(
  image("assets/说明B_截面层序图.png", width: 74%),
  caption: [从检验质量 TM 中心向外的轴向结构层序与尺寸链自洽校验示意图],
) <fig:stack>

== 中心对称主布局 A48 的空间排布

结合题目三维示意图的拓扑关系，六个腔面上的 18 块极板呈严格的三轴中心对称分布：X± 面各放 2 块沿 Z 向长 48 mm 的感应极板；Y± 面采用“感应–注入–感应”三层水平叠放；Z± 面采用“口”字型排布——左右两块沿 Y 向长 48 mm 的感应极板夹住上下两块 18×9.17 mm 的注入极板。当 Z 感应板外缘齐平 $x = plus.minus 24$ mm 时，全部 18 块极板恰好规整地收于 48×48 mm 范围内（比 50×50 mm 的 TM 端面四周统一内缩 1 mm），此时 Z 感应板与 Z 注入板间隙为 $(48 - 2 times 12.83 - 18) \/ 2 = 2.17$ mm，X、Y 面同面间隙取 4.00 mm。该布局称为 *A48 主布局*，各极板编号与中心坐标见 @tab:a48，正视与双截面示意图见 @fig:layout 与 @fig:sections。

#figure(
  kind: table,
  caption: [A48 主布局 18 块极板的编号、中心坐标与空间包络（坐标单位：mm）],
  threelinetable(
    columns: (1.2fr, 4.7fr, 1.9fr, 2.5fr),
    align: (center, left, center, center),
    ([*腔面*], [*极板编号、功能与中心坐标 $(x, y, z)$*], [*同面间隙 / mm*], [*外包络 / mm*]),
    [X±], [1–4（X 感应）：$(plus.minus 33.1, plus.minus 10.48, 0)$], [4.00], [Y 37.92 × Z 48],
    [Y±], [5–6（Y 注入）：$(0, plus.minus 32.1, 0)$；7–10（Y 感应）：$(0, plus.minus 32.1, plus.minus 15.0)$], [4.00], [X 48 × Z 42.83],
    [Z±], [11–14（Z 感应）：$(plus.minus 17.585, 0, plus.minus 32.1)$；15–18（Z 注入）：$(0, plus.minus 19.415, plus.minus 32.1)$], [2.17], [X 48 × Y 48],
  ),
) <tab:a48>

#figure(
  image("assets/图1_极板布局.png", width: 98%),
  caption: [A48 主布局三个正交面的极板排布正视图（蓝色为感应极板，绿色为注入极板，虚线框为 48×48 mm 包络）],
) <fig:layout>

#figure(
  grid(
    columns: (1fr, 1fr),
    column-gutter: 10pt,
    image("assets/图1_俯视图XY.png", width: 100%),
    image("assets/图2_侧视图XZ.png", width: 100%),
  ),
  caption: [A48 主模型截面示意图：左为 XY 截面（$z = 0$），右为 XZ 截面（$y = 19.415$ mm，过 Z 注入板中心）],
) <fig:sections>

== COMSOL 静电场设置与介质支撑板激活

在 COMSOL Multiphysics 6.3 中采用 `AC/DC → 静电场 (es)` 接口，通过参数化脚本自动构建 27 个三维求解域（1 个金属外框架壳 + 1 个内腔空气域 + 1 个 TM + 6 块支撑板 + 18 块极板），控制方程为无自由体电荷区域的静电高斯定律#rcite("1")：
$ nabla dot (epsilon_0 epsilon_r nabla phi) = 0. $ <eq:laplace>

关键物理与边界条件如下：
+ *参考地边界*：金属外框架内腔 6 个壁面施加 `接地 (Ground)` 边界条件 $phi = 0$，作为多导体系统的零电位参考；
+ *19 个导体域终端*：将 1–18 号极板与 19 号 TM 设为电荷型域终端（`Domain Terminal`，$Q_0 = 0$），通过*稳态源扫描（Stationary Source Sweep）*依次令第 $k$ 个导体带单位电荷、其余导体悬空，求出逆电容矩阵 $C^(-1)$ 并求逆直接得到 19×19 麦克斯韦电容矩阵 $C$；
+ *介质支撑板显式设置*：在 COMSOL 6.3 静电场接口中，默认域节点 `自由空间 (Free Space)` 固定按真空 $epsilon_r = 1$ 求解，并不会自动读取材料属性中的介电常数。因此必须在 6 块支撑板域上显式添加 `电荷守恒 (Charge Conservation)` 节点并设置相对介电常数 $epsilon_r = 2.1$，以确保介质支撑板真正参与静电场求解（详见 6.3 节定量对照）。

= 静电力、力矩与静电刚度的理论推导（对齐 LISA 模型）

== 多导体静电场能量与两类电容矩阵

根据《电磁场与电磁波》多导体静电场理论#rcite("1")，以接地金属外框架为零电位参考，腔内 19 个导体（18 块极板 + 19 号 TM）的电位向量 $phi = (phi_1, dots, phi_19)^T$ 与电荷向量 $Q = (Q_1, dots, Q_19)^T$ 满足线性叠加关系 $Q = C phi$。系数矩阵 $C$ 称为*麦克斯韦电容矩阵*，具有对称正定性（$C_(i j) = C_(j i)$），其元素与电路中的*部分电容*关系为：
- 对角元 $C_(i i) > 0$ 为导体 $i$ 的总自电容（其余导体均接地时，使导体 $i$ 升高 1 V 所需的电荷）；
- 非对角元 $C_(i j) <= 0$（$i != j$），其相反数 $c_(i j) = -C_(i j) >= 0$ 为导体 $i$ 与 $j$ 之间的部分互电容；
- 行和 $c_(i 0) = sum_(j=1)^19 C_(i j) = C_(i i) - sum_(j != i) c_(i j) >= 0$ 为导体 $i$ 直接对接地外壳的对地部分电容。

整个系统的静电场储能 $W_e$ 可等价地表示为矩阵二次型与部分电容网络储能之和：
$ W_e = 1/2 phi^T C phi = 1/2 sum_(i=1)^19 c_(i 0) phi_i^2 + 1/2 sum_(1 <= i < j <= 19) c_(i j) (phi_i - phi_j)^2. $ <eq:energy>

@eq:energy 表明，19 导体空腔静电场等价于由 19 个对地电容器与 171 个两两互电容器组成的电容网络，总静电能即为全部小电容器储能 $1/2 c (Delta phi)^2$ 之和。

== 虚位移法推导完整静电力与转动力矩公式

设各极板与理想电压源相连、保持电位不变，使 TM 沿广义坐标 $xi$（平动 $x, y, z$ 或转动 $theta_x, theta_y, theta_z$）产生微小虚位移 $delta xi$。由虚功原理，恒电位条件下电源供给的能量恰为静电能增量的两倍，静电力做功等于静电能增量，故广义静电力与转动力矩的完整表达式为：
$ F_xi = (partial W_e)/(partial xi) |_(phi) = 1/2 phi^T (partial C)/(partial xi) phi = 1/2 sum_(1 <= i < j <= 19) (phi_i - phi_j)^2 (partial c_(i j))/(partial xi) + 1/2 sum_(i=1)^19 phi_i^2 (partial c_(i 0))/(partial xi), $ <eq:force>
$ M_theta = 1/2 phi^T (partial C)/(partial theta) phi = 1/2 sum_(1 <= i < j <= 19) (phi_i - phi_j)^2 (partial c_(i j))/(partial theta) + 1/2 sum_(i=1)^19 phi_i^2 (partial c_(i 0))/(partial theta). $ <eq:torque>

与题目幻灯片中给出的 $F = 1/2 sum_(i=1)^N sum_(j=1)^N phi_i (phi_i - phi_j) partial C_(i j)\/partial xi$ 对照可知：当 $C_(i j)$ 表示正的部分互电容 $c_(i j)$ 时，将 $(i, j)$ 与 $(j, i)$ 项合并恰得 $1/2 (phi_i - phi_j)^2 partial c_(i j)\/partial xi$；若将接地外壳编为 0 号导体纳入求和，$j = 0$ 自动补出 @eq:force 右端的对地电容项。此外，题目幻灯片中的力矩式遗漏了系数 $1/2$，按能量求导关系应补回如 @eq:torque 所示。

== 悬浮检验质量处理与等效缩减矩阵

实际传感器中，TM 悬浮于真空腔内且净电荷守恒（理想放电状态下 $Q_T = 0$）。将 18 块极板记为下标 $p$、TM 记为下标 $T$，对 $Q = C phi$ 分块：
$ mat(Q_p; Q_T) = mat(C_(p p), C_(p T); C_(T p), C_(T T)) mat(phi_p; phi_T). $ <eq:block>

由第二行 $Q_T = C_(T p) phi_p + C_(T T) phi_T = 0$ 解出 TM 随极板电压电容分压得到的悬浮电位：
$ phi_T (xi) = - (C_(T p) phi_p) / C_(T T) = (sum_(i=1)^18 c_(i T) phi_i) / C_(T T). $ <eq:phit>

将 @eq:phit 代回第一行消去 $phi_T$（线性代数中的 Schur 消元），得到 18 块极板的等效电荷–电位关系 $Q_p = C_("red") phi_p$，其中 18×18 等效缩减电容矩阵为：
$ C_("red")(xi) = C_(p p) - (C_(p T) C_(T p)) / C_(T T). $ <eq:cred>

此时系统静电能仅取决于 18 块极板电位：$W_e = 1/2 phi_p^T C_("red")(xi) phi_p$。利用 $Q_T = 0$ 验证复合求导可知，一阶广义静电力满足 $F_xi = 1/2 phi_p^T (partial C_("red") \/ partial xi) phi_p = 1/2 phi^T (partial C \/ partial xi) phi$，即*求静电力与力矩时，18×18 缩减矩阵式与 19×19 完整矩阵式严格等价*。

== 悬浮静电刚度严格公式与多频交流载波推广

类比胡克定律 $F = -k x$，静电刚度定义为 $k_xi = -partial F_xi \/ partial xi$。对于静电力，TM 向某块极板靠近时气隙缩小、吸引力增强（$partial F_xi \/ partial xi > 0$），因此静电刚度通常为负值（称为“静电软化”效应），这也是静电悬浮惯性传感器必须引入闭环反馈控制维持稳定的物理根源#rcite("3")。

求二阶导数时，由于 TM 悬浮电位 $phi_T(xi)$ 会随位移变化，对 @eq:force 按乘积法则求导并利用 $Q_T(xi) equiv 0$ 两边求导所得恒等式 $((partial C \/ partial xi) phi)_T = -C_(T T)(partial phi_T \/ partial xi)$，即可严格导出悬浮 TM 的静电刚度公式：
$ k_xi = - (partial F_xi)/(partial xi) = - 1/2 phi_p^T (partial^2 C_("red"))/(partial xi^2) phi_p = - 1/2 phi^T (partial^2 C)/(partial xi^2) phi + C_(T T) ((partial phi_T)/(partial xi))^2. $ <eq:stiffness>

@eq:stiffness 揭示了重要的电磁物理内涵：与把 TM 强行固定在某电位相比，绝缘悬浮 TM 多出一项非负的*电位随动正刚度修正项* $+C_(T T)(partial phi_T \/ partial xi)^2 >= 0$，它略微削弱了负刚度。仅在几何与激励完全对称使 $partial phi_T \/ partial xi = 0$ 时该项为零；在一般非对称激励下，直接对固定 $phi$ 的 19×19 矩阵求二阶导会遗漏该项，导致显著偏差（5.3 节定量实测可达 5.2%–23.2%）。因此计算悬浮 TM 静电刚度必须统一采用 $C_("red")$ 的二阶导数。

此外，在 LISA Pathfinder 与天琴在轨运行时，注入极板施加约 100 kHz 的高频正弦载波，而感应/控制极板叠加低频反馈驱动电压。由于不同频率正弦波满足时间平均正交性 $chevron.l cos(omega_1 t) cos(omega_2 t) chevron.r = 0$，将多频电压代入 @eq:stiffness 取时间平均后，不同频段之间的交叉项严格消失，总平均静电刚度等于各频段均方电压独立贡献之和：
$ chevron.l k_xi chevron.r = sum_f (- 1/2 V_f^T (partial^2 C_("red"))/(partial xi^2) V_f). $ <eq:multifreq>
这表明本文以直流 1 V 归一化求出的矩阵导数可直接通过 @eq:multifreq 推广至实际多频交流传感与控制工况。

== 简化公式：LISA 修正平行板模型与精确稀疏力公式

=== LISA 经典平行板简化公式与边缘修正因子

在 Brandt 与 Fichter 提出的 LISA Pathfinder 修正静电模型#rcite("3")中，基础解析近似把各极板与 TM 的耦合视为独立平行板电容器 $c_(i T) approx epsilon_0 A_i \/ g_i$，忽略极板间互电容及对地电容随位移的变化，从而得到最常用的简化静电力公式：
$ F_xi^("TM") = 1/2 sum_(i=1)^18 (phi_i - phi_("TM"))^2 (partial c_(i T))/(partial xi). $ <eq:ftm>

进一步代入平行板二阶导数 $partial^2 c_(i T) \/ partial g_i^2 = 2 c_(i T) \/ g_i^2$，并在转动方向对局部气隙 $g(s) = g_i - s theta$ 沿极板宽度 $W_i$ 与中心力臂 $r_(0,i)$ 积分，即可导出六自由度静电刚度的平行板解析估算式：
$ k_xi^("pp") = - sum_i (phi_i - phi_("TM"))^2 (c_(i T))/(g_i^2), quad k_theta^("pp") = - sum_i (phi_i - phi_("TM"))^2 (c_(i T))/(g_i^2) (r_(0,i)^2 + (W_i^2)/12). $ <eq:kpp>

为定量表征三维边缘场效应偏离理想平行板的程度，借鉴 Brandt & Fichter 的思路，本文定义两个无量纲三维修正因子：
$ eta_C = (c_(i T)^("FEM"))/(epsilon_0 A_i \/ g_i), quad eta_k = (k_xi^("FEM"))/(k_xi^("pp")). $ <eq:eta>

=== 稀疏激励下的零误差精确稀疏力公式

当实际工况中仅有少数极板（记作加电集合 $P$）施加电压、其余极板接地（$phi_j = 0$）且 TM 悬浮时，完整力公式 @eq:force 中所有未加电极板之间及对地项恒为零。将剩余非零项拆分为加电板直接参与项 $F_("loc")$ 与 TM 对未加电板及外壳的余项，利用恒等式 $c_(T 0) + sum_(j in.not P) c_(j T) = C_(T T) - sum_(i in P) c_(i T)$ 可将后者精确合并为*唯一一个标量项*：
$ F_xi^("sparse,exact") = underbrace(1/2 sum_(i < j \ {i, j} inter P != emptyset) (phi_i - phi_j)^2 (partial c_(i j))/(partial xi) + 1/2 sum_(i in P) phi_i^2 (partial c_(i 0))/(partial xi), F_("loc")) + 1/2 phi_T^2 (partial)/(partial xi)(C_(T T) - sum_(i in P) c_(i T)). $ <eq:sparse>

当仅 1–2 块极板加电时，@eq:sparse 将求和对数由完整式的 171 对锐减至 18–35 对外加 1 个标量项，同时在数学上是*严格零误差*的代数恒等式。

= 数值求导方法与双方法交叉验证

== 固定网格光滑变形虚位移法

静电刚度需要计算电容矩阵对位移的二阶中心差分 $[C(+delta) - 2 C(0) + C(-delta)] \/ delta^2$。当步长 $delta = 0.0625$ mm 时，$delta^2 approx 3.9 times 10^(-9) " m"^2$，任何微弱的网格离散差异或迭代求解残差都会被 $1\/delta^2$ 剧烈放大。在数值实践中，本文依次排查并解决了两类关键数值误差源：
+ *重划网格噪声与默认迭代容差*：若每个 $plus.minus delta$ 工况都重新划分四面体网格，网格拓扑差异会导致二阶导数严重失真（早期测试中 $k_x$ 甚至反号为正）；同时 COMSOL 默认共轭梯度法相对容差 `1e-3` 会留下 $1.86 times 10^(-4)$ pF 的矩阵不对称残差。为此，本文采用*固定网格变形（保持单元拓扑不变）*并将求解相对容差收紧至 `stol = 1e-10`，使矩阵对称误差降低 7 个数量级至 $3.34 times 10^(-11)$ pF。
+ *窄过渡带引起的空气网格剪切伪影*：若固定网格变形采用远薄于单元尺寸的陡峭过渡函数（如 0.2 mm 宽的 `tanh` 函数），零位移空气剪切对照实验（TM 与全部极板静止不动，仅扰动间隙空气节点）竟会测出 $-9.72 times 10^(-8)$ N/m 的虚假负刚度，导致 $k_x$ 偏大近 2.9 倍、$k_(theta y)$ 偏大 2.3 倍。

针对上述问题，本文将变形权重改为跨满整个 4 mm 间隙的光滑 $C^1$ 余弦函数（TM 表面 $d <= 25$ mm 处严格为 1，极板表面 $d >= 29$ mm 处严格为 0，最大形变梯度降低 6.4 倍）：
$ w(d) = 1/2 [1 + cos(pi dot "clip"((d - 25 " mm")/(4 " mm"), 0, 1))], quad d = max(|X_g|, |Y_g|, |Z_g|). $ <eq:weight>
平动施加 $delta dot w(d)$，转动施加精确刚体旋转矩阵乘 $w(d)$；同时对空气域局部加密至 `air_hmax = 2.5 mm`（总计 *349,355* 个四面体单元），在多组小步长（平动 $plus.minus 0.0625$、$plus.minus 0.125$ mm，$x$ 另加 $plus.minus 0.03125$ mm；转动 $plus.minus 0.05 degree$、$plus.minus 0.125 degree$）下按 $k(a) = k_0 + alpha a^2$ 外推获得 $a -> 0$ 的极限刚度。

== 独立麦克斯韦应力张量法验证与网格收敛性

为独立检验虚位移法所得刚度的可靠性，本文引入第二套完全独立的电磁求力算法——*麦克斯韦应力张量法（MST）*：在 6 块注入板加 1 V、12 块感应板 0 V、TM 悬浮（$Q_0 = 0$）下直接求解静电场，通过 COMSOL 的 `Force Calculation` 节点在 TM 表面附近积分得到一阶力/力矩 $F_xi(plus.minus delta)$，再做*一阶中心差分*求刚度 $k_xi^("MST") = -[F_xi(+delta) - F_xi(-delta)] \/ (2 delta)$。由于每次仅解单右端稳态场，本文进一步将空气域加密至 `air_hmax = 1.8 mm`（*821,943 单元*）检验网格收敛性，两法对比及基本数值质量检验见 @tab:crossval 与 @tab:qa。

#figure(
  kind: table,
  caption: [六自由度静电刚度的双方法交叉验证与两级网格收敛性（1 V 注入，TM 悬浮）],
  threelinetable(
    columns: (1.85fr, 1.75fr, 1.75fr, 1.65fr, 1.65fr, 1.35fr),
    align: (center, right, right, right, right, right),
    ([*自由度*], [*早期窄过渡(161k)*], [*平滑 `C_red`(349k)*], [*MST (349k)*], [*MST (822k)*], [*349k→822k*]),
    [x / (N/m)], [−2.198×10⁻⁸], [−7.996×10⁻⁹], [−7.585×10⁻⁹], [−7.491×10⁻⁹], [−1.24%],
    [y / (N/m)], [−1.228×10⁻⁷], [−1.058×10⁻⁷], [−1.049×10⁻⁷], [−1.037×10⁻⁷], [−1.15%],
    [z / (N/m)], [−1.134×10⁻⁷], [−8.677×10⁻⁸], [−8.266×10⁻⁸], [−8.180×10⁻⁸], [−1.05%],
    [θx / (N·m/rad)], [−5.934×10⁻¹¹], [−3.999×10⁻¹¹], [−3.822×10⁻¹¹], [−3.719×10⁻¹¹], [−2.70%],
    [θy / (N·m/rad)], [−2.267×10⁻¹¹], [−1.099×10⁻¹¹], [−1.012×10⁻¹¹], [−9.774×10⁻¹²], [−3.43%],
    [θz / (N·m/rad)], [−3.611×10⁻¹¹], [−2.641×10⁻¹¹], [−2.553×10⁻¹¹], [−2.501×10⁻¹¹], [−2.06%],
  ),
) <tab:crossval>

#figure(
  kind: table,
  caption: [A48 主模型的基本数值质量检验指标汇总],
  threelinetable(
    columns: (3.2fr, 4.2fr),
    align: (left, left),
    ([*检验指标*], [*A48 主模型实测结果*]),
    [有限元网格规模（矩阵库 / 细网格 MST 验证）], [349,355 单元 / 821,943 单元（27 求解域）],
    [麦克斯韦矩阵对称性 $max|C - C^T|$], [3.34×10⁻¹¹ pF（理论严格为 0）],
    [矩阵最小特征值 $lambda_min$], [3.530 pF > 0（满足静电能正定性）],
    [同类对称极板 TM 互电容相对跨度], [X 0.017%、Y 注 0.015%、Y 感 0.023%、Z 感 0.021%、Z 注 0.077%],
    [固定网格小步长刚度散布 / 外推与最小步长差], [≤0.08% / ≤0.025%（单步最小步长 13 次求解即可精确复现）],
    [平衡位置净力与净力矩残差（822k MST）], [≤1.14×10⁻¹³ N / ≤2.99×10⁻¹⁵ N·m（对称点理论为 0）],
  ),
) <tab:qa>

由 @tab:crossval 可见：MST 从 349k 加密至 822k 单元（单元数增至 2.35 倍）时，六项刚度仅变化 *1.05%–3.43%*，表明网格已充分收敛；在 349k 同网格下，电容二阶虚位移法与独立应力张量法在六个自由度上符号、量级高度吻合（偏差 0.8%–7.9%），彻底消除了早期网格剪切伪影。

= 主模型计算结果与 LISA / 天琴文献对标分析

== 19×19 分布电容矩阵与边缘场增强因子

A48 主模型求得的 19×19 麦克斯韦电容矩阵按极板类别汇总于 @tab:cap（完整矩阵见附录数据文件 `01_麦克斯韦电容矩阵_19x19_pF.csv`），其热力图与各类互电容对比示于 @fig:cap。

#figure(
  kind: table,
  caption: [A48 主模型分布电容矩阵按类汇总与理想平行板边缘增强因子 $eta_C$],
  threelinetable(
    columns: (1.5fr, 0.8fr, 1.5fr, 2.5fr, 1.1fr, 1.4fr, 1.4fr),
    align: (left, center, right, center, right, right, right),
    ([*极板类别*], [*块数*], [*平行板 / pF*], [*A48 互电容均值（范围）/ pF*], [*$eta_C$*], [*$C_(i i)$ / pF*], [*$c_(i 0)$ / pF*]),
    [X 感应], [4], [1.442], [1.9693（1.9692–1.9695）], [1.366], [12.64], [9.78],
    [Y 注入], [2], [0.974], [1.4457（1.4456–1.4458）], [1.484], [8.59], [5.70],
    [Y 感应], [4], [1.363], [1.9483（1.9481–1.9485）], [1.429], [10.55], [7.79],
    [Z 感应], [4], [1.363], [1.8994（1.8992–1.8996）], [1.393], [10.55], [7.75],
    [Z 注入], [4], [0.365], [0.6133（0.6130–0.6135）], [1.679], [3.75], [2.36],
    [TM（19）], [1], [—], [—], [—], [30.800], [2.187],
  ),
) <tab:cap>

#figure(
  image("assets/图4_电容矩阵热图与互电容对比.png", width: 100%),
  caption: [A48 主模型 19×19 麦克斯韦电容矩阵热力图与各类极板 TM 互电容对比],
) <fig:cap>

从 @tab:cap 与 @fig:cap 可得出两点清晰认识：
+ *厚极板边缘场效应显著*：裸腔中极板厚达 6.2 mm、气隙为 4–5 mm（厚度与气隙均与极板宽度可比拟），四周侧面边缘电力线使 $c_(i T)$ 达到理想平行板估算值的 *$eta_C = 1.37$–$1.68$ 倍*（面积最小的 Z 注入板周长–面积比最大，故 $eta_C = 1.679$ 最高）。这与 Brandt & Fichter#rcite("3") 指出“不能直接用平行板公式代替三维场仿真”的结论一致。
+ *极板总自电容由背面支撑板主导*：极板背面经 2 mm 厚的 $epsilon_r = 2.1$ 介质支撑板紧贴接地外壳，导致对地部分电容 $c_(i 0)$ 占极板总自电容 $C_(i i)$ 的 63%–77%；而 TM 总自电容 30.800 pF 与 LISA Pathfinder 公开值（约 34.2 pF）#rcite("4")处于同一量级。

== 静电力、力矩及各类简化公式误差评估

选取 8 个典型非对称激励工况（S2–S9，对应驱动板加 1 V、其余 0 V、TM 悬浮），以 19 导体完整式 @eq:force 和 @eq:torque 为基准，逐项检验精准稀疏式 @eq:sparse、局部项 $F_("loc")$、去对地项 $F_("mut")$ 与传统 LISA 仅 TM–极板简化式 @eq:ftm 的相对误差，结果汇总于 @tab:force。

#figure(
  kind: table,
  caption: [典型激励工况（S2–S9）下静电力/力矩完整解与各类简化公式相对误差对比],
  threelinetable(
    columns: (0.8fr, 0.7fr, 2.0fr, 1.8fr, 1.2fr, 1.1fr, 1.2fr, 1.2fr),
    align: (center, center, left, right, right, right, right, right),
    ([*工况*], [*方向*], [*施加 1 V 的极板*], [*完整公式结果*], [*精确稀疏式*], [*$F_("loc")$*], [*$F_("mut")$*], [*$F_("TM")$*]),
    [S2], [x], [X1、X2（X+ 感应）], [+2.398×10⁻¹⁰ N], [0.000%], [+2.0%], [+9.6%], [+27.1%],
    [S3], [x], [X3、X4（X− 感应）], [−2.398×10⁻¹⁰ N], [0.000%], [+2.0%], [+9.6%], [+27.1%],
    [S4], [y], [Y5（Y+ 注入）], [+1.159×10⁻¹⁰ N], [0.000%], [+0.2%], [+4.1%], [+41.4%],
    [S5], [z], [Z15、Z16（Z+ 注入）], [+9.158×10⁻¹¹ N], [0.000%], [+0.3%], [+3.8%], [+29.0%],
    [S6], [x], [X1（单块感应）], [+1.318×10⁻¹⁰ N], [0.000%], [+0.6%], [+9.6%], [+24.6%],
    [S7], [θx], [Y7、Y10（对角力偶）], [−4.172×10⁻¹² N·m], [0.000%], [+2.8%], [+9.1%], [+19.3%],
    [S8], [θy], [Z11、Z14（对角力偶）], [−4.655×10⁻¹² N·m], [0.000%], [+2.7%], [+8.8%], [+12.7%],
    [S9], [θz], [X1、X4（对角力偶）], [−2.405×10⁻¹² N·m], [0.000%], [+1.1%], [+15.0%], [+31.6%],
  ),
) <tab:force>

由 @tab:force 可见：
+ *传统简化式 $F_("TM")$ 误差来源*：在无屏蔽槽的裸腔中，仅保留 TM–极板项会系统性高估静电力 *+12.7%～+41.4%*（与 LISA 文献中裸边缘场修正量级一致）。其电磁机理是：当 TM 向某带电极板靠近时，金属 TM 会屏蔽该极板原本射向邻近极板和外壳的部分边缘电力线，使邻板互电容与对地电容导数为负，抵消了一部分直接吸引力。
+ *精确稀疏式与全量注入电压扫描*：对全部 18 种单板、153 种双板以及 6 块注入板全部 364 种 ${-1, 0, +1}$ 电压组合与 15,000 组连续随机电压的扫描表明（剔除 24 种对称抵消理论零力点避免 $0\/0$ 数值噪声），本文推导的精确稀疏式 @eq:sparse 在全部工况下误差均为 *0.000%*；而在中心平衡点仅驱动 6 块注入板时，因 12 块未加电感应板完全对称使 TM 余项近乎抵消，$F_("loc")$ 在 340 个非零力组合上的最大相对误差也仅 0.028%。相比之下，若计算多通道注入刚度时扔掉 6×6 $C_("red")$ 二阶导数的非对角交叉项（仅留对角项 `k_diag`），364 种组合中六向同时满足 10% 精度的仅有 *10/364（2.7%）*，其中 $k_x$ 交叉项占比高达 *93.9%*（因为 X 面无注入板，$k_x$ 主要由 6 块 Y/Z 注入板共同形成的 $phi_T^2$ 平方展开交叉项产生）。因此，多通道刚度计算必须保留完整交叉项。

== 六自由度静电刚度与 LISA / 天琴工程量级对标

在标称工作点（6 块注入板加 1 V、12 块感应板 0 V、TM 悬浮，$phi_("TM") = +0.1735$ V），主模型六自由度静电刚度、三维修正因子 $eta_k$ 以及按天琴 50 mm Au–Pt 检验质量典型参数（质量 $m = 2.45$ kg，转动惯量 $I = 1/6 m L^2 = 1.021 times 10^(-3) " kg" dot "m"^2$，典型载波悬浮电位 $phi_("TM") = 0.6 " V"_("rms")$ 即 $V_("inj") = 3.46 " V"_("rms")$）换算得到的寄生刚度频率平方 $omega_xi^2 = k_xi \/ m$（转动 $k_theta \/ I$）一并列于 @tab:stiff_lisa，双方法与解析对照图示于 @fig:stiff。

#figure(
  kind: table,
  caption: [A48 主模型六自由度静电刚度、三维修正因子 $eta_k$ 及与 LISA / 天琴工程指标 $omega^2$ 对标],
  threelinetable(
    columns: (0.8fr, 1.8fr, 1.8fr, 1.8fr, 1.1fr, 1.7fr, 1.1fr),
    align: (center, right, right, right, right, right, center),
    ([*自由度*], [*`C_red` (349k)*], [*MST (822k)*], [*平行板解析*], [*$eta_k$ (822k)*], [*$omega^2$ (\@0.6 V) / s⁻²*], [*刚度单位*]),
    [x], [−7.996×10⁻⁹], [−7.491×10⁻⁹], [−9.488×10⁻⁹], [0.789], [−3.66×10⁻⁸], [N/m],
    [y], [−1.058×10⁻⁷], [−1.037×10⁻⁷], [−1.381×10⁻⁷], [0.751], [−5.06×10⁻⁷], [N/m],
    [z], [−8.677×10⁻⁸], [−8.180×10⁻⁸], [−1.190×10⁻⁷], [0.687], [−3.99×10⁻⁷], [N/m],
    [θx], [−3.999×10⁻¹¹], [−3.719×10⁻¹¹], [−4.732×10⁻¹¹], [0.786], [−4.35×10⁻⁷], [N·m/rad],
    [θy], [−1.099×10⁻¹¹], [−9.774×10⁻¹²], [−9.267×10⁻¹²], [1.055], [−1.14×10⁻⁷], [N·m/rad],
    [θz], [−2.641×10⁻¹¹], [−2.501×10⁻¹¹], [−2.779×10⁻¹¹], [0.900], [−2.93×10⁻⁷], [N·m/rad],
  ),
) <tab:stiff_lisa>

#figure(
  image("assets/图5_六自由度静电刚度交叉验证.png", width: 100%),
  caption: [六自由度静电刚度的双方法交叉验证、LISA 平行板解析估算及接地保护环对照（1 V 注入）],
) <fig:stiff>

结合 @tab:stiff_lisa 与 @fig:stiff 可得出以下三项与 LISA / 天琴文献高度一致的物理结论：
+ *敏感轴低刚度设计机理*：在 0.6 V 典型悬浮载波电位下，敏感轴 $x$ 的寄生负刚度仅 $omega_x^2 approx -3.66 times 10^(-8) " s"^(-2)$，比非敏感轴 $y, z$（$-4.0$～$-5.1 times 10^(-7) " s"^(-2)$）低整整一个数量级。这是因为 X± 面未布置注入极板（仅与 TM 存在 0.1735 V 电位差，平方后比 Y/Z 注入板小 22.7 倍）且气隙放宽至 5 mm；该量级与 LISA Pathfinder 及天琴文献报道的 $10^(-7)$–$10^(-6) " s"^(-2)$ 寄生刚度预算#rcite("4,5")完全吻合。
+ *三维修正因子 $eta_k$ 规律*：三个平动方向的 $eta_k = 0.69$–$0.79$（即平行板解析式普遍高估 19%–37%），一是因为边缘电容随气隙的变化比理想 $1\/g$ 更平缓，二是因为平行于运动方向的极板会产生微弱的边缘恢复正刚度。尽管存在上述系统偏差，平行板式在六个自由度上均准确给出了符号与同一量级，适合手算校核。
+ *悬浮电位随动修正项的数值实证*：为验证 @eq:stiffness 中 $+C_(T T)(partial phi_T \/ partial xi)^2$ 项的作用，@tab:float_shift 给出了若干典型工况的数值对比。在对称工作点 S1 下 $partial phi_T \/ partial xi = 0$，两式巧合相等；而在非对称驱动（S2、S4–S7）下，若忽略随动项直接对固定电位的 19×19 矩阵求二阶导，将高估负刚度 *5.2%–23.2%*（且恒等式数值检验误差全部为 0.000%）。

#figure(
  kind: table,
  caption: [悬浮电位随动正刚度项 $+C_(T T)(partial phi_T \/ partial xi)^2$ 的数值验证],
  threelinetable(
    columns: (2.3fr, 0.7fr, 1.8fr, 1.8fr, 1.8fr, 1.3fr),
    align: (left, center, right, right, right, right),
    ([*激励工况*], [*方向*], [*严格值 (`C_red`)*], [*忽略随动项*], [*随动正刚度项*], [*忽略误差*]),
    [S1（标称 6 注入 1 V）], [y], [−1.0580×10⁻⁷], [−1.0580×10⁻⁷], [+4.52×10⁻¹⁷], [+0.00%],
    [S2（X1、X2 加 1 V）], [x], [−8.6895×10⁻⁸], [−1.0702×10⁻⁷], [+2.01×10⁻⁸], [+23.15%],
    [S4（Y5 加 1 V）], [y], [−6.2686×10⁻⁸], [−6.6524×10⁻⁸], [+3.84×10⁻⁹], [+6.12%],
    [S5（Z15、Z16 加 1 V）], [z], [−4.9859×10⁻⁸], [−5.2430×10⁻⁸], [+2.57×10⁻⁹], [+5.16%],
    [S6（单板 X1 加 1 V）], [x], [−5.3820×10⁻⁸], [−5.8850×10⁻⁸], [+5.03×10⁻⁹], [+9.35%],
    [S7（Y7、Y10 对角）], [θx], [−4.2443×10⁻¹¹], [−4.8210×10⁻¹¹], [+5.77×10⁻¹²], [+13.59%],
  ),
) <tab:float_shift>

== 六路差分位移读出与通道解耦特性

利用已求得的一阶导数矩阵，按对称极性对 12 块感应极板的小信号电荷做六路差分组合（如 $x$ 通道取 $Q_3 + Q_4 - (Q_1 + Q_2)$，绕 $z$ 转动取 $Q_1 + Q_4 - (Q_2 + Q_3)$），并按 TM 半边长 $L = 25$ mm 将转动通道折算为等效边角线位移灵敏度（单位统一为 pC/m \@ 1 V）。计算得到 6×6 灵敏度矩阵 $H$ 的 6 个奇异值为 260.98、226.87、161.45、159.97、143.02、109.82 pC/m，*条件数 $kappa_2(H) = 2.38$*，逐列归一后的*最大交叉串扰仅为 0.07%*。这说明理想中心对称结构在小位移线性区几乎完全正交解耦，与文献报道的中心线性解耦特性#rcite("7,8")一致（大行程偏离时非线性串扰才会显著上升）。

= 未指明约束条件的理论分析与仿真探索

前述第 2–5 章聚焦于规整对称的 A48 主模型。本章针对题目未显式限定的三类结构细节——同面极板间距、极板缝隙接地保护环以及介质支撑板介电常数——遵循“*电磁理论预期 → 统一基准仿真验证*”的逻辑做补充探索，以界定主模型结论的稳健性与适用边界。

== 同面极板间距的影响（A48 / B48 / C48）

*理论分析*：当同一腔面上相邻极板的缝隙收窄时，两相邻极板之间的直接互电容 $c_(i j)$ 急剧增大，相邻极板会互相“抢走”原本指向 TM 的边缘电力线，导致注入极板与 TM 的互电容 $c_(i T)$ 略微下降，进而使对应方向的静电负刚度幅值略有减小；反之，拉开同面缝隙则会使 $c_(i T)$ 与刚度幅值略有回升。

*仿真验证*：在 48×48 mm 包络内构造紧凑对照 *B48*（X、Y 缝隙均收窄至 2 mm）与贴边对照 *C48*（极板外缘贴紧 48×48 mm 边界，X 间隙 14.08 mm、Y 间隙 6.585 mm），在完全统一的网格尺度（`air_hmax = 2.5 mm`）、支撑板 $epsilon_r = 2.1$、光滑余弦权重与 `stol = 1e-10` 下重算六自由度刚度，结果见 @tab:abc 与 @fig:uncert (a)。

#figure(
  kind: table,
  caption: [同面极板间距假设对六自由度静电刚度的影响（统一固定网格步长：平动 ±0.0625 mm，转动 ±0.125°）],
  threelinetable(
    columns: (0.9fr, 1.8fr, 1.8fr, 1.8fr, 1.2fr, 1.2fr, 1.2fr),
    align: (center, right, right, right, right, right, center),
    ([*自由度*], [*A48 主布局*], [*B48 (全 2 mm)*], [*C48 (贴 48 边)*], [*B48 相对 A48*], [*C48 相对 A48*], [*单位*]),
    [x], [−7.997×10⁻⁹], [−7.270×10⁻⁹], [−8.811×10⁻⁹], [−9.1%], [+10.2%], [N/m],
    [y], [−1.058×10⁻⁷], [−9.740×10⁻⁸], [−1.106×10⁻⁷], [−7.9%], [+4.6%], [N/m],
    [z], [−8.679×10⁻⁸], [−8.776×10⁻⁸], [−8.601×10⁻⁸], [+1.1%], [−0.9%], [N/m],
    [θx], [−3.999×10⁻¹¹], [−3.895×10⁻¹¹], [−4.118×10⁻¹¹], [−2.6%], [+3.0%], [N·m/rad],
    [θy], [−1.099×10⁻¹¹], [−1.074×10⁻¹¹], [−1.117×10⁻¹¹], [−2.3%], [+1.7%], [N·m/rad],
    [θz], [−2.642×10⁻¹¹], [−2.429×10⁻¹¹], [−2.847×10⁻¹¹], [−8.0%], [+7.8%], [N·m/rad],
  ),
) <tab:abc>

仿真结果完全吻合理论预期：B48 收窄间隙使刚度变化 *−9.1%～+1.1%*，C48 拉开间隙使刚度变化 *−0.9%～+10.2%*（Z 面排布不变故 $k_z$ 几乎不变）；三套布局下六个自由度全部保持负刚度。

== 接地金属保护环的影响与题目幻灯片示例辨析

*理论分析*：在 LISA Pathfinder 与天琴等真实工程探头中，各极板通常嵌入接地金属屏蔽保护环（Guard Ring）开槽中，四周仅留 0.4–0.5 mm 隔离缝。依据静电场电力线分布规律，引入近距接地金属壁将同时产生四项效应：（1）极板 6.2 mm 侧面发出的边缘电力线被保护环截留导入地，使 $c_(i T)$ 显著下降并趋近理想平行板值（$eta_C -> 1$）；（2）相邻极板间直接互电容被金属肋隔断，骤降 1–2 个数量级；（3）极板与 TM 直接对地电容 $c_(i 0), c_(T 0)$ 大幅攀升；（4）因注入互电容下降与 $C_(T T)$ 略升，悬浮电位 $phi_("TM")$ 下降，各方向静电刚度 $|k_xi|$ 整体大幅减小（尤其敏感轴 $k_x$ 受 $phi_("TM")^2$ 降低与边缘场削弱双重影响降幅最大）。

*统一 A48 基准仿真验证*：在 A48 几何基础上，于六腔面各增设厚 5.4 mm、与极板前端齐平、四周留 0.5 mm 均匀隔离缝的接地金属保护环（记为 *A48-Guard*，共 33 求解域、1,014,478 单元，`stol = 1e-10`，对称误差 $9.91 times 10^(-11)$ pF），采用同样的稳态源扫描与麦克斯韦应力张量法求解，结果与裸腔及题目幻灯片示例一并列于 @tab:guard。

#figure(
  kind: table,
  caption: [统一 A48 基准下加装接地保护环（A48-Guard）的电容与六自由度刚度对比（1 V 注入）],
  threelinetable(
    columns: (2.1fr, 1.5fr, 1.5fr, 1.4fr, 1.5fr, 1.4fr),
    align: (left, right, right, right, right, right),
    ([*对比物理量*], [*A48 裸腔*], [*A48 保护环*], [*保护环/裸腔*], [*幻灯片示例*], [*保护环/示例*]),
    [X 感应 $c_(i T)$ / pF（$eta_C$）], [1.9693 (1.37)], [1.4828 (1.03)], [−24.7%], [1.53], [−3.1%],
    [Y 注入 $c_(i T)$ / pF（$eta_C$）], [1.4457 (1.48)], [1.0330 (1.06)], [−28.5%], [1.118], [−7.6%],
    [Y 感应 $c_(i T)$ / pF（$eta_C$）], [1.9483 (1.43)], [1.4212 (1.04)], [−27.1%], [1.493], [−4.8%],
    [Z 感应 $c_(i T)$ / pF（$eta_C$）], [1.8994 (1.39)], [1.4105 (1.04)], [−25.7%], [1.493], [−5.5%],
    [Z 注入 $c_(i T)$ / pF（$eta_C$）], [0.6133 (1.68)], [0.3899 (1.07)], [−36.4%], [0.4547], [−14.3%],
    [TM 对地 $c_(T 0)$ / 总 $C_(T T)$ (pF)], [2.19 / 30.80], [12.83 / 33.71], [+487% / +9.5%], [11.35 / 33.68], [+13% / +0.1%],
    [相邻互电容 X1–X2 / pF], [0.7407], [0.0369], [降至 1/20], [0.0002–0.0055], [—],
    [悬浮电位 $phi_("TM")$ / V], [+0.1735], [+0.1075], [−38.0%], [—], [—],
    [刚度 $k_x$ / (N/m)（MST）], [−7.585×10⁻⁹], [−3.869×10⁻⁹], [−49.0%], [—], [—],
    [刚度 $k_y$ / $k_z$ (N/m)（MST）], [−1.05/−0.83×10⁻⁷], [−0.89/−0.66×10⁻⁷], [−15.0% / −20.3%], [—], [—],
    [转动刚度 (×10⁻¹¹ N·m/rad)], [−3.82/−1.01/−2.55], [−3.19/−0.61/−2.08], [−16.5%～−39.5%], [—], [—],
  ),
) <tab:guard>

@tab:guard 的数据极具说服力，一举解开了两个关键问题：
+ *全面印证四项电磁理论预期*：加入 0.5 mm 隔离缝保护环后，边缘因子 $eta_C$ 由 1.37–1.68 骤降至 *1.03–1.07*（几乎还原为理想平行板）；相邻极板串扰降至 1/10–1/23；TM 对地电容跃升至 12.83 pF；敏感轴负刚度 $|k_x|$ 在 1 V 注入下大降 *49.0%*（若按同 $0.6 " V"_("rms")$ 悬浮电位计，因需提高载波至 5.58 V，$omega_x^2 approx -4.9 times 10^(-8) " s"^(-2)$，仍处于 $10^(-8) " s"^(-2)$ 低寄生刚度水平）。
+ *彻底澄清题目幻灯片示例表*：逐行辨认原图可知，幻灯片示例实际包含 `前注、后注、下注、上注1、上注2` 加 12 块感应板共 *17 块极板 + TM*，且其 TM 对角元仅 11.35 pF（小于 17 项互电容之和 22.33 pF），表明示例表采用的是*部分电容矩阵写法（对角元记录对地电容 $c_(i 0)$）*。还原后示例 TM 总自电容为 $11.35 + 22.33 = 33.68$ pF，与本文 A48-Guard 算出的 *33.71 pF* 仅差 *0.1%*，各项互电容也高度贴近！这证实幻灯片示例来自带接地屏蔽框的 17 极板工程探头，而本文按参数表建立的 18 极板 A48 裸腔主模型完全自洽。

== 介质支撑板介电常数的影响

*理论分析*：6 块厚 2 mm、$epsilon_r = 2.1$ 的介质支撑板垫在极板背面与接地外壳之间，远离 TM 与极板之间的空气测量间隙。因此，启用 $epsilon_r = 2.1$ 会使极板背面对外壳的电容近似翻倍（极板自电容大幅增大），而对正面朝向 TM 的电场分布影响微乎其微。

*仿真验证*：对照将支撑板设为真空（$epsilon_r = 1$）与显式激活 `Charge Conservation`（$epsilon_r = 2.1$）的计算结果（见 @fig:uncert (b)）：5 类极板总自电容 $C_(i i)$ 均如期大幅增大 *+43.9%～+58.6%*，而 TM–极板互电容仅微降 *0.05%–0.72%*，典型工况静电力变化不超过 0.49%，六自由度静电刚度变化不超过 0.67%。

#figure(
  image("assets/图6_未指明约束影响对比.png", width: 100%),
  caption: [未指明约束条件（同面间距、接地保护环、支撑板介电常数）对静电刚度与电容的影响对比],
) <fig:uncert>

综合 @tab:qa 与本章探索可知，在固定几何下本文数值误差已控制在约 1%–3%（网格收敛）至数个百分点（双方法偏差）以内；相比之下，题目未指明的结构细节中，*是否加装接地保护环*影响最大（互电容降 25%–36%、刚度降 15%–49%），*同面极板间距*次之（刚度浮动 ±10%），而*支撑板介电常数*主要决定极板背面对地自电容（+44%–59%）、对力学量影响不足 1%。无论上述约束如何变动，六个自由度全为负刚度的物理结论均保持稳健。

= 结论

本文围绕六自由度电容位移传感器敏感探头，以中心对称的 A48 布局为主模型，结合 COMSOL 6.3 三维静电场仿真与 LISA 经典静电模型完成了系统研究，主要结论如下：
+ *三维建模与高精度电容矩阵*：依据参数表与轴向尺寸链建立了 27 域三维静电场模型（显式启用支撑板 $epsilon_r = 2.1$，空气域加密至 349,355 单元，容差 `1e-10`），求得高度对称正定的 19×19 麦克斯韦电容矩阵（对称误差 $3.34 times 10^(-11)$ pF，TM 总自电容 30.800 pF，互电容 0.613–1.970 pF）。因厚极板边缘场显著，裸腔边缘增强因子达 $eta_C = 1.37$–$1.68$。
+ *对齐 LISA 模型的理论公式与简化误差*：严格推导了 19 导体完整静电力/力矩公式（补回题目力矩式漏印系数 $1\/2$）及悬浮 TM 静电刚度公式，明确并数值验证了悬浮电位随动正刚度修正项 $+C_(T T)(partial phi_T \/ partial xi)^2$（非对称驱动下忽略该项误差达 5.2%–23.2%）。提出稀疏激励下项数大减且误差严格为 *0.000%* 的精确稀疏力公式 $F_("sparse,exact")$；定量评估表明传统仅 TM–极板简化式在裸腔中高估静电力 12.7%–41.4%，平行板刚度解析式在平动方向偏高 19%–37%（$eta_k = 0.69$–$0.79$），且多通道刚度计算必须保留完整非对角交叉项。
+ *双方法交叉验证六自由度刚度与工程对标*：克服重划网格噪声与窄过渡带空气剪切伪影后，平滑固定网格虚位移法（349k）与独立麦克斯韦应力张量法（349k / 822k，网格加密变化仅 1.05%–3.43%）一致证实六自由度静电刚度全为负值；按天琴 50 mm 检验质量（2.45 kg）与 0.6 V 载波换算得敏感轴 $omega_x^2 approx -3.7 times 10^(-8) " s"^(-2)$，比非敏感轴低一个数量级，与 LISA Pathfinder 及天琴文献高度自洽；六路差分读出条件数 2.38、最大串扰 0.07%。
+ *未指明约束的物理影响明晰*：同面间距变动带来约 ±10% 刚度浮动；统一 A48 基准加装接地保护环后，边缘因子 $eta_C$ 骤降至 1.03–1.07、TM 总自电容达 33.71 pF（与题目幻灯片 17 极板示例还原值 33.68 pF 仅差 0.1%）、敏感轴刚度降低 49.0%；支撑板 $epsilon_r = 2.1$ 主要使极板背面对地自电容增加 44%–59%，对静电力与刚度影响小于 0.7%。

后续工作可进一步沿大位移行程提取非线性 $C(xi)$ 曲线，结合读出电路噪声模型开展大行程非线性解耦与场–路协同仿真。

// ===================== 参考文献（GB/T 7714-2015 规范） =====================
#heading(level: 1, numbering: none)[参考文献]

#set par(first-line-indent: 0pt, hanging-indent: 2em, leading: 0.8em, spacing: 0.42em)
#set text(size: 9.5pt)

[1] 谢处方, 饶克谨. 电磁场与电磁波[M]. 5版. 北京: 高等教育出版社, 2019.

[2] ESA Science & Technology. Latest LISA Pathfinder hardware is a little gem[EB/OL]. https://sci.esa.int/web/lisa-pathfinder/-/43744-latest-lisa-pathfinder-hardware-is-a-little-gem.

[3] BRANDT N, FICHTER W. Revised electrostatic model of the LISA Pathfinder inertial sensor[J]. Journal of Physics: Conference Series, 2009, 154: 012008.

[4] ARMANO M, AUDLEY H, AUGER G, et al. Charge-induced force noise on free-falling test masses: results from LISA Pathfinder[J]. Physical Review Letters, 2017, 118(17): 171101.

[5] WANG C, ZHANG C, LIU L, et al. Development and experimental investigation of a high-precision capacitive displacement transducer of the inertial sensor for TianQin[J]. Classical and Quantum Gravity, 2023, 40(20): 205010.

[6] LAN J, et al. High-precision capacitive displacement sensor for gravitational wave detection: sensitive probe modeling, analysis, and optimization[J]. IEEE Sensors Journal, 2024, 24(8): 12514-12527.

[7] TAN R, et al. High linearity and low crosstalk decoupling equation for a capacitive six degrees of freedom motion sensor[J]. Measurement, 2025, 256: 118288.

[8] YANG H, et al. Analysis, measurement, and optimization for displacement degree-of-freedom coupling of inertial reference sensor applying to spaceborne gravitational wave detection[J]. IEEE Sensors Journal, 2025, 25(17): 32831-32850.

// ===================== 附录 =====================
#set text(size: 10.5pt)
#set par(hanging-indent: 0pt, first-line-indent: 2em)
#heading(level: 1, numbering: none)[附录 A　工程数据文件与计算脚本索引]

#figure(
  kind: table,
  caption: [本课题配套计算脚本与核心数据文件清单],
  threelinetable(
    columns: (4.3fr, 6.5fr),
    align: (left, left),
    ([*文件相对路径*], [*主要内容与用途*]),
    [`计算脚本/build_model_A48.py`], [从零参数化构建 A48 / B48 / C48 三维 COMSOL 静电场模型],
    [`计算脚本/guard_ring_A48.py`], [统一 A48 基准接地保护环对照建模、电容矩阵与 MST 刚度求解],
    [`计算脚本/fixed_mesh_stiffness.py`], [平滑 $C^1$ 固定网格虚位移法（349k）与 MST（349k / 822k）验证],
    [`计算脚本/lisa_alignment_and_plots.py`], [LISA/天琴对标修正因子、随动项核验与 3 张科研插图生成],
    [`结果/01`–`04_*.csv`], [19×19 麦克斯韦矩阵、互电容矩阵、$C_("red")$ 及六自由度一阶导数],
    [`结果/06`–`14_*.md` / `.csv`], [六路通道、刚度收敛、理论误差、示例对齐、间距扫描与注入电压扫描],
    [`结果/15_A48保护环对照.npz` / `屏蔽变体对比.md`], [统一 A48 保护环（101 万单元）完整电容矩阵与六自由度刚度对照],
    [`结果/16_LISA文献对标与修正因子.md` / `.csv`], [边缘增强因子 $eta_C$、三维修正因子 $eta_k$、工程 $omega^2$ 与随动项实测],
    [`演示/六自由度探头交互演示.html`], [可离线浏览的交互式结果展示页面（结构、矩阵、刚度、通道）],
  ),
) <tab:appendix>
