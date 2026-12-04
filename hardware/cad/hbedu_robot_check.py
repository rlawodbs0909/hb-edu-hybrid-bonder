"""Robot path sweep for the HB-EDU v3 cell.

Every transfer of a lot (and of the rework routes) is replayed with the same phase list the cell controller and the
digital twin use: travel -> open source doors -> pins (or chuck) up -> blade in -> pins down -> blade out -> close ->
travel -> open destination doors -> blade in -> pins up -> blade out -> pins down -> close. At each sample the
robot parts (carriage, column, lift block, arm, blade) and the work piece (a 100 mm disc with its dies) are checked
against every other part of the cell in the state the controller puts it in (doors open, SRD lid up, chuck lifted,
flipper parked at 180 deg when the robot reaches into the bonder, indexer / stage at their offsets).

Discs are checked as discs (circle against box, circle against circle, circle against ring), boxes as boxes.
Touching is allowed (0.3 mm): the piece is meant to rest on pins, chucks, ledges and the blade.
"""
import importlib
import sys

import numpy as np

PIN, BLADE, LEDGE = 16.0, 10.0, 6.0
DOORH = dict(dLP=54, dASRD=69, dAPL=69, dAGO=69, dPLv=49, dB=79, dC=104)
DOORS = dict(LP=['dLP'], SRD=['dASRD'], PL=['dAPL', 'dPLv'], GO=['dAGO'], IND=['dB'], STG=['dB'], OVN=['dC'])
LIFT = dict(SRD='pSRD', PL='pPL', GO='pGO', IND='pIND', STG='pSTG')
STAGE_XY = ('Stage_X_Carriage', 'Theta_Rotary_Stage', 'Piezo_Flexure_Stage', 'Vacuum_Chuck_Ceramic')
STAGE_Y = ('Stage_Y_Carriage', 'Stage_X_Guide_F', 'Stage_X_Guide_B')
ROBOT = ('rx', 'rz', 'r1', 'r1b', 'r1c', 'r2')
# the routes the controller can take in one lot (normal flow + E09 / E02 rework)
ROUTES = [('LP', 'SRD', 'lot'), ('SRD', 'PL', 'lot'), ('PL', 'SRD', 'lot'), ('SRD', 'GO', 'lot'), ('GO', 'IND', 'lot'),
          ('GO', 'PL', 'lot'), ('IND', 'PL', 'lot'), ('STG', 'OVN', 'waf')]


def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def station(V, n, idx=(0.0, 0.0), stage=(0.0, 0.0)):
    if n == 'IND':
        return dict(x=V.CAR[0] + idx[0], y=V.CAR[1] + idx[1], zs=V.CAR_TOP, kind='pins')
    if n == 'STG':
        return dict(x=stage[0], y=60.0 + stage[1], zs=56.0, kind='pins')
    x, y, zs, kind = V.RS[n]
    return dict(x=x, y=y, zs=zs, kind=kind)


def build_move(V, sn, dn, R0, idx, stage):
    """Phase list identical to buildMove() in the digital-twin page (robot speed 50 %)."""
    S, D = station(V, sn, idx, stage), station(V, dn, idx, stage)
    pinS, pinD = V.PIN_STROKE.get(sn, PIN), V.PIN_STROKE.get(dn, PIN)
    blS, blD = V.BLADE_GAP.get(sn, BLADE), V.BLADE_GAP.get(dn, BLADE)
    pS, pD = S['kind'] != 'ledge', D['kind'] != 'ledge'
    eS, eD = S['y'] - V.HAND_Y0, D['y'] - V.HAND_Y0
    zP = S['zs'] + blS if pS else S['zs'] - LEDGE
    zQ = D['zs'] + blD if pD else D['zs'] + LEDGE
    ph = []
    def P(d, fn): ph.append((d, fn))
    def setv(**kw):
        def f(s, k, s0):
            for key, val in kw.items():
                s[key] = s0[key] + (val - s0[key]) * k
        return f
    P(.7 + abs(S['x'] - R0[0]) / 650 + abs(zP - R0[1]) / 300, setv(x=S['x'], z=zP))
    P(.55, lambda s, k, s0: s['doors'].update({g: k for g in DOORS[sn]}))
    if pS: P(.45, setv(lS=1.0))
    P(.4 + eS / 700, lambda s, k, s0: (s.update(e=eS * k, under='S' if k >= 1 else s0['under'])))
    if pS: P(.45, lambda s, k, s0: s.update(lS=1 - k, carry='R' if k >= 1 else 'S'))
    else: P(.45, lambda s, k, s0: s.update(z=zP + (S['zs'] + LEDGE - zP) * k, carry='R' if k >= 1 else 'S'))
    P(.4 + eS / 700, lambda s, k, s0: s.update(under=None, carry='R', e=eS * (1 - k)))
    P(.45, lambda s, k, s0: s['doors'].update({g: 1 - k for g in DOORS[sn]}))
    P(.7 + abs(D['x'] - S['x']) / 650 + abs(zQ - S['zs']) / 300, setv(x=D['x'], z=zQ))
    P(.55, lambda s, k, s0: s['doors'].update({g: k for g in DOORS[dn]}))
    P(.4 + eD / 700, lambda s, k, s0: s.update(e=eD * k, under='D' if k >= 1 else s0['under']))
    if pD: P(.45, lambda s, k, s0: s.update(carry='D', lD=k))
    else: P(.45, lambda s, k, s0: s.update(carry='D', z=zQ + (D['zs'] - LEDGE - zQ) * k))
    P(.4 + eD / 700, lambda s, k, s0: s.update(under=None, e=eD * (1 - k)))
    P(.55, lambda s, k, s0: (s.update(lD=1 - k) if pD else None, s['doors'].update({g: 1 - k for g in DOORS[dn]})))
    st = dict(x=R0[0], z=R0[1], e=0.0, lS=0.0, lD=0.0, carry='S', under=None, doors={})
    snaps = []
    for d, fn in ph:
        snaps.append({**st, 'doors': dict(st['doors'])})
        n = {**st, 'doors': dict(st['doors'])}; fn(n, 1.0, st); st = n
    T = sum(d for d, _ in ph)

    def at(t):
        acc, i = 0.0, 0
        while i < len(ph) - 1 and t > acc + ph[i][0]:
            acc += ph[i][0]; i += 1
        s0 = snaps[i]; s = {**s0, 'doors': dict(s0['doors'])}
        ph[i][1](s, ease((t - acc) / ph[i][0]), s0)
        if s['carry'] == 'S':
            z = S['zs'] + (pinS * s['lS'] if pS else 0)
            if s['under'] == 'S': z = S['zs'] + max(pinS * s['lS'], blS) if pS else max(S['zs'], s['z'])
            s['pos'] = (S['x'], S['y'], z)
        elif s['carry'] == 'R':
            s['pos'] = (s['x'], V.HAND_Y0 + s['e'], s['z'])
        else:
            z = D['zs'] + (pinD * s['lD'] if pD else 0)
            if s['under'] == 'D': z = D['zs'] + max(pinD * s['lD'], blD) if pD else max(D['zs'], s['z'])
            s['pos'] = (D['x'], D['y'], z)
        return s
    at.pin = (pinS, pinD)
    return T, at, (st['x'], st['z'])


def aabb(kind, p, off=np.zeros(3)):
    if kind == 'box':
        h = p['size'] / 2
        c = np.array([p['center'] + p['R'] @ np.array([a * h[0], b * h[1], cc * h[2]]) for a in (-1, 1) for b in (-1, 1) for cc in (-1, 1)])
        return c.min(0) + off, c.max(0) + off
    a = p['axis']; r = p.get('r', p.get('ro')); b0 = p['base']; b1 = b0 + a * p['h']
    ext = r * np.sqrt(np.clip(1 - a ** 2, 0, 1))
    return np.minimum(b0, b1) - ext + off, np.maximum(b0, b1) + ext + off


def disc_hits(cx, cy, z0, z1, r, kind, p, lo, hi, tol):
    """Disc (centre cx, cy, radius r, z0..z1) against one fixed part."""
    if min(z1, hi[2]) - max(z0, lo[2]) <= tol:
        return False
    vertical = kind != 'box' and abs(p['axis'][2]) > 0.99
    if vertical:
        d = np.hypot(cx - p['base'][0], cy - p['base'][1])
        if kind == 'tube':
            return d + r > p['ri'] + tol and d - r < p['ro'] - tol
        return d < r + p['r'] - tol
    dx = max(lo[0] - cx, 0, cx - hi[0]); dy = max(lo[1] - cy, 0, cy - hi[1])
    return np.hypot(dx, dy) < r - tol


def run(modname='hbedu_v3_cad', verbose=True, dt=0.02, tol=0.3):
    V = importlib.import_module(modname)
    piv = np.array(V.FLIP_PIVOT); Rf = np.array([[-1, 0, 0], [0, 1, 0], [0, 0, -1.0]])   # flipper parked at 180 deg
    hits, n_samples = {}, 0
    cases = []
    for sn, dn, piece in ROUTES:
        for idx in [(0.0, 0.0)]:                     # the controller homes the indexer before every robot hand-off
            for stage in ([(-24.0, -24.0), (24.0, 24.0), (0.0, 0.0)] if 'STG' in (sn, dn) else [(-24.0, -24.0)]):
                cases.append((sn, dn, piece, idx, stage))
    for sn, dn, piece, idx, stage in cases:
        S0 = station(V, sn, idx, stage)
        T, at, _ = build_move(V, sn, dn, (S0['x'], S0['zs'] + V.BLADE_GAP.get(sn, BLADE)), idx, stage)
        flip_parked = 'IND' in (sn, dn)
        for t in np.arange(0, T + 1e-9, dt):
            s = at(t); n_samples += 1
            fixed, robot = [], []
            for a, n, k, p, m, g in V.PARTS:
                off = np.zeros(3)
                if g in ROBOT:
                    off = np.array([s['x'], {'rx': 0, 'rz': 0, 'r1': s['e'] / 4, 'r1b': s['e'] / 2, 'r1c': s['e'] * 3 / 4, 'r2': s['e']}[g], 0 if g == 'rx' else s['z']])
                    robot.append((n, aabb(k, p, off)))
                    continue
                if g in DOORH: off[2] = DOORH[g] * s['doors'].get(g, 0.0)
                if g == 'srdLid': off[2] = 70.0
                if g == 'needle': off[2] = 30.0
                if g in ('carrier',): off[:2] = idx
                if g == 'pIND': off = np.array([idx[0], idx[1], 0.0])
                if g == 'pSTG' or n in STAGE_XY or g == 'fine': off[:2] = stage
                if n in STAGE_Y: off[1] = stage[1]
                if g in LIFT.values():
                    src_l = LIFT.get(sn) == g and s['lS'] or 0.0
                    dst_l = LIFT.get(dn) == g and s['lD'] or 0.0
                    off[2] += V.PIN_STROKE.get(sn if src_l else dn, PIN) * max(src_l, dst_l)
                if n == 'Target_Wafer_100mm':
                    if piece == 'waf': continue
                    off[:2] = stage
                if g == 'flipper' and flip_parked:
                    pp = dict(p)
                    if k == 'box': pp = dict(p, center=Rf @ (p['center'] - piv) + piv, R=Rf @ p['R'])
                    else:
                        b1 = p['base'] + p['axis'] * p['h']
                        pp = dict(p, base=Rf @ (b1 - piv) + piv if p['axis'] @ np.array([0, 0, 1]) > .5 else Rf @ (p['base'] - piv) + piv, axis=np.abs(Rf @ p['axis']))
                    fixed.append((n, k, pp, *aabb(k, pp)))
                    continue
                if k != 'box' and np.any(off):
                    pp = dict(p, base=p['base'] + off); fixed.append((n, k, pp, *aabb(k, pp)))
                elif k == 'box' and np.any(off):
                    pp = dict(p, center=p['center'] + off); fixed.append((n, k, pp, *aabb(k, pp)))
                else:
                    fixed.append((n, k, p, *aabb(k, p)))
            cx, cy, z0 = s['pos']; z1 = z0 + V.WT + V.TD
            label = f'{sn}->{dn}' + (f' idx{idx}' if idx != (0.0, 0.0) else '') + (f' stage{stage}' if 'STG' in (sn, dn) else '')
            for n, k, p, lo, hi in fixed:
                if disc_hits(cx, cy, z0, z1, 50.0, k, p, lo, hi, tol):
                    hits.setdefault(('piece', n), (label, round(float(t), 2)))
            for rn, (rlo, rhi) in robot:
                if rn in ('Robot_Carriage', 'Robot_Lift_Column', 'Robot_Column_Cap'):
                    continue                         # these never leave the track volume; checked against the track below
                for n, k, p, lo, hi in fixed:
                    if np.all(np.minimum(rhi, hi) - np.maximum(rlo, lo) > tol):
                        hits.setdefault((rn, n), (label, round(float(t), 2)))
            for rn, (rlo, rhi) in robot:
                if rn in ('Robot_Carriage', 'Robot_Lift_Column', 'Robot_Column_Cap'):
                    for n, k, p, lo, hi in fixed:
                        if n.startswith('Robot_Track'):
                            continue
                        if np.all(np.minimum(rhi, hi) - np.maximum(rlo, lo) > tol):
                            hits.setdefault((rn, n), (label, round(float(t), 2)))
    if verbose:
        for (a, b), (lab, t) in sorted(hits.items(), key=lambda kv: kv[1]):
            print(f'  {lab:<34} t={t:>5}s : {a}  x  {b}')
        print(f'  {len(cases)} route cases, {n_samples} samples, {len(hits)} collision pair(s)')
    return hits


if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else 'hbedu_v3_cad')
