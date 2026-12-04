"""Export the v4 cell part list + bonder motion keyframes as JSON for the WebGL digital twin
(simulation/hb-edu-digital-twin.html) and the demo video.      python export_web_model.py hb4.json
Dies, carriers and wafers that the twin moves on its own are left out here and generated in the page."""
import json, sys
import numpy as np
import hbedu_v4_cad as V

GENERATED = ('Test_Die_20x20_FaceUp_Active', 'Carrier_Die_', 'Bonded_Die_', 'Next_Lot_Die_', 'Carrier_Next_Lot_100mm',
             'Die_Carrier_Wafer_100mm')
STAGE_XY = ('Stage_X_Carriage', 'Theta_Rotary_Stage', 'Piezo_Flexure_Stage', 'Vacuum_Chuck_Ceramic', 'Target_Wafer_100mm')
STAGE_Y = ('Stage_Y_Carriage', 'Stage_X_Guide_F', 'Stage_X_Guide_B')


def web_group(n, g):
    if n in STAGE_XY: return 'sxy'
    if n in STAGE_Y: return 'sy'
    return g


def part(a, n, k, p, m, g):
    d = dict(n=n, k=k, m=m, g=web_group(n, g), a_=a)
    if k == 'box':
        d.update(c=np.round(p['center'], 4).tolist(), s=p['size'].tolist(), R=np.round(p['R'], 6).tolist())
    else:
        d.update(b=np.round(p['base'], 4).tolist(), a=p['axis'].tolist(), h=p['h'])
        d.update(r=p['r']) if k == 'cyl' else d.update(ro=p['ro'], ri=p['ri'])
    return d


keys = dict(V.KEYS)
S = V.STATIONS['stage']
keys['REALIGN'] = [[0, S[0], S[1], 140], [2.8, S[0], S[1], 140]]
keys['BOND_TRIP'] = [[0, S[0], S[1], 140], [1.0, S[0], S[1], 140], [2.2, S[0], S[1], S[2]], [3.2, S[0], S[1], S[2]],
                     [3.6, S[0], S[1], S[2] + 2], [5.0, S[0], S[1], S[2] + 2]]
HB = dict(parts=[part(*p) for p in V.PARTS if not p[1].startswith(GENERATED)], mat={k: list(v) for k, v in V.MAT.items()},
          k=dict(HOME=V.HOME.tolist(), TD=V.TD, DIE=V.DIE, PITCH=V.PITCH, SITES=V.SITES, ZT=V.ZT, IRX=V.IRX, PRX=V.PRX,
                 CAR=V.CAR.tolist(), CAR_TOP=V.CAR_TOP, WT=V.WT_WAFER, WAFER_TOP=V.WAFER_TOP, PIVOT=V.FLIP_PIVOT.tolist(),
                 PAD_GAP=V.PAD_GAP, FLIP=V.FLIP.tolist(), FLIP_TIP_Z=V.FLIP_TIP_Z, ST={k: list(v) for k, v in V.STATIONS.items()},
                 AX=V.AX, CX=V.CX, GONIO=V.GONIO.tolist(), HMI_C=V.HMI_C.tolist(), HMI_ROT=V.HMI_ROT, BENCH_Z=V.BENCH_Z,
                 KEYS=keys, DUR={**V.DUR, 'REALIGN': 2.8, 'BOND_TRIP': 5.0}, STEPS=V.STEP_NAMES))
json.dump(HB, open(sys.argv[1] if len(sys.argv) > 1 else 'hb4.json', 'w'), default=float, separators=(',', ':'))
print(len(HB['parts']), 'parts')
