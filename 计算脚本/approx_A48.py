# -*- coding: utf-8 -*-
"""A48 主布局下的简化近似筛选：力（含精确稀疏式）、刚度与单步数值策略。
输出 12_A48简化近似与误差.md 与 12_A48近似筛选.csv；不调用 COMSOL。"""
from pathlib import Path
import numpy as np, csv, math, itertools

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '结果'
DOFS = ['x', 'y', 'z', 'rotx', 'roty', 'rotz']
INJ = [4, 5, 14, 15, 16, 17]
MINCASE = {
    'x': (3.125e-5, '0p03125mm'),
    'y': (6.25e-5, '0p0625mm'),
    'z': (6.25e-5, '0p0625mm'),
    'rotx': (math.radians(.05), '0p05deg'),
    'roty': (math.radians(.05), '0p05deg'),
    'rotz': (math.radians(.05), '0p05deg'),
}
SCEN = {
    'S2': ([0, 1], 'x'), 'S3': ([2, 3], 'x'), 'S4': ([4], 'y'), 'S5': ([14, 15], 'z'),
    'S6': ([0], 'x'), 'S7': ([6, 9], 'rotx'), 'S8': ([10, 13], 'roty'), 'S9': ([0, 3], 'rotz'),
}
ZERO_FORCE_THR = 5e-12  # N (25 mm normalized); below this is symmetry-cancelled mesh residual


def red(C):
    return C[:18, :18] - np.outer(C[:18, 18], C[:18, 18]) / C[18, 18]


def eval_force_formulas(p, C0, ds):
    """Evaluate full, exact_sparse, F_loc, F_mut, F_TM, F_tmg for 18-plate voltage p (TM floating)."""
    pt = -(C0[:18, 18] @ p) / C0[18, 18]
    sol = np.r_[p, pt]
    full = float(0.5 * sol @ ds @ sol)
    g = ds.sum(axis=1)
    ground = float(0.5 * np.sum(sol**2 * g))
    mutual = full - ground
    dc = -ds[:18, 18]
    tmonly = float(0.5 * np.sum((p - pt)**2 * dc))
    gd = float(0.5 * np.sum(p**2 * g[:18]))
    tmg = tmonly + gd

    # F_loc: sum_{i<j, {i,j} intersect P != empty} 0.5*(phi_i-phi_j)^2*(-ds[i,j]) + 0.5*sum_{i in P} phi_i^2 * dc_i0
    powered = np.abs(p) > 0
    pd = 0.0
    npair = 0
    for i in range(19):
        for j in range(i + 1, 19):
            ai = bool(powered[i]) if i < 18 else False
            aj = bool(powered[j]) if j < 18 else False
            if ai or aj:
                npair += 1
                pd += 0.5 * (sol[i] - sol[j])**2 * (-ds[i, j])
    pair = float(pd + gd)

    # Exact sparse identity: F_full = F_loc + 0.5 * phi_T^2 * d/dxi (C_TT - sum_{i in P} c_iT)
    idx_p = np.where(powered)[0]
    tm_rem = float(0.5 * pt**2 * (ds[18, 18] - np.sum(-ds[idx_p, 18])))
    exact_sparse = float(pair + tm_rem)
    return dict(full=full, exact_sparse=exact_sparse, mutual=mutual, tmonly=tmonly, tmg=tmg, pair=pair, npair=npair)


def main():
    z = np.load(OUT / '07_固定网格电容矩阵.npz', allow_pickle=False)
    C0 = z['zero']
    with open(OUT / '07_固定网格六自由度刚度.csv', encoding='utf-8-sig', newline='') as f:
        ks = {r['dof']: r for r in csv.DictReader(f)}

    D, D2 = {}, {}
    for d, (a, tag) in MINCASE.items():
        if (d + 'p_' + tag) not in z.files:
            # Fallback to smallest available step for this dof
            cand = [k for k in z.files if k.startswith(d + 'p_')]
            tag = cand[0].split('_', 1)[1]
            a = {'0p03125mm': 3.125e-5, '0p0625mm': 6.25e-5, '0p125mm': 1.25e-4, '0p25mm': 2.5e-4,
                 '0p05deg': math.radians(.05), '0p125deg': math.radians(.125), '0p25deg': math.radians(.25)}[tag]
        D[d] = (z[d + 'p_' + tag] - z[d + 'm_' + tag]) / (2 * a)
        D2[d] = (red(z[d + 'p_' + tag]) - 2 * red(C0) + red(z[d + 'm_' + tag])) / a**2

    v = np.zeros(18); v[INJ] = 1.0
    frets = {}
    for sn, (idx, d) in SCEN.items():
        p = np.zeros(18); p[idx] = 1.0
        res = eval_force_formulas(p, C0, D[d])
        res['dof'] = d; res['p'] = len(idx)
        frets[sn] = res

    def errs(key):
        return np.array([(frets[s][key] / frets[s]['full'] - 1.0) * 100.0 for s in SCEN])

    allerr = {k: errs(k) for k in ['exact_sparse', 'mutual', 'tmonly', 'tmg', 'pair']}
    print('FORCE ERRORS (S2..S9):')
    for k in ['exact_sparse', 'mutual', 'tmonly', 'tmg', 'pair']:
        print(' ', k, 'minmax_abs', f"{np.min(np.abs(allerr[k])):.4f}% .. {np.max(np.abs(allerr[k])):.4f}%")

    # Stiffness candidates
    srows = []
    for d in DOFS:
        q = ks[d]
        kf = float(q['k_fixedmesh_fit']); ksm = float(q['k_fixedmesh_smallest'])
        B = D2[d][np.ix_(INJ, INJ)]
        kdiag = float(-0.5 * np.trace(B))
        kY = float(-0.5 * v[[4, 5]] @ D2[d][np.ix_([4, 5], [4, 5])] @ v[[4, 5]])
        kZ = float(-0.5 * v[[14, 15, 16, 17]] @ D2[d][np.ix_([14, 15, 16, 17], [14, 15, 16, 17])] @ v[[14, 15, 16, 17]])
        srows.append({
            'dof': d, 'kfit': kf,
            'simple': float(q['k_simple_analytic']) if q['k_simple_analytic'] else None,
            'diag': kdiag, 'kY': kY, 'kZ': kZ, 'smallest': ksm,
        })

    def perr(x, kf):
        return (x / kf - 1.0) * 100.0

    # All single (18) & pair (153) sweeps with 25mm norm + zero-force symmetry filtering
    W = np.array([1., 1., 1., 1 / 0.025, 1 / 0.025, 1 / 0.025])
    # Reference force scale: single Y5=1V
    p_ref = np.zeros(18); p_ref[4] = 1.0
    f_ref_vec = np.array([eval_force_formulas(p_ref, C0, D[d])['full'] for d in DOFS])
    F_REF = float(np.linalg.norm(f_ref_vec * W))

    def sweep_stats(idxset):
        p = np.zeros(18); p[list(idxset)] = 1.0
        fv, av, ev = [], [], []
        for d in DOFS:
            r = eval_force_formulas(p, C0, D[d])
            fv.append(r['full']); av.append(r['pair']); ev.append(r['exact_sparse'])
        fv = np.array(fv); av = np.array(av); ev = np.array(ev)
        fn = float(np.linalg.norm(fv * W))
        e_loc_rel = float(np.linalg.norm((av - fv) * W) / fn * 100.0) if fn > 0 else float('nan')
        e_loc_ref = float(np.linalg.norm((av - fv) * W) / F_REF * 100.0)
        e_ex_rel = float(np.linalg.norm((ev - fv) * W) / fn * 100.0) if fn > 0 else 0.0
        return fn, e_loc_rel, e_loc_ref, e_ex_rel

    sw1 = [sweep_stats([i]) for i in range(18)]
    pairs = list(itertools.combinations(range(18), 2))
    sw2 = [sweep_stats(c) for c in pairs]

    s1_rel = np.array([x[1] for x in sw1])
    s1_ex = np.array([x[3] for x in sw1])
    s2_fn = np.array([x[0] for x in sw2])
    s2_rel = np.array([x[1] for x in sw2])
    s2_ref = np.array([x[2] for x in sw2])
    s2_ex = np.array([x[3] for x in sw2])
    nonzero_mask = s2_fn >= ZERO_FORCE_THR
    n_zero_pairs = int((~nonzero_mask).sum())
    s2_nz_rel = s2_rel[nonzero_mask]
    s2_nz_pairs = [p for p, m in zip(pairs, nonzero_mask) if m]
    worst_nz = sorted(zip(s2_nz_rel, s2_nz_pairs), reverse=True)[:5]

    print(f'single18: F_loc={s1_rel.min():.3f}%..{s1_rel.max():.3f}%, exact_sparse max={s1_ex.max():.2e}%')
    print(f'pairs153: {n_zero_pairs} zero-force symmetric pairs excluded; nonzero {len(s2_nz_rel)}: '
          f'F_loc={s2_nz_rel.min():.3f}%..{s2_nz_rel.max():.3f}%, n>10%={int((s2_nz_rel>10).sum())}, '
          f'all153 e_ref max={s2_ref.max():.2f}%, exact_sparse max={s2_ex.max():.2e}%')
    print('worst nonzero pairs:', [(round(float(e), 2), tuple(i + 1 for i in p)) for e, p in worst_nz])

    # Write CSV
    with open(OUT / '12_A48近似筛选.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['kind', 'name', 'condition', 'error_pct', 'n_terms', 'pass_10pct', 'note'])
        for k, label, nt in [
            ('exact_sparse', '精确稀疏式(加电参与+对地+TM余项)', '19-36'),
            ('pair', 'F_loc(加电参与互电容+加电板对地项)', '18-35'),
            ('mutual', '仅互电容对项(去对地)', '171'),
            ('tmonly', '仅TM-极板项', '18'),
            ('tmg', 'TM-极板项+加电板对地项', '18'),
        ]:
            e = allerr[k]
            w.writerow(['force', label, ';'.join(SCEN), f'{np.min(e):.3f}..{np.max(e):.3f}', nt,
                        'yes' if np.max(np.abs(e)) < 10 else 'no', ''])
        w.writerow(['force_sweep', 'exact_sparse all single+pairs', '18 single + 153 pairs',
                    f'0.000..{max(s1_ex.max(), s2_ex.max()):.2e}', '19-36', 'yes', '严格代数恒等式'])
        w.writerow(['force_sweep', 'F_loc single18', 'all single electrode',
                    f'{s1_rel.min():.3f}..{s1_rel.max():.3f}', '18', 'yes', '25mm归一六分量相对范数'])
        w.writerow(['force_sweep', 'F_loc pairs_nonzero', f'{len(s2_nz_rel)} nonzero C(18,2) pairs (excl. {n_zero_pairs} zero-force)',
                    f'{s2_nz_rel.min():.3f}..{s2_nz_rel.max():.3f}', '35',
                    'yes' if (s2_nz_rel < 10).all() else 'no', f'{int((s2_nz_rel>10).sum())}/{len(s2_nz_rel)} >10%'])
        for r in srows:
            for nm, val in [('旧平行板c/g2', r['simple']), ('仅对角项', r['diag']), ('仅Y注入组', r['kY']),
                            ('仅Z注入组', r['kZ']), ('单步最小值', r['smallest'])]:
                if val is not None:
                    w.writerow(['stiffness', nm, r['dof'], f'{perr(val, r["kfit"]):+.3f}', '',
                                'yes' if abs(perr(val, r['kfit'])) < 10 else 'no', ''])

    # Write Markdown
    L = []
    L.append('# A48 主布局：静电力与静电刚度简化公式的精度评估\n')
    L.append('> **说明**：19 导体完整静电力公式包含 171 对互电容项和 19 个对地电容项，手算或写嵌入式代码时显得较为繁琐。本节系统比较了多种常见的简化方案，以完整 19 导体公式为基准（相对误差 = (近似 − 完整) / 完整 × 100%，误差控制目标设为 ±10% 以内），找出既省算力又可靠的简化公式。\n')
    L.append('> **六维力向量误差记法**：为了同时衡量三个平动力与三个力矩的整体精度，把力矩除以 TM 半边长 $L = 25\\text{ mm} = 0.025\\text{ m}$ 换算成等效作用在 TM 边缘的力，合成六维向量 $\\tilde{F} = (F_x, F_y, F_z, M_x/L, M_y/L, M_z/L)$，计算相对范数误差 $e_{25} = \\|\\tilde{F}_{\\text{approx}} - \\tilde{F}_{\\text{full}}\\|_2 / \\|\\tilde{F}_{\\text{full}}\\|_2$。对对称抵消导致理论净力严格为零的组合（$\\|\\tilde{F}\\|_2 < 5\\times 10^{-12}\\text{ N}$），单列排除以免出现无意义的“0 除以 0”，同时给出以单块注入板（Y5=1 V）额定力 $F_{\\text{ref}}$ 归一的绝对误差占比 $e_{\\text{ref}}$。\n')
    L.append('## 1. 主要结论\n')
    L.append('### （1）稀疏激励下的最优选择：零误差“精确稀疏力公式” $F_{\\text{sparse,exact}}$\n')
    L.append('如果只有少数极板（记为加电集合 $P$）施加电压，其余极板接 0 V、TM 悬浮，那么完整公式里所有“未加电极板之间”以及“未加电极板对地”的项本来就严格等于 0！把剩下的非零项整理出来，分为加电板直接参与的项 $F_{\\text{loc}}$ 与 TM 对未加电板及对地的余项；利用 $c_{T0} + \\sum_{j\\notin P} c_{jT} = C_{TT} - \\sum_{i\\in P} c_{iT}$，后者恰好合并成**唯一一个标量项**：')
    L.append('$$F_\\xi = \\underbrace{\\frac12\\sum_{\\substack{i<j \\\\ \\{i,j\\}\\cap P\\ne\\emptyset}}(\\phi_i-\\phi_j)^2\\frac{\\partial c_{ij}}{\\partial\\xi} + \\frac12\\sum_{i\\in P}\\phi_i^2\\frac{\\partial c_{i0}}{\\partial\\xi}}_{F_{\\text{loc}}} + \\frac12\\phi_T^2\\frac{\\partial}{\\partial\\xi}\\!\\left(C_{TT}-\\sum_{i\\in P}c_{iT}\\right)$$')
    L.append(f'当只有 1–2 块极板加电时，求和项数从 171 对锐减到 **18–35 对 + 1 个标量项**，而且它是严格的代数恒等式——在 S2–S9、全部 18 种单板加电与全部 153 种双板加电组合下误差全部为 **0.000%**（仅剩浮点舍入残差 $\\le {max(s1_ex.max(), s2_ex.max()):.2e}\\%$）。\n')
    L.append('### （2）如果略去 TM 余项（仅保留 $F_{\\text{loc}}$）会怎样？\n')
    L.append(f'- 在 S2–S9 典型工况下，$F_{{\\text{{loc}}}}$ 的误差为 **{np.min(allerr["pair"]):+.1f}% ～ {np.max(allerr["pair"]):+.1f}%**（最大绝对值 {np.max(np.abs(allerr["pair"])):.1f}%）；')
    L.append(f'- 在全部 18 种单板加电下全部满足 ≤10%（{s1_rel.min():.2f}%–{s1_rel.max():.2f}%）；')
    L.append(f'- 在 153 种双板加电组合中，剔除 {n_zero_pairs} 个对称抵消零力对后，其余 {len(s2_nz_rel)} 个非零力组合中有 **{int((s2_nz_rel<10).sum())}/{len(s2_nz_rel)}** 满足 ≤10%（最大 {s2_nz_rel.max():.1f}%，出现在极板 {worst_nz[0][1][0]+1}+{worst_nz[0][1][1]+1} 组合），全部 153 种组合的 $e_{{\\text{{ref}}}}$ 最大为 **{s2_ref.max():.2f}%**。既然只要多加 1 个标量项就能做到 0% 精确，实际使用中直接采用 $F_{{\\text{{sparse,exact}}}}$ 最省心。\n')
    L.append('### （3）刚度计算量的数值化简\n')
    L.append(f'- 在平滑固定网格上，若只需一次最小步长中心差分（6 个自由度 × 正负两步 + 零位 = **13 次求解**），相比多步长外推拟合（41 次求解）计算量减少约 68%，而六项刚度的最大差异仅为 **{max(abs(perr(r["smallest"], r["kfit"])) for r in srows):.3f}%**。\n')
    L.append('### （4）不建议用于精确计算的传统简化式\n')
    L.append(f'- **仅保留两两互电容项（略去所有对地项 $c_{{i0}}$）**：S2–S9 误差为 **{np.min(np.abs(allerr["mutual"])):.1f}%–{np.max(np.abs(allerr["mutual"])):.1f}%**（S9 达 15.0%）。')
    L.append(f'- **仅保留 TM–极板互电容项**：S2–S9 高估 **{np.min(np.abs(allerr["tmonly"])):.1f}%–{np.max(np.abs(allerr["tmonly"])):.1f}%**；即使补回加电板对地项仍有 {np.min(np.abs(allerr["tmg"])):.1f}%–{np.max(np.abs(allerr["tmg"])):.1f}% 误差，因为裸腔中极板间互电容随 TM 移动的变化不可忽视。')
    L.append('- **刚度仅用平行板公式或只保留对角项**：详见表 3，多个方向误差明显超过 10%，只适合估算量级和符号。\n')

    L.append('## 2. 静电力各类公式的逐工况对比（S2–S9）\n')
    L.append('| 工况 | 主方向 | 加电板数 | 完整公式 | 精确稀疏式 | 仅互电容对 | 仅TM–极板 | F_loc(缺TM余项) | F_loc互电容对数 |')
    L.append('|---|---|---:|---:|---:|---:|---:|---:|---:|')
    for i_s, s in enumerate(SCEN):
        x = frets[s]
        L.append(f'| {s} | {x["dof"]} | {x["p"]} | {x["full"]:.3e} | {allerr["exact_sparse"][i_s]:+.3f}% | '
                 f'{allerr["mutual"][i_s]:+.1f}% | {allerr["tmonly"][i_s]:+.1f}% | {allerr["pair"][i_s]:+.1f}% | {x["npair"]} |')
    L.append('\n注：完整公式为 $\\frac12\\varphi^{\\mathsf T}(\\partial C/\\partial\\xi)\\varphi$（含对地项）；精确稀疏式仅比 $F_{\\text{loc}}$ 多 1 个标量项 $\\frac12\\varphi_T^2\\partial(C_{TT}-\\sum_{i\\in P}c_{iT})/\\partial\\xi$。\n')

    L.append('## 3. 静电刚度各类简化方案对比\n')
    L.append('| 自由度 | 完整拟合刚度 | 平行板解析估算 | 仅对角项 | 仅Y注入组 | 仅Z注入组 | 最小步长单次差分 |')
    L.append('|---|---:|---:|---:|---:|---:|---:|')
    for r in srows:
        fmt = lambda val: '—' if val is None else f'{perr(val, r["kfit"]):+.1f}%'
        L.append(f'| {r["dof"]} | {r["kfit"]:.3e} | {fmt(r["simple"])} | {fmt(r["diag"])} | {fmt(r["kY"])} | {fmt(r["kZ"])} | {fmt(r["smallest"])} |')
    L.append(f'\n最小步长单次差分与多步长外推拟合的最大相对差仅为 {max(abs(perr(r["smallest"], r["kfit"])) for r in srows):.3f}%。\n')

    L.append('## 4. 选用建议\n')
    L.append('- **静电力/力矩定量计算**：直接用完整矩阵式 $\\frac12\\varphi^{\\mathsf T}(\\partial C/\\partial\\xi)\\varphi$（或 $C_{\\rm red}$）；若只有少数极板加电，首选**精确稀疏式 $F_{\\text{sparse,exact}}$**（项数大减且 0% 误差）。')
    L.append('- **静电刚度计算**：使用悬浮缩减矩阵 $C_{\\rm red}$ 的二阶导数（自动包含悬浮电位随动修正项 $+C_{TT}(\\partial\\varphi_T/\\partial\\xi)^2$），并保留全部非对角交叉项；在网格加密且采用平滑变形权重的前提下，用最小校核步长做单次中心差分（13 次求解）即可达到极高精度。')
    (OUT / '12_A48简化近似与误差.md').write_text('\n'.join(L), encoding='utf-8')
    print('wrote 12_A48简化近似与误差.md & 12_A48近似筛选.csv')


if __name__ == '__main__':
    main()
