#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从零构建六自由度电容位移传感器敏感探头 COMSOL 6.3 模型（A48 / B48 / C48）。

特点：
1. 完全按题目参数表与 A48（或 B48/C48）几何坐标从零建模（27 域：2 mm 外框架壳 + 空气 + TM + 6 支撑板 + 18 极板）。
2. 所有域/边界选择均通过几何坐标自动识别（Ball/Box 选择），不硬编码任何 COMSOL 内部域号。
3. 显式添加 ChargeConservation (cc_sup, userdef εr=2.1) 解决 COMSOL 6.3 默认 FreeSpace 忽略支撑板材料 εr 的问题。
4. 可选开启空气域局部网格加密（--air-hmax），供固定网格 Laplace 自由变形与 Maxwell 应力张量刚度验证使用。

用法：
  python 计算脚本/build_model_A48.py --layout A48 --out _work/model_A48_rebuilt.mph [--air-hmax 0.002]
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np

LAYOUTS = {
    # (X_gap_mm, Y_gap_mm): Z 面均为 A48 口字型（48x48 包络，Z 口间隙 2.17 mm）
    'A48': (4.0, 4.0),
    'B48': (2.0, 2.0),
    'C48': (14.08, 6.585),
}


def plate_specs(layout: str):
    """返回 18 块极板的 (编号1..18, 名称, corner_pos_m, size_m)。"""
    xg_mm, yg_mm = LAYOUTS[layout]
    xg = xg_mm * 1e-3
    yg = yg_mm * 1e-3
    # X 感应: 48(Z) x 16.96(Y) x 6.2(X)
    wx = 0.01696
    yp_x = xg / 2.0
    ym_x = -(xg / 2.0 + wx)
    # Y 注入: 48(X) x 9.17(Z) x 6.2(Y); Y 感应: 48(X) x 12.83(Z) x 6.2(Y)
    hz_inj = 0.00917
    hz_sen = 0.01283
    zp_y = hz_inj / 2.0 + yg
    zm_y = -(hz_inj / 2.0 + yg + hz_sen)
    # Z 感应: 12.83(X) x 48(Y) x 6.2(Z), 外缘 +-24mm -> x in [11.17, 24] / [-24, -11.17]
    # Z 注入: 18(X) x 9.17(Y) x 6.2(Z), 外缘 +-24mm -> y in [14.83, 24] / [-24, -14.83]
    return [
        (1,  '极板1 X1感应(X+,y+)',  ( 0.030,  yp_x,   -0.024), (0.0062, wx,     0.048)),
        (2,  '极板2 X2感应(X+,y-)',  ( 0.030,  ym_x,   -0.024), (0.0062, wx,     0.048)),
        (3,  '极板3 X3感应(X-,y+)',  (-0.0362, yp_x,   -0.024), (0.0062, wx,     0.048)),
        (4,  '极板4 X4感应(X-,y-)',  (-0.0362, ym_x,   -0.024), (0.0062, wx,     0.048)),
        (5,  '极板5 Y5注入(Y+)',     (-0.024,  0.029,  -hz_inj/2), (0.048, 0.0062, hz_inj)),
        (6,  '极板6 Y6注入(Y-)',     (-0.024, -0.0352, -hz_inj/2), (0.048, 0.0062, hz_inj)),
        (7,  '极板7 Y7感应(Y+,z+)',  (-0.024,  0.029,   zp_y),  (0.048, 0.0062, hz_sen)),
        (8,  '极板8 Y8感应(Y+,z-)',  (-0.024,  0.029,   zm_y),  (0.048, 0.0062, hz_sen)),
        (9,  '极板9 Y9感应(Y-,z+)',  (-0.024, -0.0352,  zp_y),  (0.048, 0.0062, hz_sen)),
        (10, '极板10 Y10感应(Y-,z-)',(-0.024, -0.0352,  zm_y),  (0.048, 0.0062, hz_sen)),
        (11, '极板11 Z11感应(Z+,x+)',( 0.01117,-0.024,  0.029), (0.01283, 0.048, 0.0062)),
        (12, '极板12 Z12感应(Z+,x-)',(-0.024,  -0.024,  0.029), (0.01283, 0.048, 0.0062)),
        (13, '极板13 Z13感应(Z-,x+)',( 0.01117,-0.024, -0.0352),(0.01283, 0.048, 0.0062)),
        (14, '极板14 Z14感应(Z-,x-)',(-0.024,  -0.024, -0.0352),(0.01283, 0.048, 0.0062)),
        (15, '极板15 Z15注入(Z+,y+)',(-0.009,  0.01483, 0.029), (0.018,  0.00917,0.0062)),
        (16, '极板16 Z16注入(Z+,y-)',(-0.009, -0.024,   0.029), (0.018,  0.00917,0.0062)),
        (17, '极板17 Z17注入(Z-,y+)',(-0.009,  0.01483,-0.0352),(0.018,  0.00917,0.0062)),
        (18, '极板18 Z18注入(Z-,y-)',(-0.009, -0.024,  -0.0352),(0.018,  0.00917,0.0062)),
    ]


def support_specs():
    return [
        ('b_sXp', '支撑板 X+ (2mm, εr=2.1)', ( 0.0362, -0.025, -0.025), (0.002, 0.05, 0.05)),
        ('b_sXm', '支撑板 X- (2mm, εr=2.1)', (-0.0382, -0.025, -0.025), (0.002, 0.05, 0.05)),
        ('b_sYp', '支撑板 Y+ (2mm, εr=2.1)', (-0.025,  0.0352, -0.025), (0.05, 0.002, 0.05)),
        ('b_sYm', '支撑板 Y- (2mm, εr=2.1)', (-0.025, -0.0372, -0.025), (0.05, 0.002, 0.05)),
        ('b_sZp', '支撑板 Z+ (2mm, εr=2.1)', (-0.025, -0.025,  0.0352), (0.05, 0.05, 0.002)),
        ('b_sZm', '支撑板 Z- (2mm, εr=2.1)', (-0.025, -0.025, -0.0372), (0.05, 0.05, 0.002)),
    ]


def _pick_domain_by_point(comp, tag, pt):
    s = comp.selection().create(tag, 'Ball')
    s.set('entitydim', '3')
    s.set('posx', repr(pt[0])); s.set('posy', repr(pt[1])); s.set('posz', repr(pt[2]))
    s.set('r', '0.0002')
    doms = [int(x) for x in s.entities()]
    if len(doms) != 1:
        raise RuntimeError(f'{tag} at {pt} matched domains {doms} (expected 1)')
    return doms[0]


def build_model(layout: str, out_path: Path, air_hmax: float | None = None, hauto: int = 3, cores: int = 4, solve: bool = True):
    import mph
    client = mph.start(cores=cores)
    try:
        m = client.create(f'probe_{layout}')
        j = m.java
        comp = j.component().create('comp1', True)
        g = comp.geom().create('geom1', 3)
        g.lengthUnit('m')

        def add_block(tag, label, pos, size):
            b = g.create(tag, 'Block')
            b.label(label)
            b.set('base', 'corner')
            b.set('pos', [repr(x) for x in pos])
            b.set('size', [repr(x) for x in size])
            return b

        add_block('b_outer', '外廓 80.4×78.4×78.4（金属框架外表面）', (-0.0402, -0.0392, -0.0392), (0.0804, 0.0784, 0.0784))
        add_block('b_cav2',  '内腔 76.4×74.4×74.4（框架内表面，差集用）', (-0.0382, -0.0372, -0.0372), (0.0764, 0.0744, 0.0744))
        df = g.create('dif_frame', 'Difference')
        df.label('金属外框架（2mm 壳，内壁接地）')
        df.selection('input').set(['b_outer'])
        df.selection('input2').set(['b_cav2'])

        add_block('b_cav', '内腔空气域 (76.4×74.4×74.4)', (-0.0382, -0.0372, -0.0372), (0.0764, 0.0744, 0.0744))
        add_block('b_TM',  'TM 检验质量 50×50×50', (-0.025, -0.025, -0.025), (0.05, 0.05, 0.05))

        sub_tags = ['b_TM']
        sups = support_specs()
        for tag, lbl, pos, sz in sups:
            add_block(tag, lbl, pos, sz)
            sub_tags.append(tag)

        plates = plate_specs(layout)
        for idx, lbl, pos, sz in plates:
            tag = f'b_e{idx}'
            add_block(tag, lbl, pos, sz)
            sub_tags.append(tag)

        da = g.create('dif_air', 'Difference')
        da.label('空气域 = 内腔 − 实体（差集）')
        da.set('keep', True)
        da.set('keepsubtract', True)
        da.selection('input').set(['b_cav'])
        da.selection('input2').set(sub_tags)
        g.run()

        # 自动按中心坐标识别域号（不硬编码！）
        tm_dom = _pick_domain_by_point(comp, 'sel_TM', (0.0, 0.0, 0.0))
        air_dom = _pick_domain_by_point(comp, 'sel_air', (0.0, 0.0, 0.027))
        sup_doms = []
        for i, (tag, lbl, pos, sz) in enumerate(sups, 1):
            c = tuple(p + s / 2.0 for p, s in zip(pos, sz))
            sup_doms.append(_pick_domain_by_point(comp, f'sel_sup_{i}', c))
        elec_doms = {}
        for idx, lbl, pos, sz in plates:
            c = tuple(p + s / 2.0 for p, s in zip(pos, sz))
            elec_doms[idx] = _pick_domain_by_point(comp, f'sel_e{idx}', c)

        # 支撑板材料（标注用；静电场由 cc_sup 显式接入 εr=2.1）
        mat = comp.material().create('mat_sup', 'Common')
        mat.label('极板支撑板 (εr=2.1)')
        mat.selection().set(sup_doms)
        mat.propertyGroup('def').set('relpermittivity', ['2.1'])

        # 静电场物理场
        es = comp.physics().create('es', 'Electrostatics', 'geom1')
        cc = es.feature().create('cc_sup', 'ChargeConservation')
        cc.label('支撑板介质 (εr=2.1)')
        cc.selection().set(sup_doms)
        cc.set('epsilonr_mat', 'userdef')
        cc.set('epsilonr', '2.1')

        # 6 个内腔壁面接地（Box 边界选择）
        eps_b = 1e-4
        walls = [
            ('gnd1', '内腔壁 X+（接地）', ( 0.0382-eps_b,  0.0382+eps_b, -0.0372-eps_b,  0.0372+eps_b, -0.0372-eps_b,  0.0372+eps_b)),
            ('gnd2', '内腔壁 X-（接地）', (-0.0382-eps_b, -0.0382+eps_b, -0.0372-eps_b,  0.0372+eps_b, -0.0372-eps_b,  0.0372+eps_b)),
            ('gnd3', '内腔壁 Y+（接地）', (-0.0382-eps_b,  0.0382+eps_b,  0.0372-eps_b,  0.0372+eps_b, -0.0372-eps_b,  0.0372+eps_b)),
            ('gnd4', '内腔壁 Y-（接地）', (-0.0382-eps_b,  0.0382+eps_b, -0.0372-eps_b, -0.0372+eps_b, -0.0372-eps_b,  0.0372+eps_b)),
            ('gnd5', '内腔壁 Z+（接地）', (-0.0382-eps_b,  0.0382+eps_b, -0.0372-eps_b,  0.0372+eps_b,  0.0372-eps_b,  0.0372+eps_b)),
            ('gnd6', '内腔壁 Z-（接地）', (-0.0382-eps_b,  0.0382+eps_b, -0.0372-eps_b,  0.0372+eps_b, -0.0372-eps_b, -0.0372+eps_b)),
        ]
        for gtag, glbl, (x0, x1, y0, y1, z0, z1) in walls:
            sb = comp.selection().create(f'sel_{gtag}', 'Box')
            sb.set('entitydim', '2')
            sb.set('condition', 'inside')
            sb.set('xmin', repr(x0)); sb.set('xmax', repr(x1))
            sb.set('ymin', repr(y0)); sb.set('ymax', repr(y1))
            sb.set('zmin', repr(z0)); sb.set('zmax', repr(z1))
            gf = es.feature().create(gtag, 'Ground', 2)
            gf.label(glbl)
            gf.selection().named(f'sel_{gtag}')

        # 19 个域终端（19 = TM，1..18 = 极板）
        t19 = es.feature().create('term1', 'DomainTerminal', 3)
        t19.label('终端 19 = TM（悬浮 Q=0）')
        t19.selection().set([tm_dom])
        t19.set('TerminalName', '19')
        t19.set('TerminalType', 'Charge')
        t19.set('Q0', '0')
        for idx, lbl, _, _ in plates:
            tf = es.feature().create(f'term{idx+1}', 'DomainTerminal', 3)
            tf.label(f'终端 {lbl}')
            tf.selection().set([elec_doms[idx]])
            tf.set('TerminalName', str(idx))
            tf.set('TerminalType', 'Charge')
            tf.set('Q0', '0')

        # 网格
        mesh = comp.mesh().create('mesh1')
        mesh.feature('size').set('hauto', hauto)
        ftet = mesh.create('ftet1', 'FreeTet')
        if air_hmax is not None:
            sza = ftet.feature().create('size_air', 'Size')
            sza.selection().geom('geom1', 3)
            sza.selection().set([air_dom])
            sza.set('custom', True)
            sza.set('hmaxactive', True)
            sza.set('hmax', repr(float(air_hmax)))
        mesh.run()

        # 研究：稳态源扫描（收紧相对容差至 1e-10，消除默认 1e-3 CG 迭代噪声）
        std = j.study().create('std1')
        std.create('stsw', 'StationarySourceSweep')
        ge = j.result().numerical().create('gev1', 'EvalGlobalMatrix')
        ge.set('expr', 'root.comp1.es.Cinv')
        ge.set('dataseries', 'sum')
        ge.set('trans', 'inverse')
        ge.set('unit', 'F')

        if solve:
            std.showAutoSequences('all')
            for st in j.sol().tags():
                try:
                    j.sol(st).feature('s1').set('stol', '1e-10')
                except Exception:
                    pass
            std.run()
            C = np.array(ge.getReal())
            print(f'Solved {layout}: elems={mesh.getNumElem()}, TM={C[18,18]*1e12:.5f} pF, '
                  f'sym={np.max(np.abs(C-C.T))*1e12:.2e} pF, minEig={np.linalg.eigvalsh(C).min()*1e12:.3f} pF')

        out_path.parent.mkdir(parents=True, exist_ok=True)
        m.save(str(out_path.resolve()))
        print(f'Saved {out_path} (domains: TM={tm_dom}, air={air_dom}, sup={sup_doms})')
    finally:
        client.clear()


def main():
    ap = argparse.ArgumentParser(description='从零构建六自由度探头 COMSOL 6.3 模型')
    ap.add_argument('--layout', choices=list(LAYOUTS), default='A48')
    ap.add_argument('--out', required=True)
    ap.add_argument('--air-hmax', type=float, default=None, help='空气域最大单元尺寸 (m)，如 0.002')
    ap.add_argument('--hauto', type=int, default=3)
    ap.add_argument('--cores', type=int, default=4)
    ap.add_argument('--no-solve', action='store_true')
    args = ap.parse_args()
    build_model(args.layout, Path(args.out), args.air_hmax, args.hauto, args.cores, solve=not args.no_solve)


if __name__ == '__main__':
    main()
