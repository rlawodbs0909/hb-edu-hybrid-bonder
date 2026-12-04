# -*- coding: utf-8 -*-
"""HB-EDU v2 concept CAD generator (mm, Z up, front = -Y). Run: python hbedu_v2_cad.py <output folder>
Writes an AP214 STEP assembly (9 modules, colours) and a binary STL, then runs the collision sweep
(hbedu_collision_check.py, same folder). Requires numpy only.

The bond head rides on a moving XYZ gantry and carries the die (face-down) through every station:
tray -> dark-field (up-looking) -> atmospheric plasma -> DI rinse / N2 dry -> contact angle -> alignment
-> bonding -> IR inspection -> in-machine anneal chamber.
Each part: (module, name, kind, params, material key, motion group)."""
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

# ---------------------------------------------------------------- key coordinates
TD = 0.75                      # die / coupon thickness
DIE = 20.0                     # test die 20 x 20 mm, coupon 30 x 30 mm
HOME = np.array([0.0, 70.0, 180.0])   # bond-head tip (die-bottom level) at home = above the bond stage
YOFF = -86.5                   # head axis y = gantry beam centre y + YOFF
YG0 = HOME[1] - YOFF           # beam centre y at home (156.5)
ZT = 180.0                     # travel height of the tip
STAGE = np.array([0.0, 70.0]); WT_WAFER = 0.525; WAFER_TOP = 56.0 + WT_WAFER; COUPON_TOP = WAFER_TOP   # 100 mm wafer (D2W)
TRX, TRY = -195.0, -150.0      # die tray centre; the die to bond sits in the front-right pocket
STATIONS = dict(tray=(TRX + 12, TRY - 12, 14.0), particle=(-115, -150, 60.0), plasma=(-35, -150, 66.0),
                rinse=(45, -150, 58.0), gonio=(130, -150, 37.0), stage=(0, 70, COUPON_TOP),
                anneal=(175, 60, 44.0))   # die-bottom level at each station; anneal = wafer-bottom level on the hot plate

A1, A2, A3, A4, A5, A6, A7, A8, A9 = ('01_Base_Frame', '02_Clean_Enclosure', '03_Surface_Prep', '04_Gantry_BondHead',
                                  '05_Align_Stage', '06_IR_Inspection', '07_HMI', '08_Anneal_Chamber', '09_Wafer_Gripper')

# ---------------------------------------------------------------- 01 base + frame
box(A1, 'Granite_Base_600x500x50', (600, 500, 50), (0, 0, -25), 'granite')
for i, (x, y) in enumerate([(-250, -200), (250, -200), (-250, 200), (250, 200)]):
    cyl(A1, f'Isolator_{i+1}', 25, 30, (x, y, -80), 'rubber')
for i, (x, y) in enumerate([(-290, -240), (290, -240), (-290, 240), (290, 240)]):
    box(A1, f'Profile_Post_{i+1}_20x20', (20, 20, 460), (x, y, 230), 'alu')
for z, tag in [(450, 'Top'), (10, 'Bottom')]:
    box(A1, f'Profile_{tag}_Front', (600, 20, 20), (0, -240, z), 'alu')
    box(A1, f'Profile_{tag}_Back', (600, 20, 20), (0, 240, z), 'alu')
    box(A1, f'Profile_{tag}_Left', (20, 500, 20), (-290, 0, z), 'alu')
    box(A1, f'Profile_{tag}_Right', (20, 500, 20), (290, 0, z), 'alu')

# ---------------------------------------------------------------- 02 clean enclosure
box(A2, 'PC_Panel_Back_t4', (560, 4, 420), (0, 240, 230), 'panel')
box(A2, 'PC_Panel_Left_t4', (4, 460, 420), (-290, 0, 230), 'panel')
box(A2, 'PC_Panel_Right_t4', (4, 460, 420), (290, 0, 230), 'panel')
box(A2, 'PC_Door_Front_t4', (560, 4, 420), (0, -240, 230), 'panel', 'door')
box(A2, 'Door_Handle', (6, 5, 80), (240, -245, 230), 'alu', 'door')
box(A2, 'HEPA_FFU_Housing', (600, 500, 50), (0, 0, 485), 'white')
box(A2, 'FFU_Fan_Motor', (200, 150, 40), (0, 0, 530), 'white')
box(A2, 'Ionizer_Bar', (540, 12, 10), (0, -215, 430), 'black')
cyl(A2, 'Signal_Tower_Pole', 6, 20, (270, -215, 510), 'alu')
cyl(A2, 'Signal_Tower_Green', 9, 15, (270, -215, 530), 'green')
cyl(A2, 'Signal_Tower_Yellow', 9, 15, (270, -215, 545), 'yellow')
cyl(A2, 'Signal_Tower_Red', 9, 15, (270, -215, 560), 'red')

# ---------------------------------------------------------------- 03 surface preparation (all stations face UP, die is held face-DOWN above them)
tx, ty, _ = STATIONS['tray']
box(A3, 'Die_Tray_Holder', (90, 70, 8), (TRX, TRY, 4), 'alud')
box(A3, 'Edge_Support_Tray_2in', (51, 51, 6), (TRX, TRY, 11), 'tray')
for i, (dx, dy) in enumerate([(-12, -12), (-12, 12), (12, 12)]):
    box(A3, f'Spare_Die_{i+1}', (DIE, DIE, TD), (TRX + dx, TRY + dy, 14 + TD / 2), 'silicon')
px, py, _ = STATIONS['particle']
box(A3, 'DarkField_Base', (60, 50, 8), (px, py, 4), 'alud')
box(A3, 'DarkField_UpCamera', (24, 24, 30), (px, py, 23), 'black')
cyl(A3, 'DarkField_UpLens', 8, 10, (px, py, 38), 'lens')
for s in (-1, 1):
    box(A3, f'DarkField_Laser_Post_{"L" if s < 0 else "R"}', (6, 6, 52), (px + 32 * s, py, 30), 'alu')
    box(A3, f'DarkField_Laser_{"L" if s < 0 else "R"}', (20, 8, 8), (px + 28 * s, py, 57), 'black')
qx, qy, _ = STATIONS['plasma']
box(A3, 'Plasma_Nozzle_Base', (50, 50, 10), (qx, qy, 5), 'alud')
cyl(A3, 'Plasma_Nozzle_Body', 15, 45, (qx, qy, 10), 'white')
cyl(A3, 'Plasma_Nozzle_Tip', 8, 7, (qx, qy, 55), 'copper')
box(A3, 'Plasma_HV_Generator', (60, 40, 40), (-150, 200, 20), 'white')
rx, ry, _ = STATIONS['rinse']
cyl(A3, 'Rinse_Cup_Base', 39, 8, (rx, ry, 0), 'white')
tube(A3, 'Rinse_Cup_Wall', 36, 33, 40, (rx, ry, 8), 'plastic')
cyl(A3, 'DI_Up_Nozzle', 2.5, 22, (rx, ry, 8), 'steel')
box(A3, 'N2_Air_Knife', (50, 6, 6), (rx, ry + 22, 44), 'black')
gx, gy, _ = STATIONS['gonio']
box(A3, 'Goniometer_Rail', (110, 22, 7), (gx, gy, 3.5), 'alud')
box(A3, 'Goniometer_Dispenser', (16, 16, 20), (gx, gy, 17), 'alu')
cyl(A3, 'Goniometer_Needle', 1.0, 8, (gx, gy, 27), 'steel')
box(A3, 'Goniometer_Backlight', (5, 24, 30), (gx - 48, gy, 22), 'white')
box(A3, 'Goniometer_Camera', (22, 16, 16), (gx + 52, gy, 30), 'black')
cyl(A3, 'Goniometer_Lens', 5, 12, (gx + 41, gy, 30), 'lens', axis=(-1, 0, 0))

# ---------------------------------------------------------------- 04 moving gantry + bond head
for s in (-1, 1):
    side = 'L' if s < 0 else 'R'
    box(A4, f'Y_Linear_Guide_{side}', (15, 460, 10), (262 * s, 0, 5), 'steel')
    box(A4, f'Y_Linear_Motor_Track_{side}', (10, 440, 14), (240 * s, 0, 7), 'black')
    box(A4, f'Gantry_Carriage_{side}', (30, 50, 12), (262 * s, YG0, 16), 'alud', 'gantry')
    box(A4, f'Gantry_Pillar_{side}', (40, 60, 288), (262 * s, YG0, 166), 'alu', 'gantry')
box(A4, 'Gantry_Beam', (560, 50, 60), (0, YG0, 340), 'alu', 'gantry')
box(A4, 'X_Linear_Guide', (520, 6, 12), (0, YG0 - 28, 352), 'steel', 'gantry')
box(A4, 'X_Linear_Motor_Track', (500, 6, 16), (0, YG0 - 28, 328), 'black', 'gantry')
hy = HOME[1]
box(A4, 'X_Carriage_Plate', (110, 10, 120), (0, hy + 50.5, 340), 'alud', 'carriage')
box(A4, 'Z_Axis_Body', (50, 16, 200), (0, hy + 37.5, 300), 'black', 'carriage')
z0 = HOME[2]
box(A4, 'Z_Slide_Plate', (44, 8, 120), (0, hy + 25.5, z0 + 100), 'alud', 'head')
box(A4, 'BondHead_Top_Plate', (43, 43, 5), (0, hy, z0 + 101.25), 'alu', 'head')
cyl(A4, 'BondHead_VCM', 18, 36, (0, hy, z0 + 62.75), 'black', 'head')
cyl(A4, 'BondHead_VCM_Coil', 18.5, 5, (0, hy, z0 + 78), 'copper', 'head')
cyl(A4, 'BondHead_LoadCell_20N', 12, 11, (0, hy, z0 + 51.75), 'blue', 'head')
cyl(A4, 'BondHead_Gimbal', 7.5, 12, (0, hy, z0 + 39.75), 'steel', 'head')
cyl(A4, 'BondHead_Shank', 4.5, 33, (0, hy, z0 + 6.75), 'steel', 'head')
box(A4, 'BondHead_Die_Bowing_Chuck', (22, 22, 6), (0, hy, z0 + TD + 3), 'black', 'head')
box(A4, 'Cable_Chain_Y', (40, 300, 15), (-200, 40, 427.5), 'black')   # above the carriage (top 400), below the FFU

# ---------------------------------------------------------------- 05 alignment stage + dual vision probe
sx, sy = STAGE
for s in (-1, 1):
    box(A5, f'Stage_Y_Guide_{"L" if s < 0 else "R"}', (10, 224, 7), (sx + 69 * s, sy, 3.5), 'steel')
box(A5, 'Stage_Y_Carriage', (206, 172, 10), (sx, sy, 12), 'alu')
box(A5, 'Stage_X_Guide_F', (198, 9, 5), (sx, sy - 60, 19.5), 'steel')
box(A5, 'Stage_X_Guide_B', (198, 9, 5), (sx, sy + 60, 19.5), 'steel')
box(A5, 'Stage_X_Carriage', (172, 155, 9), (sx, sy, 26.5), 'alu')
cyl(A5, 'Theta_Rotary_Stage', 67, 11, (sx, sy, 31), 'black')
box(A5, 'Piezo_Flexure_Stage', (129, 129, 7), (sx, sy, 45.5), 'piezo', 'fine')
cyl(A5, 'Vacuum_Chuck_Ceramic', 47, 7, (sx, sy, 49), 'ceramic', 'fine')   # smaller than the wafer: 3 mm edge overhang for the gripper fingers
# probe rail stays LEFT of x = -108: the head (half-width 21.5) can drop straight to the coupon
box(A5, 'Probe_Column', (22, 26, 146), (-200, 110, 73), 'alu')
box(A5, 'Probe_Rail_Arm', (12, 40, 7), (-200, 90, 132.5), 'alu')
box(A5, 'Probe_Rail', (132, 10, 7), (-174, 70, 132.5), 'steel')
PRX = -170.0   # probe body centre x at home (retracted); inserted = -58 (lens over the stage)
box(A5, 'Probe_Hanger', (12, 12, 10), (PRX - 60, 70, 124), 'alud', 'probe')   # hanger at the far (left) end of the body
box(A5, 'Probe_Body', (138, 22, 14), (PRX, 70, 112), 'white', 'probe')
box(A5, 'Probe_Optics', (31, 26, 17), (PRX + 58, 70, 112), 'black', 'probe')
cyl(A5, 'Probe_Lens_Up', 6, 7, (PRX + 58, 70, 120.5), 'lens', 'probe')
cyl(A5, 'Probe_Lens_Down', 6, 7, (PRX + 58, 70, 103.5), 'lens', 'probe', axis=(0, 0, -1))

# ---------------------------------------------------------------- 06 IR camera (rides on the X carriage, 80 mm LEFT of the head)
IRX = -80.0
box(A6, 'IR_Camera_Arm_X', (40, 10, 12), (-67, hy + 50.5, 290), 'alu', 'carriage')
box(A6, 'IR_Camera_Arm_Y', (12, 50, 12), (IRX, hy + 25, 290), 'alu', 'carriage')
box(A6, 'IR_Camera_Body', (30, 30, 45), (IRX, hy, 262.5), 'black', 'carriage')
box(A6, 'IR_Camera_Band', (31, 31, 5), (IRX, hy, 275), 'irband', 'carriage')
cyl(A6, 'IR_Lens', 9, 20, (IRX, hy, 220), 'black', 'carriage')
cyl(A6, 'IR_Window_1300nm', 8, 2, (IRX, hy, 218), 'irlens', 'carriage')

# ---------------------------------------------------------------- 07 HMI
box(A7, 'HMI_Arm', (55, 5, 5), (315, -247, 180), 'alu')
box(A7, 'HMI_Touch_Panel_7in', (105, 8, 69), (355, -262, 180), 'black', R=rotz(25))

# ---------------------------------------------------------------- 08 in-machine anneal chamber (100 mm wafer, inside the gantry reach)
ax, ay, _ = STATIONS['anneal']
box(A8, 'Anneal_Chamber_Base', (126, 120, 40), (ax, ay, 20), 'white')
cyl(A8, 'Anneal_Hot_Plate', 47, 4, (ax, ay, 40), 'ceramic')            # smaller than the wafer, like the chuck
box(A8, 'Anneal_Lid_Window', (110, 110, 4), (ax, ay, 66), 'glass', 'lid')
for nm, sz, c in [('F', (110, 4, 20), (ax, ay - 53, 54)), ('B', (110, 4, 20), (ax, ay + 53, 54)),
                  ('L', (4, 102, 20), (ax - 53, ay, 54)), ('R', (4, 102, 20), (ax + 53, ay, 54))]:
    box(A8, f'Anneal_Lid_Wall_{nm}', sz, c, 'alu', 'lid')
# the lid SLIDES BACK (+Y 115 mm) on two side rails, so the wafer gripper can come straight down
LID_TRAVEL = 115.0
for s_ in (-1, 1):
    side = 'L' if s_ < 0 else 'R'
    box(A8, f'Anneal_Lid_Rail_{side}', (6, 230, 8), (ax + 60 * s_, ay + 60, 48), 'steel')
    box(A8, f'Anneal_Lid_Rail_Post_{side}', (6, 6, 44), (ax + 60 * s_, ay + 160, 22), 'alud')   # insert 30 mm from the granite edge
    box(A8, f'Anneal_Lid_Slider_{side}', (8, 20, 10), (ax + 60 * s_, ay, 57), 'alud', 'lid')

# ---------------------------------------------------------------- 09 wafer edge gripper (on the X carriage, 80 mm RIGHT of the head)
GRX = 80.0                 # gripper axis x offset from the head axis
GR_FINGER0 = 119.0         # finger-bottom z when retracted
GR_STROKE_STAGE = GR_FINGER0 - (WAFER_TOP - WT_WAFER - 2.0)   # fingers 2 mm below the wafer bottom on the chuck (65.0)
GR_STROKE_OVEN = GR_FINGER0 - (44.0 - 2.0)                   # same on the hot plate (77.0)
box(A9, 'Gripper_Arm_X', (40, 10, 12), (67, hy + 50.5, 290), 'alu', 'carriage')
box(A9, 'Gripper_Arm_Y', (12, 50, 12), (GRX, hy + 25, 290), 'alu', 'carriage')
box(A9, 'Gripper_Z_Cylinder', (24, 24, 70), (GRX, hy, 255), 'black', 'carriage')
cyl(A9, 'Gripper_Rod', 5, 143, (GRX, hy, 137), 'steel', 'gripper')
box(A9, 'Gripper_Crossbar', (100, 8, 6), (GRX, hy, 134), 'alud', 'gripper')
tube(A9, 'Gripper_Ring', 55, 49, 6, (GRX, hy, 125), 'alu', 'gripper')
for i, ang in enumerate((90, 210, 330), 1):
    a_ = np.radians(ang)
    box(A9, f'Gripper_Finger_{i}', (4, 4, 6), (GRX + 52 * np.cos(a_), hy + 52 * np.sin(a_), 122), 'black', 'gripper')

# ---------------------------------------------------------------- work pieces (shown in CAD at their start positions)
box(A3, 'Test_Die_20x20_FaceDown', (DIE, DIE, TD), (tx, ty, 14 + TD / 2), 'silicon', 'die')
cyl(A5, 'Substrate_Wafer_100mm', 50, WT_WAFER, (sx, sy, 56), 'silicon', 'wafer')
for i, dx in enumerate((-24, 24), 1):      # dies bonded in earlier cycles (D2W: many dies per wafer)
    box(A5, f'Bonded_Die_{i}', (DIE, DIE, TD), (sx + dx, sy, WAFER_TOP + TD / 2), 'silicon', 'wafer')

PARTS[:] = [p for p in PARTS if p is not None]

import math, struct

def perp(a):
    a = unit(a)
    t = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    return unit(t - a * np.dot(t, a))

PARTS5 = [(a, n, k, p, rgb(m)) for a, n, k, p, m, g in PARTS]   # (module, name, kind, params, colour)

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

def write_step(path):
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

    top_pd, top_pds = product('HB-EDU', 'HB-EDU_v2_Hybrid_Bonder_Assembly')
    top_ax = S.ax2(O, Z, X)
    top_rep = S.add(f"SHAPE_REPRESENTATION('HB-EDU_v2_Hybrid_Bonder_Assembly',({top_ax}),{ctx})")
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
    hdr = ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('HB-EDU v2 educational hybrid bonder - head-carried concept layout'),'2;1');\n"
           "FILE_NAME('HB-EDU_v2_Hybrid_Bonder.step','2026-11-04T00:00:00',(''),(''),'HB-EDU generator','','');\n"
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

def write_stl(path):
    tris = []
    for _, _, kind, p, _ in PARTS5:
        for poly in mesh_part(kind, p):
            for k in range(1, len(poly) - 1): tris.append((poly[0], poly[k], poly[k + 1]))
    with open(path, 'wb') as fh:
        fh.write(b'HB-EDU v2 hybrid bonder concept (mm)'.ljust(80, b' '))
        fh.write(struct.pack('<I', len(tris)))
        for a, b, c in tris:
            n = np.cross(b - a, c - a); ln = np.linalg.norm(n); n = n / ln if ln else n
            fh.write(struct.pack('<12fH', *n, *a, *b, *c, 0))
    return len(tris)


if __name__ == '__main__':
    import sys, os
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    ne, nedge = write_step(os.path.join(out, 'HB-EDU_v2_Hybrid_Bonder.step'))
    nt = write_stl(os.path.join(out, 'HB-EDU_v2_Hybrid_Bonder.stl'))
    print(f'{len(PARTS5)} bodies -> STEP ({ne} entities, every edge shared by exactly two faces), STL ({nt} triangles)')
    try:
        import hbedu_collision_check as cc
        print('collision sweep over the 9-step head motion:')
        cc.run('hbedu_v2_cad', -IRX)
    except ImportError:
        pass
