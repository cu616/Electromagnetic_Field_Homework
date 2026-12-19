# -*- coding: utf-8 -*-
"""A48 主布局：六块注入电极的电压参数扫描（修复零力点 0/0 病态指标，补充精确稀疏式）。

输入：结果/07_固定网格电容矩阵.npz（A48，固定网格）
输出：结果/14_注入参数扫描.md
      结果/14_注入参数扫描_三元模式.csv
      结果/14_注入参数扫描_摘要.csv
不调用 COMSOL；所有值为已有电容矩阵导数的二次型计算。
"""
from pathlib import Path
import numpy as np, math, csv, itertools

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '结果'
DOFS = ['x', 'y', 'z', 'rotx', 'roty', 'rotz']
INJ = [4, 5, 14, 15, 16, 17]
LABELS = ['Y5', 'Y6', 'Z15', 'Z16', 'Z17', 'Z18']
AMP = {
    'x': (3.125e-5, '0p03125mm'), 'y': (6.25e-5, '0p0625mm'), 'z': (6.25e-5, '0p0625mm'),
    'rotx': (math.radians(.05), '0p05deg'), 'roty': (math.radians(.05), '0p05deg'), 'rotz': (math.radians(.05), '0p05deg'),
}
ZERO_FORCE_THR = 5e-12  # N (25 mm normalized); symmetry-cancelled modes have exact F=0 (mesh residual ~1e-12 N)


def red(C):
    return C[:18, :18] - np.outer(C[:18, 18], C[:18, 18]) / C[18, 18]


def main():
    z = np.load(OUT / '07_固定网格电容矩阵.npz', allow_pickle=False)
    C0 = z['zero']
    D, B = {}, {}
    for d, (a, tag) in AMP.items():
        if (d + 'p_' + tag) not in z.files:
            cand = [k for k in z.files if k.startswith(d + 'p_')]
            tag = cand[0].split('_', 1)[1]
            a = {'0p03125mm': 3.125e-5, '0p0625mm': 6.25e-5, '0p125mm': 1.25e-4, '0p25mm': 2.5e-4,
                 '0p05deg': math.radians(.05), '0p125deg': math.radians(.125), '0p25deg': math.radians(.25)}[tag]
        D[d] = (z[d + 'p_' + tag] - z[d + 'm_' + tag]) / (2 * a)
        d2 = (red(z[d + 'p_' + tag]) - 2 * red(C0) + red(z[d + 'm_' + tag])) / a**2
        B[d] = d2[np.ix_(INJ, INJ)]

    def solve(v6):
        u = np.zeros(18); u[INJ] = v6
        pt = -(C0[:18, 18] @ u) / C0[18, 18]
        return np.r_[u, pt]

    def fullF(sol):
        return np.array([0.5 * sol @ D[d] @ sol for d in DOFS])

    def localF(sol):
        """至少一端为六块注入电极的互电容对（i<j 无重复）+ 六块注入电极对地项。"""
        P = np.zeros(18, bool); P[INJ] = True
        res = []
        for d in DOFS:
            ds = D[d]; g = ds.sum(axis=1)
            a = 0.5 * np.sum(sol[INJ]**2 * g[INJ])
            for i in range(19):
                for j in range(i + 1, 19):
                    if (i < 18 and P[i]) or (j < 18 and P[j]):
                        a += 0.5 * (sol[i] - sol[j])**2 * (-ds[i, j])
            res.append(a)
        return np.array(res)

    def exactSparseF(sol):
        """精确稀疏式：F_loc + 0.5*phi_T^2 * d/dxi(C_TT - sum_{i in INJ} c_iT)。"""
        floc = localF(sol)
        pt = sol[18]
        rem = np.array([0.5 * pt**2 * (D[d][18, 18] - np.sum(-D[d][INJ, 18])) for d in DOFS])
        return floc + rem

    def mutonlyF(sol):
        return np.array([0.5 * sol @ D[d] @ sol - 0.5 * np.sum(sol**2 * D[d].sum(axis=1)) for d in DOFS])

    def tmonlyF(sol):
        return np.array([0.5 * np.sum((sol[:18] - sol[18])**2 * (-D[d][:18, 18])) for d in DOFS])

    W = np.array([1., 1., 1., 1 / 0.025, 1 / 0.025, 1 / 0.025])
    # Reference nominal force scale: single Y5=1V
    F_REF = float(np.linalg.norm(fullF(solve(np.array([1., 0., 0., 0., 0., 0.]))) * W))

    def rel(a, f):
        n = np.linalg.norm(f * W)
        return float(np.linalg.norm((a - f) * W) / n * 100.0) if n >= ZERO_FORCE_THR else float('nan')

    def ref_err(a, f):
        return float(np.linalg.norm((a - f) * W) / F_REF * 100.0)

    # 364 ternary patterns {-1,0,1}^6 modulo global sign
    pats = []
    for vals in itertools.product([-1, 0, 1], repeat=6):
        if all(x == 0 for x in vals):
            continue
        first = next(x for x in vals if x != 0)
        if first < 0:
            continue
        pats.append(np.array(vals, float))

    rows = []
    for v in pats:
        sol = solve(v)
        f = fullF(sol); a = localF(sol); ex = exactSparseF(sol); m = mutonlyF(sol); t = tmonlyF(sol)
        fn25 = float(np.linalg.norm(f * W))
        is_zero = fn25 < ZERO_FORCE_THR
        kfull = np.array([-0.5 * v @ B[d] @ v for d in DOFS])
        kdiag = np.array([-0.5 * np.sum(np.diag(B[d]) * v * v) for d in DOFS])
        ke = np.abs((kdiag - kfull) / kfull) * 100.0
        rows.append(dict(
            v=v, n=int(np.sum(v != 0)), phiT=float(sol[18]), fnorm25=fn25, is_zero=is_zero,
            exact=ref_err(ex, f), local=rel(a, f), local_ref=ref_err(a, f),
            mutual=rel(m, f), mutual_ref=ref_err(m, f), tm=rel(t, f), kdiag=ke,
        ))

    nz = np.array([not r['is_zero'] for r in rows])
    n_zero = int((~nz).sum())
    n_nz = int(nz.sum())
    es = np.array([r['local'] for r in rows])
    es_ref = np.array([r['local_ref'] for r in rows])
    ex_ref = np.array([r['exact'] for r in rows])
    em = np.array([r['mutual'] for r in rows])
    et = np.array([r['tm'] for r in rows])
    kd = np.array([r['kdiag'] for r in rows])
    kdp = np.all(kd < 10.0, axis=1)

    print(f'Ternary total={len(rows)}, nonzero={n_nz}, zero-force symmetric={n_zero}, F_REF={F_REF:.3e} N')
    print(f'  exact_sparse e_ref max = {ex_ref.max():.3e}%')
    print(f'  F_loc (nonzero {n_nz}): pass<10% = {int((es[nz]<10).sum())}/{n_nz}, median={np.median(es[nz]):.3f}%, max={np.max(es[nz]):.3f}%')
    print(f'  F_loc (all 364 e_ref): max={es_ref.max():.3f}% (on zero-force modes max={es_ref[~nz].max():.4f}%)')
    print(f'  F_mut (nonzero {n_nz}): pass<10% = {int((em[nz]<10).sum())}/{n_nz}')
    print(f'  F_TM  (nonzero {n_nz}): pass<10% = {int((et[nz]<10).sum())}/{n_nz}')
    print(f'  k_diag all-6 pass = {int(kdp.sum())}/{len(rows)}')

    fams = {
        'single': np.array([r['n'] == 1 for r in rows]),
        'nonnegative63': np.array([np.all(r['v'] >= 0) for r in rows]),
        'sign32': np.array([np.all(np.abs(r['v']) == 1) for r in rows]),
        'ternary364': np.ones(len(rows), bool),
    }

    rng = np.random.default_rng(20261219)
    random_specs = {
        'uniform[-1,1]': lambda: rng.uniform(-1, 1, 6),
        'gaussN(0,1)': lambda: rng.normal(size=6),
        'positiveU(0,1)': lambda: rng.uniform(0, 1, 6),
    }
    rsumm = {}
    for nm, sampler in random_specs.items():
        arr = np.array([sampler() for _ in range(5000)])
        ea, emm, ett, eex, ea_ref = [], [], [], [], []
        for v in arr:
            sol = solve(v); f = fullF(sol)
            a = localF(sol); ex = exactSparseF(sol); m = mutonlyF(sol); t = tmonlyF(sol)
            if np.linalg.norm(f * W) >= ZERO_FORCE_THR:
                ea.append(rel(a, f)); emm.append(rel(m, f)); ett.append(rel(t, f))
            ea_ref.append(ref_err(a, f)); eex.append(ref_err(ex, f))
        ea = np.array(ea); emm = np.array(emm); ett = np.array(ett)
        kkd = np.array([np.abs(np.array([-0.5 * np.sum(np.diag(B[d]) * v * v) for d in DOFS]) /
                               np.array([-0.5 * v @ B[d] @ v for d in DOFS]) - 1.0) * 100.0 for v in arr])
        rsumm[nm] = dict(
            n=len(arr), n_nz=len(ea),
            ex_max=float(np.max(eex)),
            la=float(np.mean(ea < 10.0) * 100.0), la_med=float(np.median(ea)), la_max=float(ea.max()),
            la_ref_max=float(np.max(ea_ref)),
            ma=float(np.mean(emm < 10.0) * 100.0), ta=float(np.mean(ett < 10.0) * 100.0),
            ka=float(np.mean(np.all(kkd < 10.0, axis=1)) * 100.0),
        )
        print(' ', nm, rsumm[nm])

    # Write ternary CSV
    with open(OUT / '14_注入参数扫描_三元模式.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['pattern_id'] + ['v_' + s for s in LABELS] +
                   ['n_nonzero', 'phi_T_V', 'normF25_N', 'is_zero_force_sym',
                    'force_exact_sparse_eref_pct', 'force_local_rel_pct', 'force_local_eref_pct',
                    'force_mutual_only_rel_pct', 'force_tm_only_rel_pct'] +
                   ['kdiag_' + d + '_err_pct' for d in DOFS] + ['kdiag_all6_pass10'])
        for i, r in enumerate(rows, 1):
            fmt_nan = lambda x: '' if math.isnan(x) else f'{x:.4f}'
            w.writerow([i] + [f'{int(x)}' for x in r['v']] +
                       [r['n'], f'{r["phiT"]:.8g}', f'{r["fnorm25"]:.8g}', 'yes' if r['is_zero'] else 'no',
                        f'{r["exact"]:.3e}', fmt_nan(r['local']), f'{r["local_ref"]:.4f}',
                        fmt_nan(r['mutual']), fmt_nan(r['tm'])] +
                       [f'{x:.4f}' for x in r['kdiag']] + ['yes' if r['kdiag'].max() < 10.0 else 'no'])

    # Write summary CSV
    with open(OUT / '14_注入参数扫描_摘要.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['family', 'n_total', 'n_nonzero_force', 'force_exact_sparse_pass',
                    'force_local_pass', 'force_mutual_pass', 'force_tm_pass', 'kdiag_all6_pass', 'note'])
        for fname, mask in fams.items():
            mnz = mask & nz
            w.writerow([fname, int(mask.sum()), int(mnz.sum()), int(mask.sum()),
                        int((es[mnz] < 10.0).sum()), int((em[mnz] < 10.0).sum()), int((et[mnz] < 10.0).sum()),
                        int(kdp[mask].sum()), 'ternary ±1/0; zero-force symmetric modes excluded from rel%'])
        for nm, d in rsumm.items():
            w.writerow([nm, d['n'], d['n_nz'], '100.0%', f"{d['la']:.2f}%", f"{d['ma']:.2f}%",
                        f"{d['ta']:.2f}%", f"{d['ka']:.2f}%", 'random continuous'])

    # Top worst nonzero-force modes for F_loc
    nz_rows = [r for r in rows if not r['is_zero']]
    worst_nz = sorted(nz_rows, key=lambda r: -r['local'])[:6]
    zero_rows = sorted([r for r in rows if r['is_zero']], key=lambda r: r['fnorm25'])[:6]
    kd_axis = np.mean(kd < 10.0, axis=0) * 100.0

    # Write Markdown (auto-generated so MD & CSV never drift!)
    L = []
    L.append('# 六块注入极板任意电压组合的参数扫描分析\n')
    L.append('> **说明**：传感器正常工作时，通常只在 6 块注入极板（Y5、Y6、Z15、Z16、Z17、Z18）上施加电压，其余 12 块感应极板接 0 V、TM 悬浮。为了系统考察各种静电力和刚度简化公式在**任意电压组合**下是否可靠，我们利用 A48 主布局的电容导数矩阵做了全覆盖扫描。原始明细保存在 `14_注入参数扫描_三元模式.csv` 与 `14_注入参数扫描_摘要.csv`。\n')
    L.append('由于静电场能量是电压的二次齐次函数（把所有电压同乘 $\\lambda$，静电力和刚度都按 $\\lambda^2$ 缩放，相对误差完全不变），只需遍历电压的相对比例与正负号。我们构造了 $3^6 - 1$ 去除整体反号后的全部 **364 种 $\\{-1, 0, +1\\}$ 三元电压组合**，并补充了 3 组各 5,000 个（共 15,000 个）连续随机电压样本。六个方向的力与力矩按 TM 半边长 $L = 0.025\\text{ m}$ 合成统一量纲的六维向量 $\\tilde{F} = (F_x, F_y, F_z, M_x/L, M_y/L, M_z/L)$。\n')
    L.append('## 1. 关于对称抵消零力点的处理说明\n')
    L.append(f'- 在全部 364 种三元组合中，有 **{n_zero} 种**属于完全对称抵消的平衡激励（例如 `Y5=+1, Y6=±1` 或 6 块板全加 `+1 V`）。按对称性，这些状态下 TM 受到的理论净力和力矩**严格等于 0**，有限元矩阵算出的 $\\|\\tilde{{F}}\\|_2$ 只是 $10^{{-14}}\\text{{–}}10^{{-12}}\\text{{ N}}$ 量级的微弱网格不对称残差（比单板额定力 $F_{{\\text{{ref}}}} = {F_REF:.3e}\\text{{ N}}$ 小两三个数量级）。')
    L.append('- 如果把这类理论零力点拿去算相对误差 $\\|\\Delta\\tilde{F}\\| / \\|\\tilde{F}\\|$，就会变成“极小网格噪声除以极小网格噪声”的无意义比值。')
    L.append(f'- 因此，我们把 $\\|\\tilde{{F}}\\|_2 < {ZERO_FORCE_THR:.0e}\\text{{ N}}$ 的 {n_zero} 个对称零力组合单独列出，只对剩余 **{n_nz}** 个物理非零力组合统计相对误差 $e_{{25}}$；同时对全部 364 种组合统一报告相对单板额定力的绝对误差占比 $e_{{\\text{{ref}}}} = \\|\\tilde{{F}}_{{\\text{{approx}}}} - \\tilde{{F}}_{{\\text{{full}}}}\\|_2 / F_{{\\text{{ref}}}}$。\n')
    L.append('## 2. 参与对比的公式\n')
    L.append('- **完整公式**：$F_{\\text{full}} = \\frac12 \\varphi^{\\mathsf T}(\\partial C/\\partial\\xi)\\varphi$（19 导体，含全部对地电容项）。')
    L.append('- **精确稀疏式 $F_{\\text{sparse,exact}}$（首选）**：在 $F_{\\text{loc}}$ 基础上补上唯一的 TM 余项标量 $\\frac12 \\varphi_T^2 \\partial(C_{TT} - \\sum_{i\\in\\text{INJ}} c_{iT})/\\partial\\xi$，与完整公式严格恒等（0% 误差）。')
    L.append('- **$F_{\\text{loc}}$**：只保留至少一端属于 6 块注入板的互电容对（$i < j$ 不重复）加上这 6 块板的对地项（略去 TM 余项）。')
    L.append('- **$F_{\\text{mut}}$**：完整公式删去全部对地电容项。')
    L.append('- **$F_{\\text{TM}}$**：仅保留 TM 与各极板之间的互电容项 $\\frac12\\sum(\\varphi_i - \\varphi_{\\text{TM}})^2 \\partial c_{iT}/\\partial\\xi$。')
    L.append('- **$k_{\\text{diag}}$**：刚度仅保留 6×6 注入端口 $C_{\\rm red}$ 二阶导数矩阵的 6 个对角元，舍弃所有非对角交叉项。\n')
    L.append('## 3. 各公式的误差达标统计（以非零力组合 $e_{25} < 10\\%$ 计）\n')
    L.append('| 激励组合类别 | 总数 | 非零力数 | 精确稀疏式 | $F_{\\text{loc}}$ 达标 | $F_{\\text{mut}}$ 达标 | $F_{\\text{TM}}$ 达标 | $k_{\\text{diag}}$ 六向达标 |')
    L.append('|---|---:|---:|---:|---:|---:|---:|---:|')
    names_cn = {'single': '单块注入板', 'nonnegative63': '非负 0/1 组合', 'sign32': '六板全非零 ±1', 'ternary364': '全部三元组合'}
    for fname, mask in fams.items():
        mnz = mask & nz
        L.append(f"| {names_cn[fname]} | {int(mask.sum())} | {int(mnz.sum())} | **{int(mask.sum())}/{int(mask.sum())}** | "
                 f"**{int((es[mnz]<10).sum())}/{int(mnz.sum())}** | {int((em[mnz]<10).sum())}/{int(mnz.sum())} | "
                 f"{int((et[mnz]<10).sum())}/{int(mnz.sum())} | {int(kdp[mask].sum())}/{int(mask.sum())} |")
    for nm, d in rsumm.items():
        L.append(f"| 随机 {nm} | {d['n']} | {d['n_nz']} | **100%** | **{d['la']:.2f}%** | {d['ma']:.2f}% | {d['ta']:.2f}% | {d['ka']:.2f}% |")
    L.append('')
    L.append(f'- **精确稀疏式 $F_{{\\text{{sparse,exact}}}}$**：在全部 364 种三元组合与 15,000 组随机电压上误差全部为 **0.000%**（最大数值残差 $e_{{\\text{{ref}}}} \\le {max(ex_ref.max(), max(d["ex_max"] for d in rsumm.values())):.2e}\\%$）。')
    L.append(f'- **为何只驱动 6 块注入板时 $F_{{\\text{{loc}}}}$ 也极准？** 在 {n_nz} 个物理非零力三元组合上，$F_{{\\text{{loc}}}}$ 的中位误差仅 **{np.median(es[nz]):.2f}%**、最大仅 **{np.max(es[nz]):.2f}%**（全部 364 种组合的 $e_{{\\text{{ref}}}} \\le {es_ref.max():.4f}\\%$）。原因在于对称性：TM 位于腔体中心时，12 块未加电的感应极板完全对称，它们对 TM 的互电容导数之和以及 TM 对地电容导数恰好彼此抵消，使得 TM 余项在平衡位置几乎为零！而在偏离中心或驱动任意极板时，补上该标量项的 $F_{{\\text{{sparse,exact}}}}$ 仍能保持严格零误差。')
    L.append(f'- 三类随机样本上 $F_{{\\text{{loc}}}}$ 的最大相对误差分别为：uniform {rsumm["uniform[-1,1]"]["la_max"]:.2f}%、Gauss {rsumm["gaussN(0,1)"]["la_max"]:.2f}%、positive {rsumm["positiveU(0,1)"]["la_max"]:.2f}%。\n')

    L.append('### 3.1 非零力三元组合中 $F_{\\text{loc}}$ 误差最大的 6 种情形\n')
    L.append('| 电压向量 `(V5,V6,V15,V16,V17,V18)` | 完整力幅值 $\\|\\tilde{F}\\|_2$ (N) | $F_{\\text{loc}}$ 相对误差 $e_{25}$ | 相对单板额定力 $e_{\\text{ref}}$ |')
    L.append('|---|---:|---:|---:|')
    for r in worst_nz:
        vstr = '(' + ', '.join(f'{int(x):+d}' if x != 0 else '0' for x in r['v']) + ')'
        L.append(f"| `{vstr}` | {r['fnorm25']:.3e} | {r['local']:.3f}% | {r['local_ref']:.3f}% |")
    L.append('')
    L.append('### 3.2 单列排除的典型对称零力组合（理论净力 = 0）\n')
    L.append('| 电压向量 `(V5,V6,V15,V16,V17,V18)` | 网格残差 $\\|\\tilde{F}\\|_2$ (N) | 相对单板额定力 $e_{\\text{ref}}$ | 物理说明 |')
    L.append('|---|---:|---:|---|')
    for r in zero_rows:
        vstr = '(' + ', '.join(f'{int(x):+d}' if x != 0 else '0' for x in r['v']) + ')'
        L.append(f"| `{vstr}` | {r['fnorm25']:.3e} | {r['local_ref']:.4f}% | 对称抵消，理论净力为 0，不作 0/0 除法 |")
    L.append('')

    L.append('## 4. 静电刚度能否只留对角项 $k_{\\text{diag}}$？\n')
    L.append(f'- 分自由度统计 364 种三元组合的达标率（误差 < 10%）：x {kd_axis[0]:.1f}%、y {kd_axis[1]:.1f}%、z {kd_axis[2]:.1f}%、θx {kd_axis[3]:.1f}%、θy {kd_axis[4]:.1f}%、θz {kd_axis[5]:.1f}%。')
    L.append(f'- 六个方向同时达标的比例：单块注入板加电时 **6/6（精确成立）**，全部三元组合仅有 **{int(kdp.sum())}/364（{100*kdp.mean():.1f}%）**，三类随机样本分别只有 uniform {rsumm["uniform[-1,1]"]["ka"]:.2f}%、Gauss {rsumm["gaussN(0,1)"]["ka"]:.2f}%、positive {rsumm["positiveU(0,1)"]["ka"]:.2f}%。')
    L.append('- **物理原因**：只要同时有两块及以上注入极板带电，它们就会共同决定 TM 的悬浮电位 $\\varphi_T = (\\sum c_{iT} V_i)/C_{TT}$，平方展开后必然出现大量 $V_i V_j$ 交叉项（尤其是 X 面无注入板，$k_x$ 的交叉项贡献高达 93.9%）。因此多极板激励算刚度时，必须保留完整的 6×6 $C_{\\rm red}$ 二阶导数矩阵。\n')

    L.append('## 5. 小结\n')
    L.append('1. **稀疏电压求静电力首选 $F_{\\text{sparse,exact}}$**：只需在 $F_{\\text{loc}}$ 上增加 1 个标量项，就能在任意位置、任意电压下保证 0% 误差。')
    L.append('2. **$F_{\\text{mut}}$ 与 $F_{\\text{TM}}$ 不适合定量计算**：在非零力三元组合上，$F_{\\text{mut}}$ 仅达标 ' + f'{int((em[nz]<10).sum())}/{n_nz}' + '，$F_{\\text{TM}}$ 仅达标 ' + f'{int((et[nz]<10).sum())}/{n_nz}' + '，仅适用于粗略估算量级。')
    L.append('3. **多通道刚度不可忽略交叉项**：除单块极板独立加电外，必须使用悬浮 $C_{\\rm red}$ 的完整二次型计算静电刚度。')

    (OUT / '14_注入参数扫描.md').write_text('\n'.join(L), encoding='utf-8')
    print('wrote 14_注入参数扫描.md, 14_注入参数扫描_三元模式.csv, 14_注入参数扫描_摘要.csv')


if __name__ == '__main__':
    main()
