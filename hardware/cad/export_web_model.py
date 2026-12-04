"""Export the CAD part list + motion keyframes as JSON for the three.js web model / digital twin.
   python export_web_model.py hb_v3.json"""
import json, sys
import numpy as np
import hbedu_v3_cad as V

def part(a, n, k, p, m, g):
    d = dict(n=n, k=k, m=m, g=g)
    if k == 'box':
        d.update(c=p['center'].tolist(), s=p['size'].tolist(), R=np.round(p['R'], 6).tolist())
    else:
        d.update(b=p['base'].tolist(), a=p['axis'].tolist(), h=p['h'])
        d.update(r=p['r']) if k == 'cyl' else d.update(ro=p['ro'], ri=p['ri'])
    return d

HB = dict(parts=[part(*p) for p in V.PARTS], mat={k: list(v) for k, v in V.MAT.items()},
          k=dict(IRX=V.IRX, LID=V.LID_TRAVEL, GRX=V.GRX, GS=V.GR_STROKE_STAGE, GO=V.GR_STROKE_OVEN, GF=V.GR_FINGER0,
                 DIE=V.DIE, TD=V.TD, HOME=V.HOME.tolist(), YG0=V.YG0, PRX=V.PRX, COUPON_TOP=V.COUPON_TOP,
                 ST={k: list(v) for k, v in V.STATIONS.items()}, HMI_C=V.HMI_C.tolist(), HMI_ROT=V.HMI_ROT,
                 GONIO=V.GONIO_BENCH.tolist(), KEYS=V.KEYS, DUR=V.DUR, STEPS=V.STEP_NAMES))
json.dump(HB, open(sys.argv[1] if len(sys.argv) > 1 else 'hb_v3.json', 'w'), default=float)
print(len(HB['parts']), 'parts')
