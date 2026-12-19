#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把已提交的结果数据组装成自包含的交互式 HTML 演示页。

读取:  结果/01_麦克斯韦电容矩阵_19x19_pF.csv；结果/06_*；结果/07_*
写出:  演示/六自由度探头交互演示.html（内联 CSS/JS/数据，可离线打开）
模板:  演示/src/index.template.html / demo.css / demo.js
"""
from pathlib import Path
import csv, json, math
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / '结果'
SRC = ROOT / '演示' / 'src'
OUT = ROOT / '演示' / '六自由度探头交互演示.html'

PLATE_NAMES = [
    'X1 感应（X+, y+）', 'X2 感应（X+, y−）', 'X3 感应（X−, y+）', 'X4 感应（X−, y−）',
    'Y5 注入（Y+）', 'Y6 注入（Y−）',
    'Y7 感应（Y+, z+）', 'Y8 感应（Y+, z−）', 'Y9 感应（Y−, z+）', 'Y10 感应（Y−, z−）',
    'Z11 感应（Z+, x+）', 'Z12 感应（Z+, x−）', 'Z13 感应（Z−, x+）', 'Z14 感应（Z−, x−）',
    'Z15 注入（Z+, y+）', 'Z16 注入（Z+, y−）', 'Z17 注入（Z−, y+）', 'Z18 注入（Z−, y−）',
]
INJ = {4, 5, 14, 15, 16, 17}
GROUPS = [('X 感应', [0,1,2,3]), ('Y 注入', [4,5]), ('Y 感应', [6,7,8,9]), ('Z 感应', [10,11,12,13]), ('Z 注入', [14,15,16,17])]
SYMBOL = {'x':'x','y':'y','z':'z','rotx':'θx','roty':'θy','rotz':'θz'}
NAME = {'x':'x 平移','y':'y 平移','z':'z 平移','rotx':'绕 x 转动','roty':'绕 y 转动','rotz':'绕 z 转动'}
CHANNELS = [
    {'id':'x', 'symbol':'x', 'expr':'Q3 + Q4 − (Q1 + Q2)', 'pos':[3,4], 'neg':[1,2], 'note':'X− 面两板 − X+ 面两板'},
    {'id':'y', 'symbol':'y', 'expr':'Q9 + Q10 − (Q7 + Q8)', 'pos':[9,10], 'neg':[7,8], 'note':'Y− 面两板 − Y+ 面两板'},
    {'id':'z', 'symbol':'z', 'expr':'Q13 + Q14 − (Q11 + Q12)', 'pos':[13,14], 'neg':[11,12], 'note':'Z− 面两板 − Z+ 面两板'},
    {'id':'rotx', 'symbol':'θx', 'expr':'Q7 + Q10 − (Q8 + Q9)', 'pos':[7,10], 'neg':[8,9], 'note':'Y 面四板的对角差动组合'},
    {'id':'roty', 'symbol':'θy', 'expr':'Q11 + Q14 − (Q12 + Q13)', 'pos':[11,14], 'neg':[12,13], 'note':'Z 面四板的对角差动组合'},
    {'id':'rotz', 'symbol':'θz', 'expr':'Q1 + Q4 − (Q2 + Q3)', 'pos':[1,4], 'neg':[2,3], 'note':'X 面四板的对角差动组合'},
]

def read_csv_numbers(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    names = [r[0] for r in rows[1:]]
    nums = np.array([[float(v) for v in r[1:]] for r in rows[1:]], dtype=float)
    return names, nums

def load():
    C = np.loadtxt(RES / '01_麦克斯韦电容矩阵_19x19_pF.csv', delimiter=',', skiprows=1)
    ch_names, H = read_csv_numbers(RES / '06_六自由度通道灵敏度_25mm归一.csv')
    _, X = read_csv_numbers(RES / '06_六自由度通道串扰_列归一.csv')
    with open(RES / '07_固定网格六自由度刚度.csv', encoding='utf-8-sig', newline='') as f:
        summary = {r['dof']: r for r in csv.DictReader(f)}
    with open(RES / '07_固定网格刚度逐步长.csv', encoding='utf-8-sig', newline='') as f:
        steprows = list(csv.DictReader(f))
    with np.load(RES / '07_固定网格电容矩阵.npz', allow_pickle=False) as z:
        meta = json.loads(str(z['meta']))
        mats = [np.array(z[k], dtype=float) for k in z.files if k != 'meta']
        zero = np.array(z['zero'], dtype=float)
    return {'C': C, 'H': H, 'X': X, 'summary': summary, 'steprows': steprows,
            'meta': meta, 'mats': mats, 'zero': zero, 'ch_names': ch_names}

def build_data(q):
    C = q['C']; H = q['H']; X = q['X']; summary = q['summary']; meta = q['meta']
    plates = []
    for i, name in enumerate(PLATE_NAMES):
        plates.append({'id': i + 1, 'name': name, 'short': name.split()[0],
                       'kind': 'inject' if i in INJ else 'sense',
                       'tm': float(abs(C[i, 18])), 'self': float(C[i, i])})
    groups = []
    for gname, idx in GROUPS:
        vals = [abs(float(C[i, 18])) for i in idx]
        groups.append({'name': gname, 'min': min(vals), 'max': max(vals)})
    steps_by_dof = {}
    for r in q['steprows']: steps_by_dof.setdefault(r['dof'], []).append(r)
    stiffness = []
    for dof in ['x','y','z','rotx','roty','rotz']:
        s = summary[dof]; fit = float(s['k_fixedmesh_fit'])
        steps = []
        for r in sorted(steps_by_dof[dof], key=lambda r: float(r['amplitude_SI'])):
            a = float(r['amplitude_SI']); k = float(r['k -0.5 vT C2 v'])
            if dof.startswith('rot'):
                label = ('%.3g' % math.degrees(a)) + '°'
            else:
                label = ('%.4g' % (a * 1e6)) + ' μm'
            excluded = (dof == 'x' and abs(a - 5e-4) < 1e-12)
            steps.append({'ampLabel': label, 'k': k, 'devPct': (k / fit - 1.0) * 100.0, 'excluded': excluded})
        _inc = [st['k'] for st in steps if not st['excluded']]
        _spread = (max(_inc) - min(_inc)) / abs(sum(_inc) / len(_inc)) * 100.0
        stiffness.append({'id': dof, 'symbol': SYMBOL[dof], 'name': NAME[dof], 'unit': s['unit'],
                          'isRot': dof.startswith('rot'), 'fit': fit, 'spread': float(_spread),
                          'old': float(s['k_old_remesh']),
                          'analytic': (float(s['k_simple_analytic']) if s['k_simple_analytic'] else None),
                          'steps': steps})
    sv = np.linalg.svd(H, compute_uv=False)
    yy, xx = np.indices(X.shape)
    off = np.where(yy != xx, np.abs(X), -1.0)
    top_idx = np.dstack(np.unravel_index(np.argsort(-off.ravel()), off.shape))[0][:5]
    labels = ['x','y','z','θx','θy','θz']
    max_cross = float(np.max(np.abs(X - np.eye(6))))
    readout = {'labels': labels, 'H': H.tolist(), 'X': X.tolist(), 'singular': sv.tolist(),
               'cond': float(sv[0] / sv[-1]), 'maxCrosstalk': max_cross,
               'topCouplings': [{'from': int(j), 'to': int(i), 'value': float(X[i, j])} for i, j in top_idx],
               'channels': CHANNELS}
    sym0 = float(np.max(np.abs(q['zero'] - q['zero'].T)) * 1e12)
    eigmin = float(np.linalg.eigvalsh(q['zero'] * 1e12).min())
    maxsym_all = float(max(np.max(np.abs(m - m.T)) for m in q['mats']) * 1e12)
    zero_diff = float(np.max(np.abs(q['zero'] * 1e12 - C)))
    verification = {'mesh_elements': meta['mesh_elements'], 'n_cases': len(meta['cases']) + 1,
                    'zero_diff_pf': zero_diff, 'max_sym_all_pf': maxsym_all,
                    'model_sha': meta['model_sha256'], 'tm_self': float(C[18, 18]),
                    'sym_original': sym0, 'eigmin': eigmin}
    return {'plates': plates, 'matrix': C.tolist(), 'groups': groups,
            'matrixStats': {'sym': sym0, 'eigmin': eigmin, 'tmSelf': float(C[18,18])},
            'stiffness': stiffness, 'readout': readout, 'verification': verification}

def main():
    q = load()
    d = build_data(q)
    tpl = (SRC / 'index.template.html').read_text(encoding='utf-8')
    css = (SRC / 'demo.css').read_text(encoding='utf-8')
    js = (SRC / 'demo.js').read_text(encoding='utf-8')
    C = q['C']
    v_inj = np.zeros(18); v_inj[list(INJ)] = 1.0
    phi_tm = float(-(C[:18, 18] @ v_inj) / C[18, 18])
    ver = d['verification']
    max_spread = max(r['spread'] for r in d['stiffness'])
    def fmt_sci(val):
        if val == 0: return '0'
        s = f'{val:.2e}'; base, exp = s.split('e')
        sup_map = str.maketrans('-+0123456789', '⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹')
        return f'{base}×10{str(int(exp)).translate(sup_map)}'
    reps = {
        '__MESH_ELEMS__': f"{ver['mesh_elements']:,}",
        '__MAX_SPREAD__': f"{max_spread:.2f}",
        '__COND_NUM__': f"{d['readout']['cond']:.2f}",
        '__MAX_CROSSTALK__': f"{d['readout']['maxCrosstalk']*100:.2f}",
        '__N_CASES__': str(ver['n_cases']),
        '__ZERO_DIFF__': fmt_sci(ver['zero_diff_pf']),
        '__PHI_TM__': f"{phi_tm:.4f}",
        '__SYM_ORIG__': fmt_sci(ver['sym_original']),
        '__TM_SELF__': f"{ver['tm_self']:.3f}",
        '__EIG_MIN__': f"{ver['eigmin']:.3f}",
        '__MAX_SYM_ALL__': fmt_sci(ver['max_sym_all_pf']),
        '__SV_LIST__': ', '.join(f'{x:.2f}' for x in d['readout']['singular']),
        '__MODEL_SHA__': (ver['model_sha'][:8] + '…') if ver['model_sha'] else '—',
    }
    for k, val in reps.items():
        tpl = tpl.replace(k, val)
    data_json = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    html = tpl.replace('__DEMO_CSS__', css).replace('__DEMO_DATA__', data_json).replace('__DEMO_JS__', js)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding='utf-8')
    print('wrote', OUT, 'bytes', OUT.stat().st_size)
    print('plates', len(d['plates']), 'stiffness', len(d['stiffness']), 'steps', sum(len(r['steps']) for r in d['stiffness']))
    print('channel cond', round(d['readout']['cond'],3), 'crosstalk', round(d['readout']['maxCrosstalk'],5))

if __name__ == '__main__':
    main()