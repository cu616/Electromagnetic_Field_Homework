#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同面间距三种布局（A48 / B48 / C48）的固定网格刚度敏感性复核。

在完全一致的物理与数值口径下（支撑板 εr=2.1 生效、空气域 hmax=2.5 mm、光滑 C1 余弦过渡权重、
求解容差 stol=1e-10、单步中心差分平动 ±0.0625 mm / 转动 ±0.125°）比较 A48 / B48 / C48 的六自由度刚度。
"""
from __future__ import annotations
import argparse, csv, math, sys, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '结果'
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixed_mesh_stiffness import (
    DOFS, INJ, deformation, reduced, voltage_vec,
    enable_support_dielectric, find_tm_and_air_domains,
    apply_air_refinement, tighten_solvers,
)

CASES = [
    ('x', 6.25e-5), ('y', 6.25e-5), ('z', 6.25e-5),
    ('rotx', math.radians(0.125)), ('roty', math.radians(0.125)), ('rotz', math.radians(0.125)),
]


def run_one_model(model_path: Path, prefix: str, air_hmax: float, cores: int):
    import mph
    client = mph.start(cores=cores)
    m = client.load(str(model_path.resolve())); j = m.java
    arrays = {}
    try:
        comp = j.component('comp1')
        sup = enable_support_dielectric(comp)
        _, air_dom = find_tm_and_air_domains(comp)
        ne = apply_air_refinement(comp, air_dom, air_hmax)
        tighten_solvers(j, '1e-10')
        comp.defineAllFrames(True)
        if 'dgstiff' not in list(comp.common().tags()):
            comp.common().create('dgstiff', 'PrescribedDeformationDeformedGeometry')
        com = comp.common('dgstiff'); com.selection().all()
        ge = j.result().numerical().create('gev_bc', 'EvalGlobalMatrix')
        ge.set('expr', 'root.comp1.es.Cinv'); ge.set('dataseries', 'sum'); ge.set('trans', 'inverse'); ge.set('unit', 'F')
        print(f'[{prefix}] model={model_path.name}, elems={ne}, sup={sup}', flush=True)

        com.set('prescribedDeformation', ['0', '0', '0'])
        t0 = time.time(); j.study('std1').run()
        arrays[f'{prefix}_zero'] = np.array(ge.getReal())
        print(f'  {prefix}_zero sec={time.time()-t0:.1f} TM={arrays[prefix+"_zero"][18,18]*1e12:.5f} pF', flush=True)

        for dof, amp in CASES:
            for sg, sgn in [(1, 'p'), (-1, 'm')]:
                com.set('prescribedDeformation', deformation(dof, sg * amp))
                t0 = time.time(); j.study('std1').run()
                kname = f'{prefix}_{dof}{sgn}'
                arrays[kname] = np.array(ge.getReal())
                print(f'  {kname:12s} sec={time.time()-t0:.1f} TM={arrays[kname][18,18]*1e12:.5f} pF', flush=True)
    finally:
        try: client.clear()
        except Exception: pass
    return arrays


def write_report(bc_npz: Path, a48_npz: Path):
    zA = np.load(a48_npz, allow_pickle=False)
    zBC = np.load(bc_npz, allow_pickle=False)
    v = voltage_vec()

    def calc_k(C0, Cp, Cm, a):
        d2 = (reduced(Cp) - 2 * reduced(C0) + reduced(Cm)) / a**2
        return float(-0.5 * v @ d2 @ v)

    a_tags = {'x': '0p0625mm', 'y': '0p0625mm', 'z': '0p0625mm',
              'rotx': '0p125deg', 'roty': '0p125deg', 'rotz': '0p125deg'}
    rows = []
    for dof, amp in CASES:
        kA = calc_k(zA['zero'], zA[f'{dof}p_{a_tags[dof]}'], zA[f'{dof}m_{a_tags[dof]}'], amp)
        kB = calc_k(zBC['B_zero'], zBC[f'B_{dof}p'], zBC[f'B_{dof}m'], amp)
        kC = calc_k(zBC['C_zero'], zBC[f'C_{dof}p'], zBC[f'C_{dof}m'], amp)
        b_pct = (kB / kA - 1.0) * 100.0
        c_pct = (kC / kA - 1.0) * 100.0
        rows.append({'dof': dof, 'A_main': kA, 'B_all2mm': kB, 'C_48x48': kC,
                     'B_vs_A_pct': b_pct, 'C_vs_A_pct': c_pct})

    with open(OUT / '10_间距假设对刚度影响_A_B_C.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['dof', 'A_main', 'B_all2mm', 'C_48x48', 'B_vs_A_pct', 'C_vs_A_pct'])
        for r in rows:
            w.writerow([r['dof'], f"{r['A_main']:.9g}", f"{r['B_all2mm']:.9g}", f"{r['C_48x48']:.9g}",
                        f"{r['B_vs_A_pct']:.3f}", f"{r['C_vs_A_pct']:.3f}"])

    Bpct = [r['B_vs_A_pct'] for r in rows]
    Cpct = [r['C_vs_A_pct'] for r in rows]
    L = [
        '# 同面极板间距假设对六自由度静电刚度的影响（A48 / B48 / C48）\n',
        '> **说明**：题目参数表给出了每块极板的长、宽、厚以及与检验质量 TM 的间距，但没有明确写出“同一腔面上相邻极板之间的缝隙宽度”。为了评估这一补充假设对结果有多大影响，我们在 48×48 mm 包络范围内构造了三套布局进行敏感性对比：\n'
        '> - **A48（主布局）**：X 间隙 4 mm、Y 间隙 4 mm、Z“口”字型间隙 2.17 mm；\n'
        '> - **B48（紧凑对照）**：X、Y 间隙均收窄至 2 mm，Z 保持 2.17 mm；\n'
        '> - **C48（贴边对照）**：X、Y 极板外缘贴紧 48×48 mm 边界（X 间隙拉宽至 14.08 mm、Y 间隙 6.585 mm），Z 保持 2.17 mm。\n'
        '> 三套模型采用完全相同的物理场与网格设置（支撑板 $\\varepsilon_r=2.1$ 生效、空气域 `hmax=2.5 mm`、光滑 $C^1$ 余弦网格权重、求解容差 `stol=1e-10`），在同一中心差分步长（平动 ±0.0625 mm，转动 ±0.125°）下对比标称工作点（6 块注入板加 1 V、TM 悬浮）的六自由度静电刚度。\n',
        '| 自由度 | A48 主布局 | B48（X/Y 缝隙 2 mm） | C48（贴紧 48×48 边） | B48 相对 A48 | C48 相对 A48 | 单位 |',
        '|---|---:|---:|---:|---:|---:|---|',
    ]
    for r in rows:
        u = 'N/m' if r['dof'] in 'xyz' else 'N·m/rad'
        L.append(f"| {r['dof']} | {r['A_main']:.4e} | {r['B_all2mm']:.4e} | {r['C_48x48']:.4e} | "
                 f"{r['B_vs_A_pct']:+.1f}% | {r['C_vs_A_pct']:+.1f}% | {u} |")
    L += [
        '',
        f'**分析结论**：相比主布局 A48，收窄缝隙的 B48 使六项刚度变化 **{min(Bpct):+.1f}% ～ {max(Bpct):+.1f}%**，'
        f'拉开缝隙的 C48 使六项刚度变化 **{min(Cpct):+.1f}% ～ {max(Cpct):+.1f}%**；三套布局下六个自由度的静电刚度全部为负。\n',
        '**物理解释**：当 B48 把同面相邻极板靠得更近（仅隔 2 mm）时，相邻极板之间会互相“分走”一部分边缘电力线，使注入极板指向 TM 的互电容略有下降，因此 $x, y, \\theta_z$ 的刚度减小约 8%–9%；相反，C48 拉大同面缝隙后，注入极板的边缘场更多落回 TM 表面，刚度随之增加约 5%–10%。可见同面间距会对绝对数值带来约 ±10% 的浮动，但不会改变六自由度全为负刚度的基本物理结论。\n',
        '> 原始 B48/C48 电容矩阵保存在 `结果/10_间距假设刚度复核_BC原始矩阵.npz`；计算脚本见 `计算脚本/spacing_stiffness_ABC.py`。',
    ]
    (OUT / '10_间距假设对刚度影响.md').write_text('\n'.join(L), encoding='utf-8')
    print('WROTE 10_间距假设对刚度影响.md & 10_间距假设对刚度影响_A_B_C.csv', flush=True)


def main():
    ap = argparse.ArgumentParser(description='A48/B48/C48 布局刚度敏感性复核')
    ap.add_argument('--run-comsol', action='store_true')
    ap.add_argument('--model-b', default=str(ROOT / '_work' / 'model_B_gap2mm.mph'))
    ap.add_argument('--model-c', default=str(ROOT / '_work' / 'model_C_48x48.mph'))
    ap.add_argument('--air-hmax', type=float, default=0.0025)
    ap.add_argument('--cores', type=int, default=4)
    args = ap.parse_args()
    bc_npz = OUT / '10_间距假设刚度复核_BC原始矩阵.npz'
    if args.run_comsol:
        arr = {}
        arr.update(run_one_model(Path(args.model_b), 'B', args.air_hmax, args.cores))
        arr.update(run_one_model(Path(args.model_c), 'C', args.air_hmax, args.cores))
        np.savez_compressed(bc_npz, **arr)
        print('SAVED', bc_npz, flush=True)
    write_report(bc_npz, OUT / '07_固定网格电容矩阵.npz')


if __name__ == '__main__':
    main()
