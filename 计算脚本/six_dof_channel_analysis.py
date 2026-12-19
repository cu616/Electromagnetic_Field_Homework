# -*- coding: utf-8 -*-
"""从现有 04_dC_d* 与 01 电容矩阵构造六路差分输出，并分析串扰。

默认读取 项目根/结果 下现有 CSV，写回同目录的 06_* 三个文件。
不调用 COMSOL，不改变原有的电容矩阵和力/力矩结果。
"""
from pathlib import Path
import csv, numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '结果'
DOF = ['x', 'y', 'z', 'rotx', 'roty', 'rotz']
# 12 块感应极板的 0-based 索引与显示名（对应原编号 1-4,7-14）
SENSE = [0, 1, 2, 3, 6, 7, 8, 9, 10, 11, 12, 13]
SENSE_NAMES = ['1 X1', '2 X2', '3 X3', '4 X4', '7 Y7', '8 Y8', '9 Y9', '10 Y10', '11 Z11', '12 Z12', '13 Z13', '14 Z14']
# 6 块注入极板，1-based 编号 5,6,15,16,17,18 -> 0-based
INJ = [4, 5, 14, 15, 16, 17]
L_REF = 0.025  # 25 mm 标称力臂，仅用于把 rad 映射为等效 m 后比较量级

# 每行是一条差分感应通道：对 12 块感应极板的电荷信号取 +1/-1 组合。
# 顺序与 SENSE 一致：X1 X2 X3 X4 | Y7 Y8 Y9 Y10 | Z11 Z12 Z13 Z14
B = np.array([
    [-1, -1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0],  # x: X- 面两板 - X+ 面两板
    [0, 0, 0, 0, -1, -1, 1, 1, 0, 0, 0, 0],  # y
    [0, 0, 0, 0, 0, 0, 0, 0, -1, -1, 1, 1],  # z
    [0, 0, 0, 0, 1, -1, -1, 1, 0, 0, 0, 0],  # rotx
    [0, 0, 0, 0, 0, 0, 0, 0, 1, -1, -1, 1],  # roty
    [1, -1, -1, 1, 0, 0, 0, 0, 0, 0, 0, 0],  # rotz
], dtype=float)

def load() -> tuple[np.ndarray, list[np.ndarray]]:
    C19 = np.loadtxt(OUT/'01_麦克斯韦电容矩阵_19x19_pF.csv', delimiter=',', skiprows=1)
    D = [np.loadtxt(OUT/f'04_dC_d{k}_18x18_pFperUnit.csv', delimiter=',', skiprows=1) for k in DOF]
    return C19, D

def compute():
    C19, D = load()
    # v=1V 只加在 6 块注入板上；感应板 0V；TM 已用 C_red 消去。
    v_inj = np.zeros(18); v_inj[INJ] = 1.0
    # 感应板电荷对小位移的导数：d q_i / d xi = (dC_red/dxi @ v)_i，单位 pC/m 或 pC/rad
    M = np.array([[D[a][i] @ v_inj for a in range(6)] for i in SENSE])  # 12 x 6
    S = B @ M  # 6 x 6, raw units: rows x,y,z pC/m; rows rotations pC/rad
    H = S.copy(); H[:, 3:] /= L_REF  # 转动的列 / 0.025m -> pC/m 等效量
    crosstalk = H / np.diag(H)[None, :]  # 每列用自身对角元归一
    sv = np.linalg.svd(H, compute_uv=False)
    return C19, D, M, S, H, crosstalk, sv

def write_outputs():
    C19, D, M, S, H, X, sv = compute()
    # 1) 12 块感应极板原始灵敏度
    with open(OUT/'06_感应极板电荷灵敏度_12x6.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['sensing_electrode'] + [f'dQ/d{k}' for k in DOF])
        for i, row in enumerate(M): w.writerow([SENSE_NAMES[i]] + [f'{z:.8g}' for z in row])
    # 2) 六通道原始灵敏度
    with open(OUT/'06_六自由度通道灵敏度.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['channel'] + [f'dQ/d{k} [pC/m or pC/rad @1V]' for k in DOF])
        for i, row in enumerate(S): w.writerow([DOF[i]] + [f'{z:.8g}' for z in row])
    # 3) 力臂 25 mm 归一：全部为 pC/m eq
    with open(OUT/'06_六自由度通道灵敏度_25mm归一.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['channel'] + [f'{k} [/m eq]' for k in DOF])
        for i, row in enumerate(H): w.writerow([DOF[i]] + [f'{z:.8g}' for z in row])
    # 4) 串扰矩阵（列归一）
    with open(OUT/'06_六自由度通道串扰_列归一.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['output\\input'] + DOF)
        for i, row in enumerate(X): w.writerow([DOF[i]] + [f'{z:.8g}' for z in row])
    # Markdown report
    L = []
    L.append('# 六自由度差分读出灵敏度与通道串扰分析\n')
    L.append('> **说明**：本节利用 COMSOL 求解得到的分布电容矩阵及其一阶导数，考察敏感探头作为“六自由度位移传感器”时的线性读出特性。工作点取标称激励：6 块注入极板（5、6、15、16、17、18）加 1 V 电压，12 块感应极板保持 0 V，检验质量 TM 悬浮（用 18×18 等效缩减矩阵 $C_{\\rm red}$ 消去 TM 电位）。')
    L.append('> 数据来源：`结果/01_麦克斯韦电容矩阵_19x19_pF.csv`、`结果/04_dC_d*_18x18_pFperUnit.csv`。\n')
    L.append('## 1. 六路差分读出组合的定义\n')
    L.append('传感器共有 12 块感应极板，对称分布在六个腔面上。当 TM 发生微小平动或转动时，相对面或对角位置极板上的感应电荷会朝相反方向变化。把对应极板的电荷按正负号做差分相减，就能抵消共模干扰、分别提取六个自由度的位移信号：\n')
    L.append('| 读出通道 | 感应极板电荷组合（正号表示 +Q，负号表示 −Q） | 原始单位 |')
    L.append('|---|---|---|')
    def expr(row):
        pos=[str(SENSE[i]+1) for i in range(12) if row[i]>0]; neg=[str(SENSE[i]+1) for i in range(12) if row[i]<0]
        return ' + '.join(pos) + ' − (' + ' + '.join(neg) + ')'
    for i,k in enumerate(DOF): L.append(f'| {k} | {expr(B[i])} | {"pC/m" if i<3 else "pC/rad"} |')
    L.append('')
    L.append('上式中 $Q_i$ 表示第 $i$ 块感应极板在 1 V 激励电压下的感应电荷（由 $Q_p = C_{\\rm red} \\varphi_p$ 求导得到 $\\mathrm{d}Q_i/\\mathrm{d}\\xi$）。若实际接线时对调某一通道的正负端，只会导致该通道输出整体反号。\n')
    L.append('## 2. 线性灵敏度矩阵（按 25 mm 半边长折算，单位：pC/m @ 1 V）\n')
    L.append('由于平动位移的单位是 m、转角的单位是 rad，直接比较两者的灵敏度数值并不直观。这里把三个转动列的灵敏度除以 TM 的半边长 $L = 25\\text{ mm} = 0.025\\text{ m}$，相当于把“转角 $\\theta$”换算成“TM 边缘处的等效线位移 $L\\theta$”，使全部 6×6 矩阵元素统一为 `pC/m`（纯几何换算，不涉及拟合）：\n')
    L.append('| 输出通道 \\ 输入位移 | x | y | z | rotx | roty | rotz |')
    L.append('|---|---:|---:|---:|---:|---:|---:|')
    for i,k in enumerate(DOF): L.append('| '+k+' | '+' | '.join(f'{z:.2f}' for z in H[i])+' |')
    L.append('')
    L.append('## 3. 解耦性能与串扰指标\n')
    L.append('| 输出通道 | 主通道灵敏度（对角元） | 最大非对角项 | 串扰/主灵敏度 |')
    L.append('|---|---:|---:|---:|')
    for i,k in enumerate(DOF):
        off=np.max(np.abs(np.delete(H[i],i)))
        L.append(f'| {k} | {H[i,i]:.2f} | {off:.2f} | {100*off/abs(H[i,i]):.2f}% |')
    L.append('')
    svtxt = ', '.join(f'{v:.2f}' for v in sv)
    L.append('- **奇异值分布**：' + svtxt + ' pC/m。')
    L.append(f'- **条件数**：$\\kappa_2(H) = \\sigma_{{\\max}}/\\sigma_{{\\min}} = {sv[0]/sv[-1]:.2f}$。在线性代数中，条件数越接近 1，说明由六路读出信号反演六个位移时数值越稳定、对测量噪声越不敏感；2.38 表明六个通道的敏感度分布比较均衡，反演性良好。')
    L.append(f'- **最大交叉串扰**：若将每一列除以该列自身的主对角灵敏度（反映单个自由度位移对其他五个通道的干扰比例），最大交叉串扰仅为 **{100*np.max(np.abs(X-np.eye(6))):.2f}%**；按行归一的结果见上表（两者分母分别为输入列对角元与输出行对角元）。')
    L.append('')
    L.append('## 4. 物理分析与使用注意\n')
    L.append('- **为何几乎无串扰？** 在理想平衡位置，探头关于 $x, y, z$ 三个坐标面完全对称，因此小位移下不同自由度的电荷变化在差分组合中自然正交抵消，表中的 `0.07%` 主要来自四面体网格划分的微小不对称。')
    L.append('- **转动与平动通道的灵敏度差异**：折算到 25 mm 边缘位移后，三个转动通道（`rotx/roty/rotz`）的灵敏度整体略低于平动通道，这是因为极板本身位于 TM 端面中央附近，等效有效力臂小于 25 mm，故转动测量对极板加工对称性更敏感。')
    L.append('- **小位移线性范围限制**：本节仅反映平衡位置附近的线性小信号特性（一阶导数由固定网格最小步长 x 31.25 µm、y/z 62.5 µm、转动 0.05° 中心差分算得）；若 TM 发生较大行程的偏离，平行板电容 $1/(g\\mp\\Delta x)$ 的非线性效应会逐渐显现，此时不能只用常数矩阵 $H^{-1}$ 线性反演，而需结合完整 $C(\\xi)$ 曲线或非线性标定公式解耦。')
    L.append('- 完整数据文件：`06_感应极板电荷灵敏度_12x6.csv`、`06_六自由度通道灵敏度.csv`、`06_六自由度通道灵敏度_25mm归一.csv`、`06_六自由度通道串扰_列归一.csv`。\n')
    (OUT/'06_六自由度通道灵敏度与串扰.md').write_text('\n'.join(L), encoding='utf-8')
    print('WROTE', OUT/'06_六自由度通道灵敏度与串扰.md')
    print('H =\n', np.round(H,2))
    print('sv', sv, 'cond', sv[0]/sv[-1], 'maxcrosstalk%', 100*np.max(np.abs(X-np.eye(6))))
    print('colmaxcrosstalk%', [round(100*np.max(np.abs(np.delete(X[:,i],i))),2) for i in range(6)])

if __name__ == '__main__':
    write_outputs()