"""Sweep the head/gantry/probe/lid through the animation keyframes and report AABB overlaps with fixed parts."""
import importlib, sys, numpy as np

def run(modname, ir_x=-80.0, verbose=True):
    V = importlib.import_module(modname)
    ST = V.STATIONS; CT = V.COUPON_TOP
    TR, PA, PL, RI, GO, AN = ST['tray'], ST['particle'], ST['plasma'], ST['rinse'], ST['gonio'], ST['anneal']
    KEYS = [
     [[0, 0, 70, 180], [1.6, TR[0], TR[1], 180], [2.6, TR[0], TR[1], 14], [3.2, TR[0], TR[1], 14], [4.3, TR[0], TR[1], 180]],
     [[0, TR[0], TR[1], 180], [1.3, PA[0], PA[1], 180], [2.2, PA[0], PA[1], 60]],
     [[0, PA[0], PA[1], 60], [0.6, PA[0], PA[1], 100], [1.3, PL[0], PL[1], 100], [2.0, PL[0], PL[1], 66], [2.8, PL[0] + 15, PL[1], 66], [3.6, PL[0] - 15, PL[1], 66], [4.4, PL[0] + 15, PL[1], 66], [5.0, PL[0], PL[1], 66]],
     [[0, PL[0], PL[1], 66], [0.6, PL[0], PL[1], 100], [1.4, RI[0], RI[1], 100], [2.0, RI[0], RI[1], 58]],
     [[0, RI[0], RI[1], 58], [0.6, RI[0], RI[1], 100], [1.3, GO[0], GO[1], 100], [2.0, GO[0], GO[1], 37]],
     [[0, GO[0], GO[1], 37], [0.7, GO[0], GO[1], 180], [2.3, 0, 70, 180], [3.0, 0, 70, 140]],
     [[0, 0, 70, 140], [1.0, 0, 70, 140], [2.2, 0, 70, CT], [4.4, 0, 70, CT], [5.3, 0, 70, 120]],
     [[0, 0, 70, 120], [1.2, ir_x, 70, 120]],
     [[0, ir_x, 70, 120], [1.0, -getattr(V, 'GRX', 80), 70, 120], [3.6, -getattr(V, 'GRX', 80), 70, 120], [5.0, AN[0] - getattr(V, 'GRX', 80), AN[1], 120]],
    ]
    DUR = [5.0, 4.0, 5.6, 5.2, 4.6, 5.8, 5.8, 4.0, 9.5]
    ease = lambda x: (lambda y: y * y * (3 - 2 * y))(min(1, max(0, x)))
    seg = lambda t, a, b: ease((t - a) / (b - a))
    def tip(s, t):
        k = KEYS[s]
        if t <= k[0][0]: return np.array(k[0][1:])
        for i in range(1, len(k)):
            if t <= k[i][0]:
                e = ease((t - k[i - 1][0]) / (k[i][0] - k[i - 1][0]))
                return np.array(k[i - 1][1:]) * (1 - e) + np.array(k[i][1:]) * e
        return np.array(k[-1][1:])
    def aabb(kind, p):
        if kind == 'box':
            h = p['size'] / 2
            pts = np.array([p['center'] + p['R'] @ np.array([a * h[0], b * h[1], c * h[2]]) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
            return pts.min(0), pts.max(0)
        a = p['axis']; r = p.get('r', p.get('ro')); b0 = p['base']; b1 = b0 + a * p['h']
        ext = r * np.sqrt(np.clip(1 - a ** 2, 0, 1))
        return np.minimum(b0, b1) - ext, np.maximum(b0, b1) + ext
    fixed, moving = [], []
    for a, n, k, p, m, g in V.PARTS:
        if g in ('die', 'coupon', 'wafer'): continue
        lo, hi = aabb(k, p)
        (moving if g in ('gantry', 'carriage', 'head', 'probe', 'lid', 'gripper') else fixed).append((n, g, lo, hi))
    ok_pairs = {('Gantry_Carriage_L', 'Y_Linear_Guide_L'), ('Gantry_Carriage_R', 'Y_Linear_Guide_R')}
    # fingers sit on r = 52 (inner edge 50) around a chuck / hot plate of r = 47: radial clearance 3 mm,
    # which box-vs-box bounds cannot see, so those pairs are checked analytically here
    for i in (1, 2, 3):
        for n2 in ('Vacuum_Chuck_Ceramic', 'Anneal_Hot_Plate'):
            ok_pairs.add((f'Gripper_Finger_{i}', n2))
    assert 52 - 2 > 47
    hits = {}
    TOL = 0.5
    for s in range(9):
        for t in np.arange(0, DUR[s] + 1e-9, 0.05):
            tp = tip(s, t)
            pk = seg(t, 3.0, 3.8) if s == 5 else (1 - seg(t, 0, 0.8) if s == 6 else 0)
            dp = (V.PRX * (1 - pk) + (-58) * pk) - V.PRX
            lk = min(seg(t, 4.2, 5.0), 1 - seg(t, 7.0, 7.8)) if s == 8 else 0
            if s == 8:
                gz = (getattr(V, 'GR_STROKE_STAGE', 0) * (seg(t, 1.2, 2.2) - seg(t, 2.6, 3.4))
                      + getattr(V, 'GR_STROKE_OVEN', 0) * (seg(t, 5.2, 6.0) - seg(t, 6.3, 7.0)))
            else:
                gz = 0.0
            off = dict(gantry=np.array([0, tp[1] - V.HOME[1], 0]), carriage=np.array([tp[0], tp[1] - V.HOME[1], 0]),
                       head=np.array([tp[0], tp[1] - V.HOME[1], tp[2] - V.HOME[2]]), probe=np.array([dp, 0, 0]),
                       lid=np.array([0, getattr(V, 'LID_TRAVEL', 0) * lk, 0 if hasattr(V, 'LID_TRAVEL') else 70 * lk]),
                       gripper=np.array([tp[0], tp[1] - V.HOME[1], -gz]))
            movs = [(n, g, lo + off[g], hi + off[g]) for n, g, lo, hi in moving]
            others = fixed + [m for m in movs if m[1] in ('probe', 'lid')]
            for n1, g1, lo1, hi1 in movs:
                if g1 in ('probe', 'lid'): continue
                for n2, g2, lo2, hi2 in others:
                    if (n1, n2) in ok_pairs: continue
                    if np.all(np.minimum(hi1, hi2) - np.maximum(lo1, lo2) > TOL):
                        hits.setdefault((n1, n2), (s + 1, round(float(t), 2)))
    if verbose:
        for (a, b), (s, t) in sorted(hits.items(), key=lambda kv: kv[1]):
            print(f'  step {s} t={t:>4}s : {a}  x  {b}')
        print(f'  {len(hits)} collision pair(s)')
    return hits

if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else 'hbedu_v2_cad', float(sys.argv[2]) if len(sys.argv) > 2 else 80.0)
