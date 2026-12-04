# -*- coding: utf-8 -*-
"""Shared CAD kernel for the HB-EDU generators: material table, primitive builders, an AP214 STEP writer
(manifold B-rep boxes / cylinders / tubes, coloured, one sub-assembly per module) and a binary STL writer.
A generator module fills PARTS through box() / cyl() / tube() and calls write_step() / write_stl()."""
import numpy as np

def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)

def rotz(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])

def roty(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

# material key -> (hex colour of the 3D web model, finish)
MAT = dict(alu=('c6ccd4', 'metal'), alud=('6c7480', 'metal'), steel=('e2e6ea', 'metal'), black=('1e232b', 'plastic'),
           granite=('2f3339', 'plastic'), blue=('2a64c8', 'metal'), ceramic=('f0eee8', 'plastic'), white=('f2f4f7', 'plastic'),
           copper=('c77b44', 'metal'), rubber=('22252a', 'plastic'), silicon=('4a5670', 'plastic'), piezo=('2f4f8f', 'metal'),
           panel=('d2eaff', 'glass'), glass=('dff0ff', 'glass'), plastic=('e9edf2', 'plastic'), lens=('10151c', 'plastic'),
           irlens=('2a0808', 'plastic'), irband=('8a1c1c', 'plastic'), tray=('2b3038', 'plastic'), green=('1d8f4a', 'plastic'),
           yellow=('9c7a12', 'plastic'), red=('7a1d1d', 'plastic'), violet=('5a48c8', 'metal'), orange=('c9772e', 'plastic'))

def rgb(mat):
    h = MAT[mat][0]; return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

PARTS = []
def box(asm, name, size, center, mat, grp='static', R=None):
    PARTS.append((asm, name, 'box', dict(size=np.array(size, float), center=np.array(center, float),
                                          R=np.eye(3) if R is None else R), mat, grp))
def cyl(asm, name, r, h, base, mat, grp='static', axis=(0, 0, 1)):
    PARTS.append((asm, name, 'cyl', dict(r=r, h=h, base=np.array(base, float), axis=unit(axis)), mat, grp))
def tube(asm, name, ro, ri, h, base, mat, grp='static', axis=(0, 0, 1)):
    PARTS.append((asm, name, 'tube', dict(ro=ro, ri=ri, h=h, base=np.array(base, float), axis=unit(axis)), mat, grp))



def reset():
    PARTS.clear()

import math, struct

def perp(a):
    a = unit(a)
    t = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    return unit(t - a * np.dot(t, a))

def parts5():
    return [(a, n, k, p, rgb(m)) for a, n, k, p, m, g in PARTS]   # (module, name, kind, params, colour)

# ------------------------------------------------------------------ STEP writer
def f(v):
    if abs(v) < 5e-7: v = 0.0
    return f"{v:.6f}".rstrip('0')

class Step:
    def __init__(self):
        self.ents = []
        self.edge_use = {}
    def add(self, s):
        self.ents.append(s); return f"#{len(self.ents)}"
    def pt(self, p): return self.add(f"CARTESIAN_POINT('',({f(p[0])},{f(p[1])},{f(p[2])}))")
    def dr(self, d):
        d = unit(d); return self.add(f"DIRECTION('',({f(d[0])},{f(d[1])},{f(d[2])}))")
    def ax2(self, o, z, x): return self.add(f"AXIS2_PLACEMENT_3D('',{self.pt(o)},{self.dr(z)},{self.dr(x)})")
    def vtx(self, p): return self.add(f"VERTEX_POINT('',{self.pt(p)})")
    def line_edge(self, v1, v2, p1, p2):
        d = np.asarray(p2) - np.asarray(p1)
        vec = self.add(f"VECTOR('',{self.dr(d)},{f(np.linalg.norm(d))})")
        ln = self.add(f"LINE('',{self.pt(p1)},{vec})")
        e = self.add(f"EDGE_CURVE('',{v1},{v2},{ln},.T.)"); self.edge_use[e] = []; return e
    def circ_edge(self, v, c, a, x, r):
        ci = self.add(f"CIRCLE('',{self.ax2(c, a, x)},{f(r)})")
        e = self.add(f"EDGE_CURVE('',{v},{v},{ci},.T.)"); self.edge_use[e] = []; return e
    def loop(self, oes):
        refs = []
        for e, s in oes:
            self.edge_use[e].append(s)
            refs.append(self.add(f"ORIENTED_EDGE('',*,*,{e},{'.T.' if s else '.F.'})"))
        return self.add(f"EDGE_LOOP('',({','.join(refs)}))")
    def face(self, bounds, surf, same=True):
        bs = [self.add(f"{'FACE_OUTER_BOUND' if outer else 'FACE_BOUND'}('',{lp},.T.)") for lp, outer in bounds]
        return self.add(f"ADVANCED_FACE('',({','.join(bs)}),{surf},{'.T.' if same else '.F.'})")
    def plane(self, o, n, x): return self.add(f"PLANE('',{self.ax2(o, n, x)})")
    def cyls(self, o, a, x, r): return self.add(f"CYLINDRICAL_SURFACE('',{self.ax2(o, a, x)},{f(r)})")
    def brep(self, name, faces):
        sh = self.add(f"CLOSED_SHELL('',({','.join(faces)}))")
        return self.add(f"MANIFOLD_SOLID_BREP('{name}',{sh})")

    # --- solids
    def box_solid(self, name, size, center, R):
        h = size / 2
        P = []
        for i in range(8):
            l = np.array([h[0] if i & 1 else -h[0], h[1] if i & 2 else -h[1], h[2] if i & 4 else -h[2]])
            P.append(center + R @ l)
        V = [self.vtx(p) for p in P]
        edges = {}
        def edge(u, v):
            k = (min(u, v), max(u, v))
            if k not in edges: edges[k] = self.line_edge(V[k[0]], V[k[1]], P[k[0]], P[k[1]])
            return edges[k], (u == k[0])
        faces = []
        for ax in range(3):
            b, c = [a for a in range(3) if a != ax]
            for sgn in (0, 1):
                bit = lambda a, val: (1 << a) if val else 0
                cyc = [bit(ax, sgn) | bit(b, 0) | bit(c, 0), bit(ax, sgn) | bit(b, 1) | bit(c, 0),
                       bit(ax, sgn) | bit(b, 1) | bit(c, 1), bit(ax, sgn) | bit(b, 0) | bit(c, 1)]
                n_out = R @ (np.eye(3)[ax] * (1 if sgn else -1))
                nn = np.cross(P[cyc[1]] - P[cyc[0]], P[cyc[2]] - P[cyc[1]])
                if np.dot(nn, n_out) < 0: cyc = cyc[::-1]
                lp = self.loop([edge(cyc[i], cyc[(i + 1) % 4]) for i in range(4)])
                pl = self.plane(P[cyc[0]], n_out, P[cyc[1]] - P[cyc[0]])
                faces.append(self.face([(lp, True)], pl))
        return self.brep(name, faces)

    def cyl_solid(self, name, r, h, base, a):
        x = perp(a); top = base + a * h
        vb, vt = self.vtx(base + r * x), self.vtx(top + r * x)
        eb = self.circ_edge(vb, base, a, x, r); et = self.circ_edge(vt, top, a, x, r)
        sm = self.line_edge(vb, vt, base + r * x, top + r * x)
        lat = self.face([(self.loop([(eb, True), (sm, True), (et, False), (sm, False)]), True)], self.cyls(base, a, x, r))
        bot = self.face([(self.loop([(eb, False)]), True)], self.plane(base, -a, x))
        tp = self.face([(self.loop([(et, True)]), True)], self.plane(top, a, x))
        return self.brep(name, [lat, bot, tp])

    def tube_solid(self, name, ro, ri, h, base, a):
        x = perp(a); top = base + a * h
        vbo, vto = self.vtx(base + ro * x), self.vtx(top + ro * x)
        vbi, vti = self.vtx(base + ri * x), self.vtx(top + ri * x)
        ebo = self.circ_edge(vbo, base, a, x, ro); eto = self.circ_edge(vto, top, a, x, ro)
        ebi = self.circ_edge(vbi, base, a, x, ri); eti = self.circ_edge(vti, top, a, x, ri)
        so = self.line_edge(vbo, vto, base + ro * x, top + ro * x)
        si = self.line_edge(vbi, vti, base + ri * x, top + ri * x)
        outer = self.face([(self.loop([(ebo, True), (so, True), (eto, False), (so, False)]), True)], self.cyls(base, a, x, ro))
        inner = self.face([(self.loop([(si, True), (eti, True), (si, False), (ebi, False)]), True)], self.cyls(base, a, x, ri), same=False)
        bot = self.face([(self.loop([(ebo, False)]), True), (self.loop([(ebi, True)]), False)], self.plane(base, -a, x))
        tp = self.face([(self.loop([(eto, True)]), True), (self.loop([(eti, False)]), False)], self.plane(top, a, x))
        return self.brep(name, [outer, inner, bot, tp])

def write_step(path, product_name='HB-EDU_v4_Cell_Assembly', description='HB-EDU educational hybrid bonding cell', stamp='2026-12-03T00:00:00'):
    PARTS5 = parts5()
    S = Step()
    app = S.add("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
    S.add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{app})")
    pc = S.add(f"PRODUCT_CONTEXT('',{app},'mechanical')")
    pdc = S.add(f"PRODUCT_DEFINITION_CONTEXT('part definition',{app},'design')")
    mm = S.add("( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) )")
    rad = S.add("( NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.) )")
    sr = S.add("( NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT() )")
    unc = S.add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-07),{mm},'distance_accuracy_value','confusion accuracy')")
    ctx = S.add(f"( GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc})) "
                f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr})) REPRESENTATION_CONTEXT('Context #1','3D Context with UNIT and UNCERTAINTY') )")
    O, Z, X = np.zeros(3), np.array([0, 0, 1.0]), np.array([1.0, 0, 0])

    def product(pid, name):
        p = S.add(f"PRODUCT('{pid}','{name}','',({pc}))")
        S.add(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,({p}))")
        pdf = S.add(f"PRODUCT_DEFINITION_FORMATION('','',{p})")
        pd = S.add(f"PRODUCT_DEFINITION('design','',{pdf},{pdc})")
        pds = S.add(f"PRODUCT_DEFINITION_SHAPE('','',{pd})")
        return pd, pds

    def link(parent_pd, parent_rep, parent_ax, child_pd, child_rep, child_ax, uid, name):
        nauo = S.add(f"NEXT_ASSEMBLY_USAGE_OCCURRENCE('{uid}','{name}','',{parent_pd},{child_pd},$)")
        pds = S.add(f"PRODUCT_DEFINITION_SHAPE('','',{nauo})")
        idt = S.add(f"ITEM_DEFINED_TRANSFORMATION('','',{parent_ax},{child_ax})")
        rr = S.add(f"( REPRESENTATION_RELATIONSHIP('','',{child_rep},{parent_rep}) "
                   f"REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION({idt}) SHAPE_REPRESENTATION_RELATIONSHIP() )")
        S.add(f"CONTEXT_DEPENDENT_SHAPE_REPRESENTATION({rr},{pds})")

    styles = {}
    def style(color):
        if color not in styles:
            c = S.add(f"COLOUR_RGB('',{f(color[0])},{f(color[1])},{f(color[2])})")
            fasc = S.add("FILL_AREA_STYLE_COLOUR(''," + c + ")")
            fas = S.add("FILL_AREA_STYLE('',(" + fasc + "))")
            ssfa = S.add("SURFACE_STYLE_FILL_AREA(" + fas + ")")
            sss = S.add("SURFACE_SIDE_STYLE('',(" + ssfa + "))")
            ssu = S.add(f"SURFACE_STYLE_USAGE(.BOTH.,{sss})")
            styles[color] = S.add(f"PRESENTATION_STYLE_ASSIGNMENT(({ssu}))")
        return styles[color]
    styled = []

    top_pd, top_pds = product('HB-EDU', product_name)
    top_ax = S.ax2(O, Z, X)
    top_rep = S.add(f"SHAPE_REPRESENTATION('{product_name}',({top_ax}),{ctx})")
    S.add(f"SHAPE_DEFINITION_REPRESENTATION({top_pds},{top_rep})")

    asms = []
    for a, *_ in PARTS5:
        if a not in asms: asms.append(a)
    uid = 0
    for a in asms:
        apd, apds = product(a, a)
        aax = S.ax2(O, Z, X)
        arep = S.add(f"SHAPE_REPRESENTATION('{a}',({aax}),{ctx})")
        S.add(f"SHAPE_DEFINITION_REPRESENTATION({apds},{arep})")
        uid += 1; link(top_pd, top_rep, top_ax, apd, arep, aax, f'NAUO{uid}', a)
        for asm, name, kind, p, color in PARTS5:
            if asm != a: continue
            ppd, ppds = product(name, name)
            if kind == 'box': sol = S.box_solid(name, p['size'], p['center'], p['R'])
            elif kind == 'cyl': sol = S.cyl_solid(name, p['r'], p['h'], p['base'], p['axis'])
            else: sol = S.tube_solid(name, p['ro'], p['ri'], p['h'], p['base'], p['axis'])
            pax = S.ax2(O, Z, X)
            prep = S.add(f"ADVANCED_BREP_SHAPE_REPRESENTATION('{name}',({sol},{pax}),{ctx})")
            S.add(f"SHAPE_DEFINITION_REPRESENTATION({ppds},{prep})")
            uid += 1; link(apd, arep, aax, ppd, prep, pax, f'NAUO{uid}', name)
            styled.append(S.add(f"STYLED_ITEM('color',({style(color)}),{sol})"))
    S.add(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({','.join(styled)}),{ctx})")

    # topology check: every edge used exactly twice with opposite senses
    bad = [e for e, u in S.edge_use.items() if sorted(u) != [False, True]]
    assert not bad, f"non-manifold edges: {len(bad)}"
    body = "\n".join(f"#{i+1}={s};" for i, s in enumerate(S.ents))
    import os
    hdr = ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('" + description + "'),'2;1');\n"
           "FILE_NAME('" + os.path.basename(path) + "','" + stamp + "',(''),(''),'HB-EDU generator','','');\n"
           "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n")
    open(path, 'w').write(hdr + body + "\nENDSEC;\nEND-ISO-10303-21;\n")
    return len(S.ents), len(S.edge_use)

# ------------------------------------------------------------------ meshing (STL + preview)
def mesh_part(kind, p, seg=48):
    """returns list of polygons (each Nx3) with outward orientation"""
    polys = []
    if kind == 'box':
        h = p['size'] / 2; R, c = p['R'], p['center']
        P = [c + R @ np.array([h[0] if i & 1 else -h[0], h[1] if i & 2 else -h[1], h[2] if i & 4 else -h[2]]) for i in range(8)]
        for q in [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]:
            polys.append(np.array([P[i] for i in q]))
        return polys
    a = p['axis']; x = perp(a); y = np.cross(a, x); b = p['base']; t = b + a * p['h']
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    ring = lambda c, r: [c + r * (math.cos(u) * x + math.sin(u) * y) for u in ang]
    if kind == 'cyl':
        rb, rt = ring(b, p['r']), ring(t, p['r'])
        for i in range(seg):
            j = (i + 1) % seg; polys.append(np.array([rb[i], rb[j], rt[j], rt[i]]))
        polys.append(np.array(rt)); polys.append(np.array(rb[::-1]))
    else:
        ob, ot, ib, it = ring(b, p['ro']), ring(t, p['ro']), ring(b, p['ri']), ring(t, p['ri'])
        for i in range(seg):
            j = (i + 1) % seg
            polys.append(np.array([ob[i], ob[j], ot[j], ot[i]]))
            polys.append(np.array([ib[j], ib[i], it[i], it[j]]))
            polys.append(np.array([ot[i], ot[j], it[j], it[i]]))
            polys.append(np.array([ob[j], ob[i], ib[i], ib[j]]))
    return polys

def write_stl(path, title=b'HB-EDU educational hybrid bonding cell (mm)'):
    tris = []
    for _, _, kind, p, _ in parts5():
        for poly in mesh_part(kind, p):
            for k in range(1, len(poly) - 1): tris.append((poly[0], poly[k], poly[k + 1]))
    with open(path, 'wb') as fh:
        fh.write(title.ljust(80, b' ')[:80])
        fh.write(struct.pack('<I', len(tris)))
        for a, b, c in tris:
            n = np.cross(b - a, c - a); ln = np.linalg.norm(n); n = n / ln if ln else n
            fh.write(struct.pack('<12fH', *n, *a, *b, *c, 0))
    return len(tris)

