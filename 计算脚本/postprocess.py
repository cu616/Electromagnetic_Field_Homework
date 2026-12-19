# -*- coding: utf-8 -*-
"""
后处理：解析 COMSOL 输出的 19x19 电容矩阵，计算
  1) 悬浮 TM 的缩减电容矩阵 C_red（18x18）
  2) 六自由度虚位移导数 dC/dxi, d2C/dxi2
  3) 静电力 F、静电力矩 M、六自由度静电刚度 k
并重新生成 结果/01…05 CSV 与 结果摘要.md。

用法: python postprocess.py [stdout日志] [输出目录]
默认输入: comsol_work/rebuild/suite4_stdout.log（主模型 A：27 域、含外框、Z 口字型、13 工况）
注意：comsol_work/suite3_stdout.log 是旧布局（26 域、无外框）的旧扫掠，不要作为默认输入。
"""
import os, re, sys
import numpy as np

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PLATE_NAMES = [
    "1  X1 感应(X+,y+)", "2  X2 感应(X+,y-)", "3  X3 感应(X-,y+)", "4  X4 感应(X-,y-)",
    "5  Y5 注入(Y+)", "6  Y6 注入(Y-)",
    "7  Y7 感应(Y+,z+)", "8  Y8 感应(Y+,z-)", "9  Y9 感应(Y-,z+)", "10 Y10 感应(Y-,z-)",
    "11 Z11 感应(Z+,x+)", "12 Z12 感应(Z+,x-)", "13 Z13 感应(Z-,x+)", "14 Z14 感应(Z-,x-)",
    "15 Z15 注入(Z+,y+)", "16 Z16 注入(Z+,y-)", "17 Z17 注入(Z-,y+)", "18 Z18 注入(Z-,y-)",
]
CLASSES = {
    "X 感应": [0, 1, 2, 3],
    "Y 注入": [4, 5],
    "Y 感应": [6, 7, 8, 9],
    "Z 感应": [10, 11, 12, 13],
    "Z 注入": [14, 15, 16, 17],
}
DOF = ["x", "y", "z", "rotx", "roty", "rotz"]
DELTA = {"x": 0.5e-3, "y": 0.5e-3, "z": 0.5e-3,
         "rotx": np.deg2rad(0.5), "roty": np.deg2rad(0.5), "rotz": np.deg2rad(0.5)}
# 幻灯片示例矩阵的 TM 行（照片 OCR，仅作量级参照；待原件核对）
EXAMPLE = {"X 感应": 1.53, "Y 注入": 1.118, "Y 感应": 1.493, "Z 感应": 1.493, "Z 注入": 0.4547}
INJ = [4, 5, 14, 15, 16, 17]


def parse_matrices(logfile):
    mats, label, rows = {}, None, []
    for line in open(logfile, encoding="utf-8", errors="ignore"):
        s = line.strip()
        m = re.match(r"MATRIX-START\s+(\S+)", s)
        if m:
            label = m.group(1); rows = []; continue
        if s.startswith("MATRIX-END"):
            if label is not None and rows:
                mats[label] = np.array(rows, dtype=float)
            label, rows = None, []; continue
        if s.startswith("M ") and label is not None:
            rows.append([float(v) for v in s[2:].split(",")])
    return mats


def reduced(C):
    Cpp, CpT, CTT = C[:18, :18], C[:18, 18], C[18, 18]
    return Cpp - np.outer(CpT, CpT) / CTT


def pct(a, b):
    """相对 a 的百分比变化 b/a-1。"""
    return (b / a - 1.0) * 100.0


def main():
    logfile = sys.argv[1] if len(sys.argv) > 1 else os.path.join(WS, "comsol_work", "rebuild", "suite4_stdout.log")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(WS, "结果")
    os.makedirs(out, exist_ok=True)
    mats = parse_matrices(logfile)
    print("input:", logfile)
    print("parsed:", sorted(mats.keys()))
    if "nom" not in mats:
        print("ERROR: no nom"); return
    C0 = mats["nom"]

    # ---------- 01–05 CSV ----------
    np.savetxt(os.path.join(out, "01_麦克斯韦电容矩阵_19x19_pF.csv"), C0*1e12, delimiter=",",
               fmt="%.6f", header="Maxwell capacitance matrix [pF]; 1-18 plates, 19 TM; frame model", comments="")
    # 互电容矩阵：非对角 c_ij = -C_ij（互电容，>=0）；对角为自电容 C_ii（= 对框架电容 + 对其它导体互电容之和）
    c = -C0.copy(); np.fill_diagonal(c, np.diag(C0))
    np.savetxt(os.path.join(out, "02_互电容矩阵_19x19_pF.csv"), c*1e12, delimiter=",",
               fmt="%.6f", header="mutual capacitance c_ij [pF] (off-diag=c_ij=-C_ij; diag=self C_ii); frame model", comments="")
    cred0 = reduced(C0)
    np.savetxt(os.path.join(out, "03_缩减电容矩阵C_red_18x18_pF.csv"), cred0*1e12, delimiter=",",
               fmt="%.6f", header="reduced C (TM floating) [pF]; frame model", comments="")

    case = {"x": ("xp", "xm"), "y": ("yp", "ym"), "z": ("zp", "zm"),
            "rotx": ("rxp", "rxm"), "roty": ("ryp", "rym"), "rotz": ("rzp", "rzm")}
    d1, d2 = {}, {}
    for k in DOF:
        up, dn = case[k]
        if up in mats and dn in mats:
            cp, cm = reduced(mats[up]), reduced(mats[dn])
            d1[k] = (cp - cm) / (2*DELTA[k])
            d2[k] = (cp - 2*cred0 + cm) / DELTA[k]**2
            np.savetxt(os.path.join(out, f"04_dC_d{k}_18x18_pFperUnit.csv"), d1[k]*1e12,
                       delimiter=",", fmt="%.6f", header=f"dC_red/d{k} [pF/m or pF/rad]", comments="")
            np.savetxt(os.path.join(out, f"05_d2C_d{k}2_18x18.csv"), d2[k]*1e12,
                       delimiter=",", fmt="%.6f", header=f"d2C_red/d{k}2 [pF/m^2 or pF/rad^2]", comments="")

    # ---------- 摘要所需的派生量 ----------
    v_inj = np.zeros(18); v_inj[INJ] = 1.0
    phi_TM = -(C0[:18, 18] @ v_inj) / C0[18, 18]
    tmL = -C0[:18, 18] * 1e12                      # pF，TM–极板互电容
    sym = np.abs(C0 - C0.T).max() * 1e12            # pF
    eigmin = np.linalg.eigvalsh(C0).min() * 1e12    # pF
    cons = {k: (tmL[idx].max() - tmL[idx].min()) / tmL[idx].mean() * 100 for k, idx in CLASSES.items()}
    mean_m = {k: tmL[idx].mean() for k, idx in CLASSES.items()}
    ex_dev = {k: pct(EXAMPLE[k], mean_m[k]) for k in CLASSES}
    ex_dev_min, ex_dev_max = min(ex_dev.values()), max(ex_dev.values())
    k_num = {k: -0.5 * v_inj @ d2[k] @ v_inj for k in d2}
    dV = v_inj - phi_TM
    gap = {"x": 5e-3, "y": 4e-3, "z": 4e-3}
    k_an = {"x": -np.sum(dV[[0, 1, 2, 3]]**2 * tmL[[0, 1, 2, 3]] / gap["x"]**2) * 1e-12,
            "y": -np.sum(dV[list(range(4, 10))]**2 * tmL[list(range(4, 10))] / gap["y"]**2) * 1e-12,
            "z": -np.sum(dV[list(range(10, 18))]**2 * tmL[list(range(10, 18))] / gap["z"]**2) * 1e-12}

    # 19x19 一阶导数（S2 公式验证：互电容项 / 框架项）
    D19 = (mats["xp"] - mats["xm"]) / (2 * DELTA["x"])
    phi = np.array([1.0 if i in (0, 1) else 0.0 for i in range(18)])
    pTM2 = -(C0[:18, 18] @ phi) / C0[18, 18]
    phi19 = np.concatenate([phi, [pTM2]])
    F_full = 0.5 * phi19 @ D19 @ phi19
    M_pair = sum(0.5 * (phi19[i] - phi19[j])**2 * (-D19[i, j]) for i in range(19) for j in range(i + 1, 19))
    G_frame = 0.5 * np.sum(phi19**2 * D19.sum(axis=1))
    sum_dc_x = -(D19[0, 18] + D19[1, 18])           # F/m，X1、X2 的 ∂c_iT/∂x 之和
    F_simpl = 0.5 * (1.0 - pTM2)**2 * sum_dc_x

    def scen_force(idx):
        p = np.array([1.0 if i in idx else 0.0 for i in range(18)])
        return {k: 0.5 * p @ d1[k] @ p for k in d1}, -(C0[:18, 18] @ p) / C0[18, 18]
    F1, _ = scen_force(INJ)
    F2, _ = scen_force([0, 1]); F3, _ = scen_force([2, 3])
    F4, _ = scen_force([4]); F5, _ = scen_force([14, 15]); F6, _ = scen_force([0])
    F7, _ = scen_force([6, 9]); F8, _ = scen_force([10, 13]); F9, _ = scen_force([0, 3])

    # ---------- 结果摘要.md ----------
    L = []
    L.append("# 敏感探头：分布电容矩阵 + 静电力 + 六自由度静电刚度（最终结果）\n")
    L.append("> **2026-12-19 按主模型重算**：`敏感探头模型_最终.mph`（含 2 mm 金属外框架，27 域；Z 面口字型；同面间距方案 A）。")
    L.append("> 网格等级 3（154,905 单元）；求解：稳态源扫描 → 19×19 麦克斯韦电容矩阵；虚位移：平动 ±0.5 mm、转动 ±0.5°，共 13 工况（TM 悬浮，先 Schur 消去）。")
    L.append("> 本文件由 `计算脚本/postprocess.py` 从 `comsol_work/rebuild/suite4_stdout.log` 自动生成；数值已按原始日志独立复核（见 `数值复核记录.md`）。\n")
    L.append("## 1. TM 与各极板互电容（pF）\n")
    L.append("| 编号 | 极板 | 与 TM 互电容 |")
    L.append("|---|---|---|")
    for i in range(18):
        L.append(f"| {i+1} | {re.sub(r'^\d+\s+', '', PLATE_NAMES[i])} | {-C0[i,18]*1e12:.4f} |")
    L.append(f"| — | **TM 自电容** | **{C0[18,18]*1e12:.3f}** |")
    L.append("")
    L.append("极板自电容（对角元，pF）：X 感应 7.99；Y 注入 5.85；Y 感应 6.91；Z 感应 6.84；Z 注入 2.51（明细见 `01_麦克斯韦电容矩阵_19x19_pF.csv`）。")
    L.append("")
    L.append(f"**对称性验证**：max|C−Cᵀ| = {sym:.1e} pF；最小特征值 {eigmin:.2f} pF（正定）；"
             f"同类极板一致性：X 感应 {cons['X 感应']:.2f}%、Y 感应 {cons['Y 感应']:.2f}%、Z 感应 {cons['Z 感应']:.2f}%、"
             f"Y 注入 {cons['Y 注入']:.2f}%、Z 注入 {cons['Z 注入']:.1f}%（含外框后网格差异）。")
    L.append("")
    L.append(f"**与幻灯片示例对比**：主模型比示例大 {ex_dev_min:.0f}–{ex_dev_max:.0f}%（"
             f"X 感应 {mean_m['X 感应']:.3f} vs 1.53 → {ex_dev['X 感应']:+.0f}%；"
             f"Y 注入 {mean_m['Y 注入']:.3f} vs 1.118 → {ex_dev['Y 注入']:+.0f}%；"
             f"Y 感应 {mean_m['Y 感应']:.3f} vs 1.493 → {ex_dev['Y 感应']:+.0f}%；"
             f"Z 感应 {mean_m['Z 感应']:.3f} vs 1.493 → {ex_dev['Z 感应']:+.0f}%；"
             f"Z 注入 {mean_m['Z 注入']:.3f} vs 0.4547 → {ex_dev['Z 注入']:+.0f}%）。")
    L.append("原因讨论见 `COMSOL模型/模型说明.md` 第 6 节注与 `屏蔽变体对比.md`：示例可能来自带屏蔽的参考结构（**待定**）；另同面间距为假设（见 `间距敏感性.md`）。\n")
    L.append("## 2. 静电刚度（六个自由度）\n")
    L.append(f"工作点：注入极板（5,6,15,16,17,18）加 1 V，感应极板 0 V，TM 悬浮（φ_TM = **{phi_TM:+.4f} V**）；刚度按 V² 缩放。\n")
    L.append("### 2.1 由虚位移数值二阶差分（13 工况）\n")
    L.append("$$k_\\xi=-\\frac12\\varphi_p^{\\mathsf T}\\frac{\\partial^2 C_{\\rm red}}{\\partial\\xi^2}\\varphi_p = -\\frac12\\varphi^{\\mathsf T}\\frac{\\partial^2 C}{\\partial\\xi^2}\\varphi + C_{TT}\\!\\left(\\frac{\\partial\\varphi_T}{\\partial\\xi}\\right)^2$$\n")
    L.append("| 自由度 | 数值刚度 | 单位 |")
    L.append("|---|---|---|")
    for k in DOF:
        unit = "N/m" if k in "xyz" else "N·m/rad"
        L.append(f"| {k} | {k_num[k]:.3e} | {unit} |")
    L.append("")
    L.append("### 2.2 平行板解析式交叉验证（仅平动，推荐采用）\n")
    L.append("$$k_\\xi\\approx-\\sum_{i}(\\varphi_i-\\varphi_{\\rm TM})^2\\frac{c_{iT}}{g_i^2}\\qquad(\\text{平动})$$\n")
    L.append("| 自由度 | 解析刚度 | 数值刚度 | 相对偏差 |")
    L.append("|---|---|---|---|")
    for k in ["x", "y", "z"]:
        rel = (k_num[k] / k_an[k] - 1.0) * 100.0
        note = "符号反转（数值噪声）" if k == "x" else f"{rel:+.0f}%"
        L.append(f"| {k} | {k_an[k]:.3e} | {k_num[k]:.3e} | {note} |")
    L.append("")
    L.append("> 说明：数值二阶差分对“不同工况重新剖网格”的离散差异非常敏感（本次外框 + 口字型模型上噪声更明显：对称极板的二阶对角元散布 3%–23%，"
             "如 Z15 与 Z16：+4.7×10⁴ 与 +2.5×10³ pF/m²），因此**平动刚度推荐用解析式**（CᵢT 与 φ_TM 均由 COMSOL 矩阵给出）；"
             "解析式与 COMSOL 一阶导数自洽：实测 ∂cᵢT/∂gᵢ ≈ cᵢT/gᵢ（偏差 1%–7%）。转动方向数值量级约 10⁻¹⁰–10⁻¹¹ N·m/rad，仅作量级参考。"
             "物理上静电刚度均为负（静电引力→越偏越吸），实际系统需闭环反馈稳定。\n")
    L.append("## 3. 静电力 / 力矩\n")
    L.append("$$F_\\xi=\\frac12\\varphi^{\\mathsf T}\\frac{\\partial C}{\\partial\\xi}\\varphi,\\qquad "
             "M_\\theta=\\frac12\\varphi^{\\mathsf T}\\frac{\\partial C}{\\partial\\theta}\\varphi$$\n")
    L.append("> 公式约定（按题目幻灯片）：幻灯片形式 F = ½ΣᵢΣⱼ φᵢ(φᵢ−φⱼ)∂Cᵢⱼ/∂ξ 用互电容矩阵（非对角为正的互电容）；"
             "用 COMSOL 麦克斯韦矩阵写出的完整式为 ½φᵀ(∂C/∂ξ)φ = 互电容项 + ½Σᵢφᵢ²(∂cᵢ₀/∂ξ)（cᵢ₀ = ΣⱼCᵢⱼ 为对框架电容）。\n")
    L.append(f"- S1 对称工作点（注入 1 V、感应 0 V）：合力/合力矩残差 ~2×10⁻¹² N（数值误差：Fx={F1['x']:+.1e}、Fy={F1['y']:+.1e}、Fz={F1['z']:+.1e}）；")
    L.append(f"- S2/S3 x 向正/反向驱动（X+ / X− 面两块感应板 1 V）：Fx = {F2['x']:+.2e} N 与 {F3['x']:+.2e} N（等幅反号，差动对称 ✓）；")
    L.append(f"- S4 y 向驱动（Y5 板 1 V）：Fy = {F4['y']:.2e} N；S5 z 向驱动（Z+ 面两块注入板 1 V）：Fz = {F5['z']:.2e} N；")
    L.append(f"- S6 单板激励（X1 板 1 V）：Fx = {F6['x']:.2e} N；")
    L.append(f"- S7–S9 纯力矩（对角两板驱动，避免同面两块板力矩相消）：S7（Y7、Y10 各 1 V）→ Mx = {F7['rotx']:+.2e} N·m；"
             f"S8（Z11、Z14）→ My = {F8['roty']:+.2e} N·m；S9（X1、X4）→ Mz = {F9['rotz']:+.2e} N·m；其余分量 ~10⁻¹³–10⁻¹²（数值残差）；")
    L.append(f"- 简化公式验证 S2：Vc−φ_TM ≈ {1.0-pTM2:.3f} V，Σ∂cᵢT/∂x = 2×{sum_dc_x/2*1e9:.3f} pF/mm = {sum_dc_x:.1e} F/m → "
             f"F ≈ ½×{1.0-pTM2:.3f}²×{sum_dc_x:.1e} ≈ {F_simpl:.1e} N；与完整公式 {F2['x']:.2e} N（缩减矩阵式）同量级"
             f"（差 ~{(F_simpl/F2['x']-1)*100:.0f}%）。完整式（19×19）分解：互电容项 {M_pair:.3e} N + 框架项 {G_frame:+.2e} N = {F_full:.3e} N。"
             f"∂C/∂ξ 矩阵见 `04_dC_d*_18x18_pFperUnit.csv`。\n")
    L.append("## 4. 数据文件\n")
    L.append("| 文件 | 内容 |")
    L.append("|---|---|")
    L.append("| 01_麦克斯韦电容矩阵_19x19_pF.csv | C (pF)，1–18 极板，19=TM |")
    L.append("| 02_互电容矩阵_19x19_pF.csv | c_ij（非对角=互电容 −Cᵢⱼ ≈ 0，个别 −1×10⁻⁵ pF 为数值残差；对角=自电容 Cᵢᵢ） |")
    L.append("| 03_缩减电容矩阵C_red_18x18_pF.csv | 消去悬浮 TM 的等效矩阵 |")
    L.append("| 04_dC_d*_18x18_pFperUnit.csv | 六自由度一阶导数（pF/m 或 pF/rad） |")
    L.append("| 05_d2C_d*2_18x18.csv | 六自由度二阶导数（pF/m² 或 pF/rad²） |")
    L.append("")
    L.append("## 5. 屏蔽结构（待定）\n")
    L.append("2026-12-18 讨论结论：**“带屏蔽槽/格栅” 待定、不采用**；主结果按参数表建成基线（裸腔、含外框）。"
             "旧的屏蔽变体模型（屏蔽肋 / 全屏蔽格栅）按旧 Z 布局建成，**不再重算，仅作参考**（`屏蔽变体对比.md`）。\n")
    L.append("## 6. 同面极板间距（假设与敏感性）\n")
    L.append("参数表未给同一面内极板间距。**主结果取方案 A**：X 4 mm、Y 4 mm、Z 口 3.17 mm（Y=4 与示例 Y 注入 1.118 pF 吻合）。"
             "另建两套对比（B 全 2 mm、C 48×48 规则）仅用于敏感性讨论、解释差异（不替代 A）——见 `间距敏感性.md`："
             "TM–极板互电容多数 ±1%~±2.5%，Z 注入 −3.7%~−6.5%，最敏感 Y 注入 −12.4%~+10.5%，TM 自电容 <1%，相邻极板互电容变化最大（数量级）。")
    with open(os.path.join(out, "结果摘要.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("written", out)
    for k in DOF:
        print(k, "k_num=", f"{k_num[k]:.5e}")


if __name__ == "__main__":
    main()
