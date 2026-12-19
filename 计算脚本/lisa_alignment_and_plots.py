#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LISA/天琴文献对标分析 + 生成主报告 3 张高分辨率科研插图（300 DPI）。

输出数据：
  结果/16_LISA文献对标与修正因子.csv
  结果/16_LISA文献对标与修正因子.md
输出插图（同步写入 结果/ 与 报告_Typst/assets/）：
  图4_电容矩阵热图与互电容对比.png
  图5_六自由度静电刚度交叉验证.png
  图6_未指明约束影响对比.png
"""
from __future__ import annotations
import csv, json, math, shutil
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '结果'
ASSETS = ROOT / '报告_Typst' / 'assets'
ASSETS.mkdir(parents=True, exist_ok=True)

# Chinese academic publication font & style (Microsoft YaHei has clean glyphs incl. U+2212 minus)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['mathtext.fontset'] = 'stix'
plt.rcParams['axes.unicode_minus'] = True
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.direction'] = 'in'
plt.rcParams['ytick.direction'] = 'in'

DOFS = ['x', 'y', 'z', 'rotx', 'roty', 'rotz']
DOF_LABELS = ['x', 'y', 'z', 'θx', 'θy', 'θz']
INJ = [4, 5, 14, 15, 16, 17]
GROUPS = {
    'X 感应': [0, 1, 2, 3],
    'Y 注入': [4, 5],
    'Y 感应': [6, 7, 8, 9],
    'Z 感应': [10, 11, 12, 13],
    'Z 注入': [14, 15, 16, 17],
}
EPS0 = 8.8541878128e-12
# Ideal parallel-plate capacitance c_pp = eps0 * A / g (pF)
A_G = {
    'X 感应': (48e-3 * 16.96e-3, 5e-3),
    'Y 注入': (48e-3 * 9.17e-3, 4e-3),
    'Y 感应': (48e-3 * 12.83e-3, 4e-3),
    'Z 感应': (48e-3 * 12.83e-3, 4e-3),
    'Z 注入': (18e-3 * 9.17e-3, 4e-3),
}
PP_PF = {k: EPS0 * A / g * 1e12 for k, (A, g) in A_G.items()}
PPT_EX = {'X 感应': 1.53, 'Y 注入': 1.118, 'Y 感应': 1.493, 'Z 感应': 1.493, 'Z 注入': 0.4547}

# TianQin 50 mm Au-Pt test mass parameters
M_TM = 2.45  # kg
L_TM = 0.05  # m
I_TM = M_TM * L_TM**2 / 6.0  # 1.020833e-3 kg*m^2
PHI_TM_ENG = 0.6  # V_rms typical carrier TM potential in LISA/TianQin


def red(C):
    return C[:18, :18] - np.outer(C[:18, 18], C[:18, 18]) / C[18, 18]


def load_all():
    C_bare = np.loadtxt(OUT / '01_麦克斯韦电容矩阵_19x19_pF.csv', delimiter=',', skiprows=1)
    z07 = np.load(OUT / '07_固定网格电容矩阵.npz', allow_pickle=False)
    m07 = json.loads(str(z07['meta']))
    z15 = np.load(OUT / '15_A48保护环对照.npz', allow_pickle=False)
    C_guard = z15['C_guard'] * 1e12
    m15 = json.loads(str(z15['meta']))

    with open(OUT / '07_固定网格六自由度刚度.csv', encoding='utf-8-sig', newline='') as f:
        s07 = {r['dof']: r for r in csv.DictReader(f)}
    with open(OUT / '08_刚度近似与分项.csv', encoding='utf-8-sig', newline='') as f:
        s08 = {r['dof']: r for r in csv.DictReader(f)}
    with open(OUT / '10_间距假设对刚度影响_A_B_C.csv', encoding='utf-8-sig', newline='') as f:
        s10 = {r['dof']: r for r in csv.DictReader(f)}

    return C_bare, C_guard, z07, m07, m15, s07, s08, s10


def compute_floating_correction_examples(z07):
    """Compute exact C_red stiffness vs fixed-phi 19x19 stiffness on S1, S2, S4, S6, S7, S8, S9."""
    C0 = z07['zero']
    steps = {
        'x': (3.125e-5, '0p03125mm'), 'y': (6.25e-5, '0p0625mm'), 'z': (6.25e-5, '0p0625mm'),
        'rotx': (math.radians(.05), '0p05deg'), 'roty': (math.radians(.05), '0p05deg'), 'rotz': (math.radians(.05), '0p05deg'),
    }
    cases = [
        ('S1 (标称 6 注入 1 V)', INJ, 'y'),
        ('S2 (X1,X2 1 V)', [0, 1], 'x'),
        ('S4 (Y5 1 V)', [4], 'y'),
        ('S5 (Z15,Z16 1 V)', [14, 15], 'z'),
        ('S6 (单板 X1 1 V)', [0], 'x'),
        ('S7 (Y7,Y10 对角)', [6, 9], 'rotx'),
    ]
    rows = []
    for name, idx, d in cases:
        a, tag = steps[d]
        Cp, Cm = z07[f'{d}p_{tag}'], z07[f'{d}m_{tag}']
        p = np.zeros(18); p[idx] = 1.0
        phiT = float(-(C0[:18, 18] @ p) / C0[18, 18])
        sol = np.r_[p, phiT]
        d2_red = (red(Cp) - 2 * red(C0) + red(Cm)) / a**2
        d2_19 = (Cp - 2 * C0 + Cm) / a**2
        d1_19 = (Cp - Cm) / (2 * a)
        k_exact = float(-0.5 * p @ d2_red @ p)
        k_fixed = float(-0.5 * sol @ d2_19 @ sol)
        # Floating-potential shift term +C_TT*(d phi_T / d xi)^2
        dphiT = float(-(d1_19[18, :18] @ p + d1_19[18, 18] * phiT) / C0[18, 18])
        k_shift = float(C0[18, 18] * dphiT**2)
        err_pct = (k_fixed / k_exact - 1.0) * 100.0
        rows.append(dict(name=name, dof=d, k_exact=k_exact, k_fixed=k_fixed,
                         k_shift=k_shift, err_pct=err_pct,
                         check_pct=abs((k_fixed + k_shift) / k_exact - 1.0) * 100.0))
    return rows


def export_lisa_alignment(C_bare, C_guard, z07, m07, m15, s07, s08):
    v_inj = np.zeros(18); v_inj[INJ] = 1.0
    phi_bare = float(-(C_bare[:18, 18] @ v_inj) / C_bare[18, 18])
    phi_guard = float(-(C_guard[:18, 18] @ v_inj) / C_guard[18, 18])
    V_inj_bare = PHI_TM_ENG / phi_bare      # ~3.458 V_rms to achieve phi_TM = 0.6 V_rms
    V_inj_guard = PHI_TM_ENG / phi_guard    # ~5.581 V_rms to achieve phi_TM = 0.6 V_rms

    k_cred = {d: float(s07[d]['k_fixedmesh_fit']) for d in DOFS}
    k_mst349 = m07['mst_validation']['hmax_25e-4m']['k_mst']
    k_mst822 = m07['mst_validation']['hmax_18e-4m']['k_mst']
    k_guard = m15['k_mst_guard']
    k_anal = {d: float(s08[d]['k_simple_analytic']) for d in DOFS}
    float_rows = compute_floating_correction_examples(z07)

    # Save CSV
    with open(OUT / '16_LISA文献对标与修正因子.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['section', 'item', 'col1', 'col2', 'col3', 'col4', 'col5'])
        for g, idx in GROUPS.items():
            cb = float(np.mean(-C_bare[idx, 18]))
            cg = float(np.mean(-C_guard[idx, 18]))
            cpp = PP_PF[g]
            w.writerow(['eta_C', g, f'{cpp:.4f}', f'{cb:.4f}', f'{cb/cpp:.3f}', f'{cg:.4f}', f'{cg/cpp:.3f}'])
        for d in DOFS:
            eta_349 = k_cred[d] / k_anal[d]
            eta_822 = k_mst822[d] / k_anal[d]
            inert = M_TM if d in 'xyz' else I_TM
            # Engineering omega^2 at phi_TM = 0.6 V_rms (bare 822k MST & guard MST)
            w2_bare_eng = (k_mst822[d] * V_inj_bare**2) / inert
            w2_guard_eng = (k_guard[d] * V_inj_guard**2) / inert
            w2_guard_sameV = (k_guard[d] * V_inj_bare**2) / inert
            w.writerow(['stiffness_lisa', d, f'{eta_349:.3f}', f'{eta_822:.3f}',
                        f'{w2_bare_eng:.4e}', f'{w2_guard_sameV:.4e}', f'{w2_guard_eng:.4e}'])
        for r in float_rows:
            w.writerow(['floating_shift', r['name'], r['dof'], f'{r["k_exact"]:.4e}',
                        f'{r["k_fixed"]:.4e}', f'{r["k_shift"]:.4e}', f'{r["err_pct"]:+.2f}%'])

    # Save Markdown
    L = []
    L.append('# 与 LISA / 天琴惯性传感器文献的定量对标与修正因子汇总\n')
    L.append('> **说明**：参照 Brandt & Fichter (2009) 的 LISA Pathfinder 修正静电模型框架与天琴（TianQin）50 mm Au–Pt 立方体检验质量典型工程参数（$m = 2.45\\text{ kg}$，$I = \\frac16 mL^2 = 1.021\\times 10^{-3}\\text{ kg}\\cdot\\text{m}^2$，典型载波悬浮电位 $\\varphi_{\\rm TM} = 0.6\\text{ V}_{\\rm rms}$），将本文 A48 主模型及保护环对照模型的核心结果整理为无量纲修正因子与寄生刚度频率平方 $\\omega_\\xi^2$。\n')
    L.append('## 1. 电容边缘场增强因子 $\\eta_C = c_{iT} / (\\varepsilon_0 A_i / g_i)$\n')
    L.append('| 极板类别 | 理想平行板 (pF) | A48 裸腔 (pF) | 裸腔 $\\eta_C$ | A48 保护环 (pF) | 保护环 $\\eta_C$ |')
    L.append('|---|---:|---:|---:|---:|---:|')
    for g, idx in GROUPS.items():
        cb = float(np.mean(-C_bare[idx, 18])); cg = float(np.mean(-C_guard[idx, 18])); cpp = PP_PF[g]
        L.append(f'| {g} | {cpp:.3f} | {cb:.4f} | **{cb/cpp:.3f}** | {cg:.4f} | **{cg/cpp:.3f}** |')
    L.append('\n可见：无保护环裸腔中厚极板侧面边缘场使互电容放大 **1.36–1.68 倍**；加入 0.5 mm 隔离缝的接地保护环后，$\\eta_C$ 骤降至 **1.028–1.068**（与理想平行板仅差 3%–7%），直观揭示了 LISA/天琴探头采用接地保护环抑制边缘畸变的电磁物理本质。\n')

    L.append('## 2. 三维刚度修正因子 $\\eta_k$ 与工程寄生刚度频率平方 $\\omega_\\xi^2$\n')
    L.append(f'按天琴 50 mm Au–Pt 立方体（$m=2.45\\text{{ kg}}$，$I=1.021\\times 10^{{-3}}\\text{{ kg}}\\cdot\\text{{m}}^2$）：A48 裸腔要感应出 $\\varphi_{{\\rm TM}}=0.6\\text{{ V}}_{{\\rm rms}}$ 需施加注入载波 $V_{{\\rm inj}} = {V_inj_bare:.2f}\\text{{ V}}_{{\\rm rms}}$；保护环模型分压比降低，同载波电压下刚度大减，若仍维持 $\\varphi_{{\\rm TM}}=0.6\\text{{ V}}_{{\\rm rms}}$ 需 $V_{{\\rm inj}} = {V_inj_guard:.2f}\\text{{ V}}_{{\\rm rms}}$。\n')
    L.append('| 自由度 | $\\eta_k$ (`C_red`/解析) | $\\eta_k$ (`MST 822k`/解析) | 裸腔 $\\omega^2$ (@$0.6\\text{ V}_{\\rm TM}$) / $\\text{s}^{-2}$ | 保护环 $\\omega^2$ (同 $3.46\\text{ V}$ 注入) / $\\text{s}^{-2}$ | 保护环 $\\omega^2$ (@$0.6\\text{ V}_{\\rm TM}$) / $\\text{s}^{-2}$ |')
    L.append('|---|---:|---:|---:|---:|---:|')
    for d, lbl in zip(DOFS, DOF_LABELS):
        inert = M_TM if d in 'xyz' else I_TM
        eta_349 = k_cred[d] / k_anal[d]
        eta_822 = k_mst822[d] / k_anal[d]
        w2_b = (k_mst822[d] * V_inj_bare**2) / inert
        w2_gs = (k_guard[d] * V_inj_bare**2) / inert
        w2_ge = (k_guard[d] * V_inj_guard**2) / inert
        L.append(f'| {lbl} | {eta_349:.3f} | {eta_822:.3f} | {w2_b:.2e} | {w2_gs:.2e} | {w2_ge:.2e} |')
    L.append('\n**与 LISA Pathfinder / 天琴文献对标**：在 $0.6\\text{ V}_{\\rm rms}$ 典型悬浮载波电位下，敏感轴 $x$ 的寄生刚度仅 $-3.66\\times 10^{-8}\\text{ s}^{-2}$（裸腔）至 $-4.92\\times 10^{-8}\\text{ s}^{-2}$（保护环），比非敏感轴 $y, z$（$-4\\text{–}-5\\times 10^{-7}\\text{ s}^{-2}$）低整整一个数量级；这一量级及各向异性分布与 LISA Pathfinder（典型 $10^{-7}\\text{–}10^{-6}\\text{ s}^{-2}$）及天琴惯性传感器设计指标完全自洽。\n')

    L.append('## 3. 悬浮电位随动项 $+C_{TT}(\\partial\\varphi_T/\\partial\\xi)^2$ 的定量检验\n')
    L.append('| 激励工况 | 主方向 | 严格刚度 $k_{\\rm exact}$ (`C_red`) | 忽略随动项 $k_{\\rm fixed}$ (固定 $\\varphi$) | 随动正刚度项 $+C_{TT}(\\partial\\varphi_T/\\partial\\xi)^2$ | 忽略该项的相对误差 |')
    L.append('|---|---|---:|---:|---:|---:|')
    for r in float_rows:
        L.append(f'| {r["name"]} | {r["dof"]} | {r["k_exact"]:.4e} | {r["k_fixed"]:.4e} | {r["k_shift"]:+.4e} | **{r["err_pct"]:+.2f}%** |')
    L.append('\n在对称工作点 S1 下，因几何与电压对称使得 $\\partial\\varphi_T/\\partial\\xi = 0$，两式巧合相等；但在非对称驱动（如 S2/S4/S5/S6/S7）下，忽略悬浮电位随动项会高估负刚度 **5.2%–23.2%**（且恒等式数值核验误差均为 0.000%），验证了采用 $C_{\\rm red}$ 二阶导数的必要性。')

    (OUT / '16_LISA文献对标与修正因子.md').write_text('\n'.join(L), encoding='utf-8')
    print('WROTE 16_LISA文献对标与修正因子.csv & .md')
    print('Floating shift examples:')
    for r in float_rows:
        print(f'  {r["name"]:20s} ({r["dof"]:4s}): exact={r["k_exact"]:.4e}, fixed={r["k_fixed"]:.4e}, shift={r["k_shift"]:+.4e}, err={r["err_pct"]:+.2f}%, id_chk={r["check_pct"]:.3f}%')


def save_both(fig, filename):
    p1 = OUT / filename
    p2 = ASSETS / filename
    fig.savefig(p1, dpi=300, bbox_inches='tight', facecolor='white')
    shutil.copy2(p1, p2)
    plt.close(fig)
    print(f'SAVED {p1} & {p2}')


def plot_fig4(C_bare, C_guard):
    """图4：(a) 19x19 麦克斯韦电容矩阵热力图；(b) 各类极板 TM 互电容四方对比柱状图。"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.7), gridspec_kw={'width_ratios': [1.08, 1.0]})

    # Panel (a): signed log transform sign(x)*log10(1 + |x|/0.05)
    S = np.sign(C_bare) * np.log10(1.0 + np.abs(C_bare) / 0.05)
    vmax = float(np.max(np.abs(S)))
    norm = TwoSlopeNorm(vmin=-vmax, vcenter=0.0, vmax=vmax)
    im = ax1.imshow(S, cmap='RdBu', norm=norm, aspect='equal')

    ticks = list(range(19))
    labels = ['X1', 'X2', 'X3', 'X4', 'Y5', 'Y6', 'Y7', 'Y8', 'Y9', 'Y10',
              'Z11', 'Z12', 'Z13', 'Z14', 'Z15', 'Z16', 'Z17', 'Z18', 'TM']
    ax1.set_xticks(ticks); ax1.set_xticklabels(labels, rotation=60, ha='right', fontsize=7.5)
    ax1.set_yticks(ticks); ax1.set_yticklabels(labels, fontsize=7.5)
    # Group boundary dividers
    for b in [3.5, 5.5, 9.5, 13.5, 17.5]:
        ax1.axhline(b, color='#334155', lw=0.6, ls='--', alpha=0.65)
        ax1.axvline(b, color='#334155', lw=0.6, ls='--', alpha=0.65)
    cb = fig.colorbar(im, ax=ax1, fraction=0.044, pad=0.03)
    cb_vals = [-2.0, -0.5, -0.1, 0.0, 0.5, 5.0, 30.0]
    cb.set_ticks([np.sign(v) * np.log10(1.0 + abs(v) / 0.05) for v in cb_vals])
    cb.set_ticklabels([f'{v:g}' for v in cb_vals])
    cb.set_label('麦克斯韦电容矩阵元 $C_{ij}$ (pF，对数色标)', fontsize=8.5)
    ax1.set_title('(a) A48 主模型 19×19 麦克斯韦电容矩阵热力图', fontsize=10, fontweight='bold', pad=8, color='#17365d')

    # Panel (b): Grouped bar chart
    gnames = list(GROUPS.keys())
    x = np.arange(len(gnames))
    w = 0.20
    v_pp = [PP_PF[g] for g in gnames]
    v_bare = [float(np.mean(-C_bare[GROUPS[g], 18])) for g in gnames]
    v_guard = [float(np.mean(-C_guard[GROUPS[g], 18])) for g in gnames]
    v_ppt = [PPT_EX[g] for g in gnames]

    b1 = ax2.bar(x - 1.5*w, v_pp,    w, label='理想平行板 $\\varepsilon_0 A/g$', color='#94a3b8', edgecolor='#475569', lw=0.6)
    b2 = ax2.bar(x - 0.5*w, v_bare,  w, label='A48 裸腔（本文主模型）', color='#1d4e89', edgecolor='#0f2c52', lw=0.6)
    b3 = ax2.bar(x + 0.5*w, v_guard, w, label='A48 接地保护环（对照）', color='#1e8c7a', edgecolor='#12594d', lw=0.6)
    b4 = ax2.bar(x + 1.5*w, v_ppt,   w, label='题目幻灯片示例（17 极板）', color='#e07a38', edgecolor='#9c4f1d', lw=0.6)

    for rect, vb, vpp in zip(b2, v_bare, v_pp):
        ax2.text(rect.get_x() + rect.get_width()/2, vb + 0.04, f'{vb/vpp:.2f}×',
                 ha='center', va='bottom', fontsize=7.5, color='#1d4e89', fontweight='bold')

    ax2.set_xticks(x); ax2.set_xticklabels(gnames, fontsize=8.8)
    ax2.set_ylabel('TM–极板部分互电容 $c_{iT}$ (pF)', fontsize=9)
    ax2.set_ylim(0, 2.68)
    ax2.grid(axis='y', ls=':', alpha=0.55)
    ax2.legend(fontsize=7.6, loc='upper center', ncol=2, frameon=True, framealpha=0.95)
    ax2.set_title('(b) 各类极板与 TM 互电容对比（标注为裸腔 $\\eta_C$）', fontsize=10, fontweight='bold', pad=8, color='#17365d')

    fig.tight_layout(w_pad=2.0)
    save_both(fig, '图4_电容矩阵热图与互电容对比.png')


def plot_fig5(m07, m15, s07, s08):
    """图5：六自由度静电刚度双方法交叉验证 + 平行板解析 + 保护环对照（平动/转动双子图）。"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4))

    def draw_panel(ax, dof_sub, xlabels, ylabel, title):
        x = np.arange(len(dof_sub))
        w = 0.16
        y_cred = [abs(float(s07[d]['k_fixedmesh_fit'])) for d in dof_sub]
        y_m349 = [abs(m07['mst_validation']['hmax_25e-4m']['k_mst'][d]) for d in dof_sub]
        y_m822 = [abs(m07['mst_validation']['hmax_18e-4m']['k_mst'][d]) for d in dof_sub]
        y_anal = [abs(float(s08[d]['k_simple_analytic'])) for d in dof_sub]
        y_grd  = [abs(m15['k_mst_guard'][d]) for d in dof_sub]

        bars1 = ax.bar(x - 2*w, y_cred, w, label='平滑 $C_{\\rm red}$ 虚位移 (349k)', color='#1d4e89', edgecolor='#0f2c52', lw=0.6)
        bars2 = ax.bar(x - 1*w, y_m349, w, label='麦克斯韦应力张量 (349k)', color='#3b82c4', edgecolor='#1e4e7a', lw=0.6)
        bars3 = ax.bar(x + 0*w, y_m822, w, label='麦克斯韦应力张量 (822k)', color='#1e8c7a', edgecolor='#12594d', lw=0.6)
        bars4 = ax.bar(x + 1*w, y_anal, w, label='平行板解析估算（LISA 式）', color='#e07a38', edgecolor='#9c4f1d', lw=0.6, hatch='///')
        bars5 = ax.bar(x + 2*w, y_grd,  w, label='A48 接地保护环 (MST 对照)', color='#94a3b8', edgecolor='#475569', lw=0.6)

        ax.set_yscale('log')
        ax.set_xticks(x); ax.set_xticklabels(xlabels, fontsize=9.5)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.grid(axis='y', which='both', ls=':', alpha=0.5)
        ax.set_title(title, fontsize=10, fontweight='bold', pad=8, color='#17365d')

        # Annotate C_red and Guard values cleanly
        for rect, val in zip(bars1, y_cred):
            ax.text(rect.get_x() + rect.get_width()/2, val * 1.13, f'{val:.2e}',
                    ha='center', va='bottom', fontsize=6.4, rotation=55, color='#1d4e89', fontweight='bold')
        for rect, val in zip(bars5, y_grd):
            ax.text(rect.get_x() + rect.get_width()/2, val * 1.13, f'{val:.2e}',
                    ha='center', va='bottom', fontsize=6.2, rotation=55, color='#475569')

    draw_panel(ax1, ['x', 'y', 'z'], ['x (敏感轴)', 'y', 'z'],
               '平动静电刚度幅值 $|k_\\xi|$ (N/m，全为负值)', '(a) 平动自由度静电刚度对比（1 V 注入）')
    ax1.set_ylim(2e-9, 5e-7)

    draw_panel(ax2, ['rotx', 'roty', 'rotz'], ['θx', 'θy', 'θz'],
               '转动静电刚度幅值 $|k_\\theta|$ (N·m/rad，全为负值)', '(b) 转动自由度静电刚度对比（1 V 注入）')
    ax2.set_ylim(3e-12, 1.5e-10)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', ncol=3, fontsize=8.2, frameon=True, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=[0, 0.06, 1, 1], w_pad=2.2)
    save_both(fig, '图5_六自由度静电刚度交叉验证.png')


def plot_fig6(C_bare, C_guard, m07, m15, s10):
    """图6：未指明约束条件（同面间距、接地保护环、支撑板 εr）对刚度与电容的影响对比。"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.4))

    # Panel (a): 6-DOF stiffness relative change (%)
    x = np.arange(len(DOFS))
    w = 0.25
    b_pct = [float(s10[d]['B_vs_A_pct']) for d in DOFS]
    c_pct = [float(s10[d]['C_vs_A_pct']) for d in DOFS]
    k_bare_349 = m07['mst_validation']['hmax_25e-4m']['k_mst']
    k_grd = m15['k_mst_guard']
    g_pct = [(k_grd[d] / k_bare_349[d] - 1.0) * 100.0 for d in DOFS]

    ax1.axhline(0, color='#1e293b', lw=0.8)
    r1 = ax1.bar(x - w, b_pct, w, label='B48（同面缝隙收窄至 2 mm）', color='#3b82c4', edgecolor='#1e4e7a', lw=0.6)
    r2 = ax1.bar(x,     c_pct, w, label='C48（极板贴紧 48×48 边）', color='#e07a38', edgecolor='#9c4f1d', lw=0.6)
    r3 = ax1.bar(x + w, g_pct, w, label='A48-Guard（加装 0.5 mm 保护环）', color='#1e8c7a', edgecolor='#12594d', lw=0.6)

    for rect, v in zip(r3, g_pct):
        ax1.text(rect.get_x() + rect.get_width()/2, v - 1.5, f'{v:+.0f}%',
                 ha='center', va='top', fontsize=7.2, color='#12594d', fontweight='bold')
    for rect, v in zip(r2, c_pct):
        va = 'bottom' if v >= 0 else 'top'
        off = 1.0 if v >= 0 else -1.0
        ax1.text(rect.get_x() + rect.get_width()/2, v + off, f'{v:+.1f}%',
                 ha='center', va=va, fontsize=6.6, color='#9c4f1d')

    ax1.set_xticks(x); ax1.set_xticklabels(DOF_LABELS, fontsize=9)
    ax1.set_ylabel('相对 A48 主模型的刚度变化 (%)', fontsize=9)
    ax1.set_ylim(-58, 20)
    ax1.grid(axis='y', ls=':', alpha=0.55)
    ax1.legend(fontsize=7.8, loc='lower right', frameon=True)
    ax1.set_title('(a) 同面间距与接地保护环对六自由度刚度的影响', fontsize=10, fontweight='bold', pad=8, color='#17365d')

    # Panel (b): Capacitance changes from support εr=2.1 vs guard ring (self C_ii vs mutual c_iT)
    gnames = list(GROUPS.keys())
    x2 = np.arange(len(gnames))
    w2 = 0.20
    # Support εr=1 -> 2.1 recorded from 11_支撑板εr验证与更正.md
    sup_self = [58.62, 47.55, 53.13, 49.62, 43.94]
    sup_mut  = [-0.30, -0.05, -0.16, -0.37, -0.72]
    grd_self = [(float(np.mean(np.diag(C_guard)[GROUPS[g]])) / float(np.mean(np.diag(C_bare)[GROUPS[g]])) - 1.0) * 100.0 for g in gnames]
    grd_mut  = [(float(np.mean(-C_guard[GROUPS[g], 18])) / float(np.mean(-C_bare[GROUPS[g], 18])) - 1.0) * 100.0 for g in gnames]

    ax2.axhline(0, color='#1e293b', lw=0.8)
    ax2.bar(x2 - 1.5*w2, sup_self, w2, label='支撑板 $\\varepsilon_r$: 极板自电容 $C_{ii}$', color='#60a5fa', edgecolor='#1d4e89', lw=0.6)
    ax2.bar(x2 - 0.5*w2, sup_mut,  w2, label='支撑板 $\\varepsilon_r$: TM 互电容 $c_{iT}$', color='#1d4e89', edgecolor='#0f2c52', lw=0.6)
    ax2.bar(x2 + 0.5*w2, grd_self, w2, label='接地保护环: 极板自电容 $C_{ii}$', color='#5eead4', edgecolor='#12594d', lw=0.6)
    ax2.bar(x2 + 1.5*w2, grd_mut,  w2, label='接地保护环: TM 互电容 $c_{iT}$', color='#0f766e', edgecolor='#064e3b', lw=0.6)

    ax2.set_xticks(x2); ax2.set_xticklabels(gnames, fontsize=8.8)
    ax2.set_ylabel('电容相对变化 (%)', fontsize=9)
    ax2.set_ylim(-50, 178)
    ax2.grid(axis='y', ls=':', alpha=0.55)
    ax2.legend(fontsize=7.5, loc='upper center', ncol=2, frameon=True, framealpha=0.95)
    ax2.set_title('(b) 支撑板介电常数 vs 接地保护环的电容作用机制对比', fontsize=10, fontweight='bold', pad=8, color='#17365d')

    fig.tight_layout(w_pad=2.0)
    save_both(fig, '图6_未指明约束影响对比.png')


def main():
    C_bare, C_guard, z07, m07, m15, s07, s08, s10 = load_all()
    export_lisa_alignment(C_bare, C_guard, z07, m07, m15, s07, s08)
    plot_fig4(C_bare, C_guard)
    plot_fig5(m07, m15, s07, s08)
    plot_fig6(C_bare, C_guard, m07, m15, s10)


if __name__ == '__main__':
    main()
