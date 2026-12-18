# -*- coding: utf-8 -*-
"""
后处理：解析 COMSOL 输出的 19x19 电容矩阵，计算
  1) 悬浮 TM 的缩减电容矩阵 C_red（18x18）
  2) 六自由度虚位移导数 dC/dxi, d2C/dxi2
  3) 静电力 F、静电力矩 M、六自由度静电刚度 k
用法: python postprocess.py <stdout日志> [输出目录]
"""
import os, re, sys
import numpy as np

WS = r"J:\Jzhuomian\work\大三\电磁场\电磁场小组作业"

PLATE_NAMES = [
    "1  X1 感应(X+,y+)", "2  X2 感应(X+,y-)", "3  X3 感应(X-,y+)", "4  X4 感应(X-,y-)",
    "5  Y5 注入(Y+)", "6  Y6 注入(Y-)",
    "7  Y7 感应(Y+,z+)", "8  Y8 感应(Y+,z-)", "9  Y9 感应(Y-,z+)", "10 Y10 感应(Y-,z-)",
    "11 Z11 感应(Z+,y+)", "12 Z12 感应(Z+,y-)", "13 Z13 感应(Z-,y+)", "14 Z14 感应(Z-,y-)",
    "15 Z15 注入(Z+,y+)", "16 Z16 注入(Z+,y-)", "17 Z17 注入(Z-,y+)", "18 Z18 注入(Z-,y-)",
]
DOF = ["x", "y", "z", "rotx", "roty", "rotz"]
DELTA = {"x": 0.5e-3, "y": 0.5e-3, "z": 0.5e-3,
         "rotx": np.deg2rad(0.5), "roty": np.deg2rad(0.5), "rotz": np.deg2rad(0.5)}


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


def main():
    logfile = sys.argv[1] if len(sys.argv) > 1 else os.path.join(WS, "comsol_work", "suite3_stdout.log")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(WS, "结果")
    os.makedirs(out, exist_ok=True)
    mats = parse_matrices(logfile)
    print("parsed:", sorted(mats.keys()))
    if "nom" not in mats:
        print("ERROR: no nom"); return
    C0 = mats["nom"]
    np.savetxt(os.path.join(out, "01_麦克斯韦电容矩阵_19x19_pF.csv"), C0*1e12, delimiter=",",
               fmt="%.6f", header="Maxwell capacitance matrix [pF]; 1-18 plates, 19 TM", comments="")
    c = -C0.copy(); np.fill_diagonal(c, C0.sum(axis=1))
    np.savetxt(os.path.join(out, "02_互电容矩阵_19x19_pF.csv"), c*1e12, delimiter=",",
               fmt="%.6f", header="mutual capacitance c_ij [pF] (diag=self)", comments="")
    cred0 = reduced(C0)
    np.savetxt(os.path.join(out, "03_缩减电容矩阵C_red_18x18_pF.csv"), cred0*1e12, delimiter=",",
               fmt="%.6f", header="reduced C (TM floating) [pF]", comments="")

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
                       delimiter=",", fmt="%.6f", header=f"d2C_red/d{k}2", comments="")

    v_inj = np.zeros(18); v_inj[[4, 5, 14, 15, 16, 17]] = 1.0   # injection at 1 V
    v_all = np.ones(18)

    L = []
    L.append("# 敏感探头：电容矩阵、静电力与六自由度静电刚度\n")
    L.append("模型：COMSOL 6.3 三维静电场，几何见 `COMSOL模型/模型说明.md`；网格细化等级 3。")
    L.append("虚位移：平动 δ = 0.5 mm，转动 δ = 0.5°；13 个工况全部由源扫描得到 19×19 电容矩阵。\n")
    L.append("## 1. 标称位置 TM–极板互电容（pF）\n")
    L.append("| 极板 | 与 TM 互电容 |")
    L.append("|---|---|")
    for i in range(18):
        L.append(f"| {PLATE_NAMES[i]} | {-C0[i,18]*1e12:.4f} |")
    L.append(f"| **TM 自电容** | **{C0[18,18]*1e12:.3f}** |")
    L.append("\n各极板自电容见 `01_麦克斯韦电容矩阵_19x19_pF.csv` 对角元。\n")

    L.append("## 2. 静电力与静电力矩（完整公式 F_ξ = ½ φᵀ(∂C/∂ξ)φ）\n")
    L.append("工作电压：注入极板(5,6,15,16,17,18) 1 V，感应极板 0 V，TM 悬浮（按 V² 缩放）。\n")
    L.append("| 自由度 | ∂U/∂ξ = 力 F | 力矩 M |")
    L.append("|---|---|---|")
    Fv = {}
    for k in DOF:
        if k in d1:
            F = 0.5 * v_inj @ d1[k] @ v_inj
            Fv[k] = F
            unit = "N" if k in "xyz" else "N·m"
            L.append(f"| {k} | {F:.4e} {unit} | " + (f"{F:.4e} N·m" if k not in "xyz" else "—") + " |")
    L.append("")

    L.append("## 3. 六个自由度的静电刚度 k = −∂F/∂ξ\n")
    L.append("k = −½ φᵀ(∂²C/∂ξ²)φ（V=1 V 时的值，按 V² 缩放）。\n")
    L.append("| 自由度 | k（注入驱动 1 V） | k（全部极板 1 V） |")
    L.append("|---|---|---|")
    kres = {}
    for k in DOF:
        if k in d2:
            K1 = -0.5 * v_inj @ d2[k] @ v_inj
            K2 = -0.5 * v_all @ d2[k] @ v_all
            kres[k] = (K1, K2)
            L.append(f"| {k} | {K1:.4e} | {K2:.4e} |")
    L.append("")
    L.append("> 单位：平动 N/m，转动 N·m/rad。刚度符号为负表示静电力随偏离增大（静电负刚度），")
    L.append("> 实际系统需要闭环反馈稳定——这是静电悬浮/电容位移传感器的固有特性。\n")

    L.append("## 4. 一阶导数幅度（灵敏度）\n")
    L.append("| 自由度 | max\\|∂C/∂ξ\\| | 对应极板对 |")
    L.append("|---|---|---|")
    for k in DOF:
        if k in d1:
            M = np.abs(d1[k])*1e12
            i, j = np.unravel_index(np.argmax(M), M.shape)
            L.append(f"| {k} | {M[i,j]:.4e} | {PLATE_NAMES[i]} — {PLATE_NAMES[j]} |")
    L.append("")
    with open(os.path.join(out, "结果摘要.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("written", out)
    for k in DOF:
        if k in kres:
            print(k, "k1=", f"{kres[k][0]:.5e}", "k2=", f"{kres[k][1]:.5e}")


if __name__ == "__main__":
    main()
