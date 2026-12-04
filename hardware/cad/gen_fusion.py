"""Regenerate the Fusion 360 script from the CAD source (hbedu_v3_cad.PARTS). Run: python3 gen_fusion.py
The PARTS, ARTIFACT_COLORS and MODULE_COLORS blocks of fusion360/HB_EDU_v3_Fusion.py are replaced in place."""
import json, re
import hbedu_v3_cad as V

PATH = 'fusion360/HB_EDU_v3_Fusion.py'
src = open(PATH, encoding='utf-8').read()
f = lambda v: [round(float(x), 4) for x in v]
rows, colors, modules = [], {}, []
for asm, n, k, p, m, g in V.PARTS:
    if asm not in modules:
        modules.append(asm)
    rgb = [int(V.MAT[m][0][i:i + 2], 16) for i in (0, 2, 4)]
    if k == 'box':
        R = p['R']; rows.append([asm, n, 'box', rgb, f(p['center']), f(p['size']), f(R[:, 0]), f(R[:, 1])])
    elif k == 'cyl':
        top = p['base'] + p['axis'] * p['h']; rows.append([asm, n, 'cyl', rgb, f(p['base']), f(top), p['r']])
    else:
        top = p['base'] + p['axis'] * p['h']
        rows.append([asm, n, 'tube', rgb, f(p['base']), f(top), p['ro'], p['ri'], f(p['base'] - p['axis'] * .5), f(top + p['axis'] * .5)])
    colors[n] = rgb + [V.MAT[m][1]]
PALETTE = [(110, 120, 135), (70, 165, 230), (135, 90, 225), (240, 140, 35), (30, 120, 200), (215, 55, 60), (25, 165, 150),
           (235, 195, 40), (200, 90, 160), (120, 175, 70)]
P = 'PARTS = [\n' + ''.join('    ' + json.dumps(r, ensure_ascii=False) + ',\n' for r in rows) + ']\n'
C = 'ARTIFACT_COLORS = {\n' + ''.join(f'    {json.dumps(k)}: {json.dumps(v)},\n' for k, v in colors.items()) + '}\n'
M = 'MODULE_COLORS = {\n' + ''.join(f"    '{m}': {PALETTE[i % len(PALETTE)]},\n" for i, m in enumerate(modules)) + '}\n'
src = re.sub(r'PARTS = \[\n.*?\n\]\n', lambda _: P, src, count=1, flags=re.S)
src = re.sub(r'ARTIFACT_COLORS = \{\n.*?\n\}\n', lambda _: C, src, count=1, flags=re.S)
src = re.sub(r'MODULE_COLORS = \{\n.*?\n\}\n', lambda _: M, src, count=1, flags=re.S)
open(PATH, 'w', encoding='utf-8').write(src)
print(len(rows), 'bodies,', len(modules), 'components')
