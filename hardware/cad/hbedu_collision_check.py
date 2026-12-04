"""Sweep every moving group of the bonder through its motion keyframes and report bounding-box overlaps with the
fixed parts. Poses come from the CAD module itself (V.poses, V.SWEEP, V.DUR), so the web model, the videos and
this check all use one set of keyframes. The flipper rotates about FLIP_PIVOT; its parts' boxes are rotated."""
import importlib, sys, numpy as np

MOVING = ('gantry', 'carriage', 'head', 'probe', 'flipper')
PAYLOAD = ('die', 'wafer', 'coupon')          # the work pieces themselves are not obstacles


def corners(kind, p):
    if kind == 'box':
        h = p['size'] / 2
        return np.array([p['center'] + p['R'] @ np.array([a * h[0], b * h[1], c * h[2]])
                         for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
    a = p['axis']; r = p.get('r', p.get('ro')); b0 = p['base']; b1 = b0 + a * p['h']
    ext = r * np.sqrt(np.clip(1 - a ** 2, 0, 1))
    lo, hi = np.minimum(b0, b1) - ext, np.maximum(b0, b1) + ext
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])


def surface_points(kind, p, step=1.5):
    """Points on the surface of a part (used for the rotating flipper, where a rotated bounding box is too coarse)."""
    if kind == 'box':
        h = p['size'] / 2; pts = []
        for ax in range(3):
            b, c = [i for i in range(3) if i != ax]
            ub = np.linspace(-h[b], h[b], max(2, int(2 * h[b] / step) + 1))
            uc = np.linspace(-h[c], h[c], max(2, int(2 * h[c] / step) + 1))
            for sgn in (-1, 1):
                for x in ub:
                    for y in uc:
                        v = np.zeros(3); v[ax] = sgn * h[ax]; v[b] = x; v[c] = y
                        pts.append(p['center'] + p['R'] @ v)
        return np.array(pts)
    a = p['axis']; r = p.get('r', p.get('ro'))
    t = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    x = t - a * (t @ a); x /= np.linalg.norm(x); y = np.cross(a, x)
    pts = []
    for hh in np.linspace(0, p['h'], max(2, int(p['h'] / step) + 1)):
        for u in np.linspace(0, 2 * np.pi, 48, endpoint=False):
            pts.append(p['base'] + a * hh + r * (np.cos(u) * x + np.sin(u) * y))
    for rr in np.linspace(0, r, max(2, int(r / step) + 1)):
        for u in np.linspace(0, 2 * np.pi, 48, endpoint=False):
            for hh in (0, p['h']):
                pts.append(p['base'] + a * hh + rr * (np.cos(u) * x + np.sin(u) * y))
    return np.array(pts)


def run(modname='hbedu_v3_cad', verbose=True, dt=0.05, tol=0.5):
    V = importlib.import_module(modname)
    fixed, moving = [], []
    for a, n, k, p, m, g in V.PARTS:
        if g in PAYLOAD:
            continue
        c = surface_points(k, p) if g == 'flipper' else corners(k, p)
        (moving if g in MOVING else fixed).append((n, g, c))
    fixed = [(n, g, c.min(0), c.max(0)) for n, g, c in fixed]
    ok_pairs = {('Gantry_Carriage_L', 'Y_Linear_Guide_L'), ('Gantry_Carriage_R', 'Y_Linear_Guide_R'),
                ('Flipper_Hub', 'Flipper_Shaft')}
    hits = {}
    for step in V.SWEEP:
        for t in np.arange(0, V.DUR[step] + 1e-9, dt):
            pose = V.poses(step, t)
            movs = []
            for n, g, c in moving:
                if g == 'flipper':
                    c2 = (pose['flipper'] @ (c - V.FLIP_PIVOT).T).T + V.FLIP_PIVOT
                else:
                    c2 = c + pose[g]
                movs.append((n, g, c2.min(0), c2.max(0)))
            others = fixed + [m for m in movs if m[1] in ('probe', 'flipper')]
            flip_pts = {n: (pose['flipper'] @ (c - V.FLIP_PIVOT).T).T + V.FLIP_PIVOT for n, g, c in moving if g == 'flipper'}
            for n1, g1, lo1, hi1 in movs:
                for n2, g2, lo2, hi2 in others:
                    if n1 == n2 or g1 == g2 or (n1, n2) in ok_pairs or (n2, n1) in ok_pairs:
                        continue
                    if not np.all(np.minimum(hi1, hi2) - np.maximum(lo1, lo2) > tol):
                        continue
                    # a flipper part counts only if one of its surface points lies inside the other box (minus tol)
                    fp = flip_pts.get(n1, flip_pts.get(n2))
                    if fp is not None:
                        lo, hi = (lo2, hi2) if n1 in flip_pts else (lo1, hi1)
                        if not np.any(np.all((fp > lo + tol) & (fp < hi - tol), axis=1)):
                            continue
                    hits.setdefault(tuple(sorted((n1, n2))), (step, round(float(t), 2)))
    if verbose:
        for (a, b), (s, t) in sorted(hits.items(), key=lambda kv: str(kv[1])):
            print(f'  {s:<11} t={t:>5}s : {a}  x  {b}')
        print(f'  {len(hits)} collision pair(s)')
    return hits


if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else 'hbedu_v3_cad')
