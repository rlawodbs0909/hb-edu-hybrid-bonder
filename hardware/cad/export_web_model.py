"""Export the v3 cell part list, stations and bonder keyframes as JSON for the WebGL digital twin
(simulation/hb-edu-digital-twin.html) and the demo videos.      python export_web_model.py hb3.json
The work pieces the twin moves on its own (carrier, dies, coupon) are generated in the page."""
import json
import sys

import numpy as np

import hbedu_v3_cad as V

STAGE_XY = ('Stage_X_Carriage', 'Theta_Rotary_Stage', 'Piezo_Flexure_Stage', 'Vacuum_Chuck_Ceramic')
STAGE_Y = ('Stage_Y_Carriage', 'Stage_X_Guide_F', 'Stage_X_Guide_B')


def part(a, n, k, p, m, g):
    if n in STAGE_XY: g = 'sxy'
    if n in STAGE_Y: g = 'sy'
    if n == 'Target_Wafer_100mm': g = 'twaf'
    d = dict(n=n, k=k, m=m, g=g)
    if k == 'box':
        d.update(c=np.round(p['center'], 3).tolist(), s=p['size'].tolist(), R=np.round(p['R'], 6).tolist())
    else:
        d.update(b=np.round(p['base'], 3).tolist(), a=p['axis'].tolist(), h=float(p['h']))
        d.update(r=p['r']) if k == 'cyl' else d.update(ro=p['ro'], ri=p['ri'])
    return d


HB = dict(parts=[part(*p) for p in V.PARTS], mat={k: list(v) for k, v in V.MAT.items()},
          k=dict(HOME=V.HOME.tolist(), TD=V.TD, DIE=V.DIE, PITCH=V.PITCH, SITES=V.SITES, ZT=V.ZT, IRX=V.IRX, PRX=V.PRX,
                 CAR=V.CAR.tolist(), CAR_TOP=V.CAR_TOP, WT=V.WT, WAFER_TOP=V.WAFER_TOP, PIVOT=V.FLIP_PIVOT.tolist(),
                 PAD_GAP=V.PAD_GAP, FLIP=V.FLIP.tolist(), FLIP_TIP_Z=V.FLIP_TIP_Z, ST={k: list(v) for k, v in V.STATIONS.items()},
                 AX=V.AX, CX=V.CX, LPX=V.LPX, BENCH_Z=V.BZ, RS={k: list(v) for k, v in V.RS.items()}, TRACK_Y=V.TRACK_Y,
                 HAND_Y0=V.HAND_Y0, SRD_DOWN=V.SRD_DOWN, PIN_STROKE=V.PIN_STROKE, BLADE_GAP=V.BLADE_GAP,
                 NEEDLE=list(V.GONIO_NEEDLE), HMI=dict(c=[800, -350, V.BZ + 340], w=230, h=150, t=10, rot=-20),
                 COUPON=list(V.COUPON), SLOTS=V.OVEN_SLOTS, KEYS=V.KEYS, DUR=V.DUR))
json.dump(HB, open(sys.argv[1] if len(sys.argv) > 1 else 'hb3.json', 'w'), default=float, separators=(',', ':'))
print(len(HB['parts']), 'parts')
