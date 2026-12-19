#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 COMSOL 6.3 发布模型补上支撑板 εr=2.1 的实际生效补丁（ChargeConservation cc_sup）。
用法: python 计算脚本/apply_support_eps.py <in.mph> <out.mph>
依赖：mph (pip install mph) + COMSOL 6.3。脚本不改写输入文件。"""
import argparse, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixed_mesh_stiffness import enable_support_dielectric
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--cores',type=int,default=4); a=ap.parse_args()
    import mph
    c=mph.start(cores=a.cores); m=c.load(str(Path(a.inp).resolve()))
    try:
        domains=enable_support_dielectric(m.java.component('comp1'))
        m.save(str(Path(a.out).resolve()))
        print('support domains',domains,'saved',a.out)
    finally:
        c.clear()
if __name__=='__main__': main()