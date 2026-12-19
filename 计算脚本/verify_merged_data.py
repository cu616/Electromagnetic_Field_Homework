# -*- coding: utf-8 -*-
"""独立核算脚本：从 结果/07、10、11、15 的原始矩阵 (npz) 与 CSV 复算 04/05/06/07/08/10/11/15/16
及 14 的计数，核对合并后的主数据链（不依赖文档文字结论）。
用法：python 计算脚本/verify_merged_data.py
"""
import itertools
import os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
RES = '结果'
fails = []
nchecks = [0]

def check(name, ok, detail):
    nchecks[0] += 1
    print(('PASS ' if ok else 'FAIL ') + name + ' | ' + detail)
    if not ok:
        fails.append(name)

def arr(fn):
    return np.loadtxt(os.path.join(RES, fn), delimiter=',', skiprows=1)

def red(M):
    return M[:18, :18] - np.outer(M[:18, 18], M[:18, 18]) / M[18, 18]

def readrows(fn):
    import csv
    with open(os.path.join(RES, fn), encoding='utf-8-sig') as fh:
        return [r for r in csv.reader(fh) if r]

def fnum(s):
    try:
        return float(s)
    except Exception:
        return np.nan

C = arr('01_麦克斯韦电容矩阵_19x19_pF.csv')
c2 = arr('02_互电容矩阵_19x19_pF.csv')
R3 = arr('03_缩减电容矩阵C_red_18x18_pF.csv')
z = np.load(os.path.join(RES, '07_固定网格电容矩阵.npz'), allow_pickle=True)
Z = z['zero'] * 1e12
R0 = red(Z)
INJ = [4, 5, 14, 15, 16, 17]
v = np.zeros(18); v[INJ] = 1.0
DOFS = ['x', 'y', 'z', 'rotx', 'roty', 'rotz']
steps = {'x': (3.125e-5, 'xp_0p03125mm', 'xm_0p03125mm'),
         'y': (6.25e-5, 'yp_0p0625mm', 'ym_0p0625mm'),
         'z': (6.25e-5, 'zp_0p0625mm', 'zm_0p0625mm'),
         'rotx': (np.deg2rad(0.05), 'rotxp_0p05deg', 'rotxm_0p05deg'),
         'roty': (np.deg2rad(0.05), 'rotyp_0p05deg', 'rotym_0p05deg'),
         'rotz': (np.deg2rad(0.05), 'rotzp_0p05deg', 'rotzm_0p05deg')}
f04 = {k: '04_dC_d%s_18x18_pFperUnit.csv' % k for k in DOFS}
f05 = {k: '05_d2C_d%s2_18x18.csv' % k for k in DOFS}

# ---- 1. 01/02/03 ----
check('01/02 定义', np.abs(c2 - (-C + 2 * np.diag(np.diag(C)))).max() < 1e-9, 'max diff %.1e pF' % np.abs(c2 - (-C + 2 * np.diag(np.diag(C)))).max())
check('01/03 Schur', np.abs(R3 - red(C)).max() < 1e-7, 'max diff %.1e pF' % np.abs(R3 - red(C)).max())
check('C_TT = c_T0 + sum(c_iT)', abs(C[18, 18] - (C[18, :].sum() + (-C[:18, 18]).sum())) < 1e-9, 'diff %.1e pF' % (C[18, 18] - (C[18, :].sum() + (-C[:18, 18]).sum())))
check('01 正定', np.linalg.eigvalsh((C + C.T) / 2).min() > 0, 'lambda_min %.3f pF' % np.linalg.eigvalsh((C + C.T) / 2).min())
check('npz zero 对称', np.abs(Z - Z.T).max() < 1e-9, 'max %.2e pF' % np.abs(Z - Z.T).max())
check('npz zero = 01 CSV', np.abs(Z - C).max() < 1e-7, 'max diff %.2e pF' % np.abs(Z - C).max())

# ---- 2. 04/05 from npz ----
d1n, d2n = {}, {}
for k in DOFS:
    d, kp, km = steps[k]
    P, M = red(z[kp] * 1e12), red(z[km] * 1e12)
    d1n[k] = (P - M) / (2 * d); d2n[k] = (P - 2 * R0 + M) / d ** 2
    check('04 %s = npz d1' % k, np.abs(arr(f04[k]) - d1n[k]).max() < 1e-6, 'max diff %.1e' % np.abs(arr(f04[k]) - d1n[k]).max())
    check('05 %s = npz d2' % k, np.abs(arr(f05[k]) - d2n[k]).max() < 1e-5, 'max diff %.1e' % np.abs(arr(f05[k]) - d2n[k]).max())

# ---- 3. 07 stiffness ----
r07 = readrows('07_固定网格六自由度刚度.csv')[1:]
st = readrows('07_固定网格刚度逐步长.csv')[1:]
for i, k in enumerate(DOFS):
    kk = -0.5 * v @ d2n[k] @ v * 1e-12
    check('07 smallest %s' % k, abs(kk - fnum(r07[i][3])) / abs(kk) < 1e-6, 'calc %.5e vs %.5e' % (kk, fnum(r07[i][3])))
    rr = [r for r in st if r[0] == k]
    a = np.array([fnum(r[1]) for r in rr]); y = np.array([fnum(r[2]) for r in rr])
    A = np.vstack([np.ones_like(a), a ** 2]).T
    k0 = np.linalg.lstsq(A, y, rcond=None)[0][0]
    check('07 fit %s' % k, abs(k0 - fnum(r07[i][2])) / abs(k0) < 1e-6, 'fit %.5e vs %.5e' % (k0, fnum(r07[i][2])))

# ---- 4. 06 channels ----
phi = v.copy()
rowsd = {k: arr(f04[k]) @ phi for k in DOFS}
sens = [r for r in readrows('06_感应极板电荷灵敏度_12x6.csv')[1:] if r]
idx = [0, 1, 2, 3, 6, 7, 8, 9, 10, 11, 12, 13]
mine = np.array([[rowsd[k][p] for k in DOFS] for p in idx])
given = np.array([[fnum(x) for x in r[1:7]] for r in sens])
check('06 12x6 电荷灵敏度', np.abs(mine - given).max() < 1e-4, 'max diff %.1e (scale ~65)' % np.abs(mine - given).max())
chn = [('x', [2, 3, 0, 1]), ('y', [8, 9, 6, 7]), ('z', [12, 13, 10, 11]),
       ('rotx', [6, 9, 7, 8]), ('roty', [10, 13, 11, 12]), ('rotz', [0, 3, 1, 2])]
H = np.array([[rowsd[k][pl[0]] + rowsd[k][pl[1]] - rowsd[k][pl[2]] - rowsd[k][pl[3]] for k in DOFS] for _, pl in chn])
Hc = np.array([[fnum(x) for x in r[1:7]] for r in readrows('06_六自由度通道灵敏度.csv')[1:] if r])
check('06 6x6 通道矩阵', np.abs(H - Hc).max() < 1e-3, 'max diff %.1e (scale ~260)' % np.abs(H - Hc).max())
Hn = H.copy(); Hn[:, 3:] /= 0.025
sv = np.linalg.svd(Hn, compute_uv=False)
check('06 条件数 2.38', abs(sv[0] / sv[-1] - 2.38) < 0.01, 'cond %.3f' % (sv[0] / sv[-1]))
cr = np.max(np.abs(Hn - np.diag(np.diag(Hn))) / np.abs(np.diag(Hn))[None, :]) * 100
check('06 串扰 0.07%', abs(cr - 0.07) < 0.015, 'max %.3f%%' % cr)

# ---- 5. 08 forces & components ----
f08 = readrows('08_力公式场景对比.csv')[1:]
scen = {'S2': ([0, 1], 'x'), 'S3': ([2, 3], 'x'), 'S4': ([4], 'y'), 'S5': ([14, 15], 'z'),
        'S6': ([0], 'x'), 'S7': ([6, 9], 'rotx'), 'S8': ([10, 13], 'roty'), 'S9': ([0, 3], 'rotz')}
worst = 0.0
for i, (nm, (pl, k)) in enumerate(scen.items()):
    vv = np.zeros(18); vv[pl] = 1.0
    F = 0.5 * vv @ arr(f04[k]) @ vv * 1e-12
    phiT = float(-(C[:18, 18] @ vv) / C[18, 18])
    d, kp, km = steps[k]
    dciT = (-(z[kp][:18, 18]) - (-(z[km][:18, 18]))) / (2 * d) * 1e12 * 1e-12
    dV = vv - phiT
    Fsim = 0.5 * np.sum(dV ** 2 * dciT); Fdrv = 0.5 * np.sum(dV[pl] ** 2 * dciT[pl])
    r = f08[i]
    for a, b in [(F, fnum(r[2])), (Fsim, fnum(r[3])), (Fdrv, fnum(r[4]))]:
        worst = max(worst, abs(a - b) / max(abs(b), 1e-30))
check('08 静电力 8 工况 (完整/简化/驱动)', worst < 1e-4, 'max rel diff %.1e' % worst)
f08b = readrows('08_刚度近似与分项.csv')[1:]
worst = 0.0
for i, k in enumerate(DOFS):
    diag = -0.5 * sum(v[j] ** 2 * d2n[k][j, j] for j in INJ) * 1e-12
    cross = -0.5 * sum(v[a] * v[b] * d2n[k][a, b] for a in INJ for b in INJ if a != b) * 1e-12
    worst = max(worst, abs(diag - fnum(f08b[i][6])), abs(cross - fnum(f08b[i][7])))
check('08 刚度对角/交叉分项', worst < 1e-14, 'max abs diff %.1e N/m' % worst)

# ---- 6. 10 B/C ----
zb = np.load(os.path.join(RES, '10_间距假设刚度复核_BC原始矩阵.npz'), allow_pickle=True)
deltas = {k: (6.25e-5 if k in 'xyz' else np.deg2rad(0.125)) for k in DOFS}
f10 = readrows('10_间距假设对刚度影响_A_B_C.csv')[1:]
for ci, pfx in [(2, 'B'), (3, 'C')]:
    worst = 0.0
    for i, k in enumerate(DOFS):
        d = deltas[k]
        R0b = red(zb[pfx + '_zero'] * 1e12); Rp = red(zb[pfx + '_' + k + 'p'] * 1e12); Rm = red(zb[pfx + '_' + k + 'm'] * 1e12)
        kk = -0.5 * v @ ((Rp - 2 * R0b + Rm) / d ** 2) @ v * 1e-12
        worst = max(worst, abs(kk - fnum(f10[i][ci])))
    check('10 %s48 刚度' % pfx, worst < 1e-14, 'max abs diff %.1e N/m' % worst)

# ---- 7. 11 eps_r ----
z11 = np.load(os.path.join(RES, '11_支撑板εr验证数据.npz'), allow_pickle=True)
pre, cor = z11['pre_support'], z11['corrected']; i1, i6 = z11['ignored_eps1'], z11['ignored_eps6']
check('11 eps1 vs eps6 几乎相同', np.abs(i1 - i6).max() < 1e-10, 'max diff %.2e pF' % np.abs(i1 - i6).max())
check('11 TM 自电容 +0.10%', abs((cor[18, 18] / pre[18, 18] - 1) * 100 - 0.10) < 0.02, '%.2f%%' % ((cor[18, 18] / pre[18, 18] - 1) * 100))

# ---- 8. 15 guard ----
z15 = np.load(os.path.join(RES, '15_A48保护环对照.npz'), allow_pickle=True)
CG = z15['C_guard'] * 1e12
check('15 guard C_TT 33.714', abs(CG[18, 18] - 33.714) < 0.01, '%.3f pF' % CG[18, 18])
check('15 guard c_T0 12.831', abs(CG[18, :].sum() - 12.831) < 0.01, '%.3f pF' % CG[18, :].sum())
check('15 guard c_iT (X 1.4828)', abs(-CG[0:4, 18].mean() - 1.4828) < 1e-3, '%.4f pF' % -CG[0:4, 18].mean())

# ---- 9. 16 LISA + shift ----
f16 = readrows('16_LISA文献对标与修正因子.csv')[1:]
phiT = float(-(C[:18, 18] @ v) / C[18, 18]); phiTg = float(-(CG[:18, 18] @ v) / CG[18, 18])
V0 = 0.6 / phiT; Vg = 0.6 / phiTg
check('16 V_inj 3.46/5.58', abs(V0 - 3.458) < 0.01 and abs(Vg - 5.580) < 0.01, '%.3f / %.3f V' % (V0, Vg))
m, Irot = 2.45, 2.45 * 0.05 ** 2 / 6
stiff = [r for r in f16 if r[0] == 'stiffness_lisa']
worst = 0.0
for i, k in enumerate(DOFS):
    mm = m if i < 3 else Irot
    w2 = fnum(r07[i][6]) * V0 ** 2 / mm
    worst = max(worst, abs(w2 - fnum(stiff[i][4])) / abs(w2))
check('16 omega^2 (6 项)', worst < 1e-4, 'max rel %.1e' % worst)
fl = [r for r in f16 if r[0] == 'floating_shift']
cases = [('S1', [4, 5, 14, 15, 16, 17], 'y'), ('S2', [0, 1], 'x'), ('S4', [4], 'y'), ('S5', [14, 15], 'z'), ('S6', [0], 'x')]
worst = 0.0
for row, (nm, pl, k) in zip(fl, cases):
    d, kp, km = steps[k]
    vv = np.zeros(18); vv[pl] = 1.0
    P, M = z[kp] * 1e12, z[km] * 1e12
    d2_19 = (P - 2 * Z + M) / d ** 2
    kex = -0.5 * vv @ ((red(P) - 2 * R0 + red(M)) / d ** 2) @ vv * 1e-12
    phiTv = -(C[:18, 18] @ vv) / C[18, 18]
    kfx = -0.5 * np.r_[vv, phiTv] @ d2_19 @ np.r_[vv, phiTv] * 1e-12
    worst = max(worst, abs(kex - fnum(row[3])) / abs(kex), abs(kfx - fnum(row[4])) / abs(kfx))
check('16 悬浮电位随动项 (S1,S2,S4,S5,S6)', worst < 1e-4, 'max rel %.1e (CSV 仅 5 位有效数字)' % worst)

# ---- 10. 14 counts ----
pats = []
for t in itertools.product([-1, 0, 1], repeat=6):
    if all(x == 0 for x in t):
        continue
    if t[[i for i, x in enumerate(t) if x != 0][0]] < 0:
        continue
    pats.append(t)
check('14 规范三元模式 = 364', len(pats) == 364, '%d' % len(pats))
cnt = 0
for t in pats:
    vv = np.zeros(18)
    for j, x in zip(INJ, t):
        vv[j] = x
    ok = True
    for k in DOFS:
        kf = -0.5 * vv @ d2n[k] @ vv
        kd = -0.5 * sum(vv[j] ** 2 * d2n[k][j, j] for j in INJ)
        if kf == 0 or abs(kd - kf) / abs(kf) > 0.10:
            ok = False; break
    cnt += ok
check('14 只留对角项六向<10% 计数 = 10', cnt == 10, '%d/364' % cnt)

# ---- 11. example restore ----
mut = [1.118128, 1.118128, 1.116074, 0.454665, 0.454665, 1.493017, 1.493017, 1.493023, 1.493023, 1.49276, 1.492811, 1.49276, 1.492811, 1.531066, 1.531363, 1.531066, 1.531336]
tot = 11.34852 + sum(mut)
check('示例 TM 总自电容还原 = 33.68', abs(tot - 33.68) < 0.01, '%.3f pF' % tot)

print('\n===== %d checks; %d failed %s' % (nchecks[0], len(fails), fails if fails else ''))
raise SystemExit(1 if fails else 0)
