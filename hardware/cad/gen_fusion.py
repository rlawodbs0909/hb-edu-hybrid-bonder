"""Regenerate the Fusion 360 script from the CAD source (hbedu_v3_cad.PARTS). Run: python3 gen_fusion.py"""
import json, re
import numpy as np
import hbedu_v3_cad as V
src = open('fusion360/HB_EDU_v3_Fusion.py', encoding='utf-8').read()   # PARTS / ARTIFACT_COLORS replaced in place
f = lambda v: [round(float(x), 4) for x in v]
rows, colors = [], {}
for asm, n, k, p, m, g in V.PARTS:
    rgb = [int(V.MAT[m][0][i:i + 2], 16) for i in (0, 2, 4)]
    if k == 'box':
        R = p['R']; rows.append([asm, n, 'box', rgb, f(p['center']), f(p['size']), f(R[:, 0]), f(R[:, 1])])
    elif k == 'cyl':
        top = p['base'] + p['axis'] * p['h']; rows.append([asm, n, 'cyl', rgb, f(p['base']), f(top), p['r']])
    else:
        top = p['base'] + p['axis'] * p['h']
        rows.append([asm, n, 'tube', rgb, f(p['base']), f(top), p['ro'], p['ri'], f(p['base'] - p['axis'] * .5), f(top + p['axis'] * .5)])
    colors[n] = rgb + [V.MAT[m][1]]
P = 'PARTS = [\n' + ''.join('    ' + json.dumps(r, ensure_ascii=False) + ',\n' for r in rows) + ']\n'
C = 'ARTIFACT_COLORS = {\n' + ''.join(f'    {json.dumps(k)}: {json.dumps(v)},\n' for k, v in colors.items()) + '}\n'
src = re.sub(r'PARTS = \[\n.*?\n\]\n', lambda _: P, src, count=1, flags=re.S)
src = re.sub(r'ARTIFACT_COLORS = \{\n.*?\n\}\n', lambda _: C, src, count=1, flags=re.S)
src = src.replace("    '09_Wafer_Gripper': (200, 90, 160),\n", "    '09_Wafer_Gripper': (200, 90, 160),\n    '10_Lot_Qualification': (120, 175, 70),\n")
src = src.replace('HB-EDU v2 educational hybrid bonder - Fusion API script (moving XYZ gantry carries the die through every station).',
                  'HB-EDU v3 educational hybrid bonder - Fusion API script (zoned layout: plasma hood, closed wet module,\nshielded anneal, bench goniometer outside the enclosure for the lot-start witness coupon).')
open('fusion360/HB_EDU_v3_Fusion.py', 'w', encoding='utf-8').write(src)
print(len(rows), 'bodies')
