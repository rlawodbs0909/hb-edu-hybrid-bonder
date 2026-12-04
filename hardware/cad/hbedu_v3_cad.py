# -*- coding: utf-8 -*-
"""HB-EDU v3 CAD generator: the automated hybrid-bonding training CELL (mm, Z up, front = -Y).
Run: python hbedu_v3_cad.py <output folder>  ->  AP214 STEP assembly, binary STL, bonder sweep + robot path sweep.

v3 history (Issues #21 #22 #23): a single bonder that did everything (v2) -> zoned bonder (v3 stage 1) ->
three separate tools carried by hand in N2 pods (v3 stage 2) -> this cell (v3 final): the same three tools
joined side by side, each in its own enclosure, served by one robot in a common N2 tunnel.

  LP  load port (x = -1005)      operator loads one carrier through the side door
  A   die-prep module (x = -620) SRD with chuck lift, glass-walled RF plasma chamber, integrated goniometer
  B   flip-chip bonder (x = 0)   unchanged process head; flipper drive moved to the back so the robot can reach in
  C   N2 batch oven (x = 540)    5-slot cassette, load door to the tunnel, quartz side window

Every module keeps its own enclosure (own air / own atmosphere) and opens to a common N2-purged transfer tunnel along
the front only through a slit door.  A linear-track robot with a lift and a 4-stage telescopic arm (base guide + 3 nested slides + blade) carries the
carrier / target wafer between stations; each station lifts the work piece off the blade with 3 lift pins (SRD: chuck
lift, cassettes: slot ledges).  Each part: (module, name, kind, params, material, group)."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np
import cadlib as L
from cadlib import box, cyl, tube, rotz, MAT, PARTS

L.reset()
MAT['heater'] = ('b8642c', 'metal'); MAT['quartz'] = ('e8f4ff', 'glass'); MAT['dark'] = ('3a4049', 'plastic')
TD = 0.75; DIE = 20.0; PITCH = 24.0; WT = 0.525
SITES = [(dx, dy) for dy in (-PITCH, 0, PITCH) for dx in (-PITCH, 0, PITCH)]
COUPON = (0.0, -43.0)            # monitor coupon pocket on the carrier (front band, outside the 3 x 3 die field)
BZ = -80.0                       # bench top

# ---------------------------------------------------------------- B: bonder (as in v3 stage 2 unless noted)
HOME = np.array([0.0, 60.0, 180.0]); YOFF = -86.5; YG0 = HOME[1] - YOFF; ZT = 180.0
W_HALF, D_HALF = 320.0, 260.0; POST_X, POST_Y = 300.0, 240.0; RAIL_X = 270.0
STAGE = np.array([0.0, 60.0]); WAFER_TOP = 56.0 + WT
CAR = np.array([-150.0, -130.0]); CAR_TOP = 34.0; DIE_TOP_ON_CARRIER = CAR_TOP + WT + TD
FLIP_PIVOT = np.array([-90.0, -130.0, 46.0]); PAD_GAP = 0.3
FLIP = np.array([2 * FLIP_PIVOT[0] - CAR[0], CAR[1]]); FLIP_TIP_Z = 2 * FLIP_PIVOT[2] - DIE_TOP_ON_CARRIER
INSP = np.array([40.0, -130.0]); REJECT = np.array([140.0, -130.0])
STATIONS = dict(carrier=(*CAR, DIE_TOP_ON_CARRIER), handover=(*FLIP, FLIP_TIP_Z), inspect=(*INSP, 60.0),
                stage=(*STAGE, WAFER_TOP), reject=(*REJECT, 40.0))
IRX = -80.0; PRX = -170.0

# ---------------------------------------------------------------- cell layout
LPX, AX, CX = -1005.0, -620.0, 540.0
TUN_Y0, TUN_Y1, TUN_Z1 = -420.0, -262.0, 160.0     # transfer tunnel (front)
TRACK_Y = -385.0; HAND_Y0 = -345.0                 # robot track / blade centre when retracted
# robot stations: x, y (carrier centre), zs (carrier bottom when resting on the station), lift kind
RS = dict(LP=(LPX, -150.0, 20.0, 'ledge'), SRD=(-815.0, -90.0, 15.0, 'pins'), PL=(AX, -60.0, -10.0, 'pins'),
          GO=(-430.0, -60.0, -10.0, 'pins'), IND=(CAR[0], CAR[1], CAR_TOP, 'pins'), STG=(STAGE[0], STAGE[1], 56.0, 'pins'),
          OVN=(CX, 0.0, 70.0, 'ledge'))
SRD_DOWN = -29.0                                   # spin chuck drops this far into the bowl to process
INDEXER_HOME_FOR_ROBOT = True                      # the indexer returns to (0, 0) before the robot reaches in (flipper hub clearance 2 mm)
PIN_STROKE = dict(STG=26.0)                        # stage pins lift higher: the arm must clear the dark-field lasers (z 61)
BLADE_GAP = dict(STG=20.0)                         # blade height above the station surface when picking / placing
GONIO_NEEDLE = (RS['GO'][0] + COUPON[0], RS['GO'][1] + COUPON[1])
OVEN_SLOTS = [10.0, 25.0, 40.0, 55.0, 70.0]

M = dict(BN='01_Bench_and_Tunnel', B1='02_Bonder_Base_Enclosure', B3='03_Die_Supply_Flipper', B4='04_Gantry_BondHead',
         B5='05_Align_Stage', B6='06_Die_and_IR_Inspection', RB='07_Transfer_Robot', A='08_Die_Prep_Module',
         C='09_Anneal_Oven', LP='10_Load_Port', HM='11_HMI', U='12_Facility_Utilities')


def panel_wall(mod, name, x0, x1, y, z0, z1, opening, mat='panel', t=4, grp='static'):
    """Wall in the XZ plane at y with ONE rectangular opening (xc, w, zb, zt); drawn as up to 4 boxes."""
    xc, w, zb, zt = opening
    if zb > z0: box(mod, name + '_Below', (x1 - x0, t, zb - z0), ((x0 + x1) / 2, y, (z0 + zb) / 2), mat, grp)
    box(mod, name + '_Above', (x1 - x0, t, z1 - zt), ((x0 + x1) / 2, y, (zt + z1) / 2), mat, grp)
    if xc - w / 2 > x0: box(mod, name + '_L', (xc - w / 2 - x0, t, zt - zb), ((x0 + xc - w / 2) / 2, y, (zb + zt) / 2), mat, grp)
    if x1 > xc + w / 2: box(mod, name + '_R', (x1 - xc - w / 2, t, zt - zb), ((xc + w / 2 + x1) / 2, y, (zb + zt) / 2), mat, grp)


def wall_multi(mod, name, x0, x1, y, z0, z1, zb, zt, ops, mat='panel', t=4):
    """XZ wall with several openings sharing the band zb..zt: ops = [(xc, w), ...] sorted by x."""
    box(mod, name + '_Low', (x1 - x0, t, zb - z0), ((x0 + x1) / 2, y, (z0 + zb) / 2), mat)
    box(mod, name + '_High', (x1 - x0, t, z1 - zt), ((x0 + x1) / 2, y, (zt + z1) / 2), mat)
    xs = [x0] + [v for xc, w in ops for v in (xc - w / 2, xc + w / 2)] + [x1]
    for i in range(0, len(xs), 2):
        a, b = xs[i], xs[i + 1]
        if b - a > 1: box(mod, f'{name}_Mullion_{i // 2}', (b - a, t, zt - zb), ((a + b) / 2, y, (zb + zt) / 2), mat)


def slit_door(mod, name, xc, w, zb, zt, y, grp, mat='alud'):
    """Slit door plate covering an opening; the plate slides DOWN by its height to open (group grp)."""
    box(mod, name + '_Frame_Top', (w + 24, 14, 8), (xc, y - 9, zt + 4), 'alud')
    box(mod, name + '_Frame_L', (8, 14, zt - zb + 16), (xc - w / 2 - 4, y - 9, (zb + zt) / 2), 'alud')
    box(mod, name + '_Frame_R', (8, 14, zt - zb + 16), (xc + w / 2 + 4, y - 9, (zb + zt) / 2), 'alud')
    box(mod, name + '_Actuator', (60, 20, 22), (xc, y - 12, zb - 20), 'dark')
    H = zt - zb + 4
    if mat == 'viewport':
        box(mod, name + '_Plate_Steel_Low', (w + 6, 6, H * .3), (xc, y - 6, zb - 2 + H * .15), 'steel', grp)
        box(mod, name + '_Plate_Steel_High', (w + 6, 6, H * .2), (xc, y - 6, zt + 2 - H * .1), 'steel', grp)
        box(mod, name + '_Plate_Steel_L', (w * .2, 6, H * .5), (xc - w * .4 - 1.5, y - 6, zb - 2 + H * .55), 'steel', grp)
        box(mod, name + '_Plate_Steel_R', (w * .2, 6, H * .5), (xc + w * .4 + 1.5, y - 6, zb - 2 + H * .55), 'steel', grp)
        box(mod, name + '_Plate_Viewport', (w * .6 + 3, 4, H * .5), (xc, y - 6, zb - 2 + H * .55), 'quartz', grp)
        box(mod, name + '_Plate_Oring_Seal', (w + 8, 2, 3), (xc, y - 2, zb - 2), 'black', grp)
    else:
        box(mod, name + '_Plate', (w + 6, 6, H), (xc, y - 6, (zb + zt) / 2), mat, grp)
        if mat != 'alud':
            for nm, sz, c in (('Rim_T', (w + 6, 7, 5), (xc, y - 6, zt - .5)), ('Rim_B', (w + 6, 7, 5), (xc, y - 6, zb - 2 + 2.5)),
                              ('Rim_L', (5, 7, H), (xc - w / 2 - .5, y - 6, (zb + zt) / 2)), ('Rim_R', (5, 7, H), (xc + w / 2 + .5, y - 6, (zb + zt) / 2))):
                box(mod, f'{name}_Plate_{nm}', sz, c, 'alud', grp)
            box(mod, name + '_Plate_Handle_Seal', (w * .5, 3, 4), (xc, y - 10, (zb + zt) / 2), 'black', grp)


def lift_pins(mod, prefix, cx, cy, ztop, grp, r=32.0):
    """3 lift pins (x = +/-r, clear of the 40 mm robot blade); drawn retracted with their tips at ztop."""
    for k, (dx, dy) in enumerate([(r, 0), (-r, 14), (-r, -14)]):
        cyl(mod, f'{prefix}_Lift_Pin_{k+1}', 1.6, 24, (cx + dx, cy + dy, ztop - 24), 'steel', grp)


# ================================================================ bench + transfer tunnel
box(M['BN'], 'Lab_Bench_Top_1900x740', (1900, 740, 30), (-150, -70, BZ - 15), 'white')
for i, x in enumerate((-1060, -500, 280, 760)):
    for s, y in (('F', -400), ('B', 260)):
        box(M['BN'], f'Lab_Bench_Leg_{i+1}{s}', (40, 40, 700), (x, y, BZ - 380), 'alud')
tx0, tx1 = -1080.0, 760.0
box(M['BN'], 'Tunnel_Floor', (tx1 - tx0, TUN_Y1 - TUN_Y0, 6), ((tx0 + tx1) / 2, (TUN_Y0 + TUN_Y1) / 2, BZ + 3), 'alud')
for y in (TUN_Y0, TUN_Y1):
    for z in (BZ + 10, TUN_Z1):
        box(M['BN'], f'Tunnel_Profile_{"F" if y == TUN_Y0 else "B"}_{"Low" if z < 0 else "Top"}', (tx1 - tx0, 12, 12), ((tx0 + tx1) / 2, y, z), 'alu')
for i, x in enumerate(np.linspace(tx0, tx1, 6)):
    box(M['BN'], f'Tunnel_Post_{i+1}', (12, 12, TUN_Z1 - BZ), (x, TUN_Y0 - 10, (BZ + TUN_Z1) / 2), 'alu')
box(M['BN'], 'Tunnel_Front_Window', (tx1 - tx0, 4, TUN_Z1 - BZ - 20), ((tx0 + tx1) / 2, TUN_Y0 - 2, (BZ + TUN_Z1) / 2), 'panel')
box(M['BN'], 'Tunnel_Top_Window', (tx1 - tx0, TUN_Y1 - TUN_Y0, 4), ((tx0 + tx1) / 2, (TUN_Y0 + TUN_Y1) / 2, TUN_Z1 + 8), 'panel')
for x, n in ((tx0, 'L'), (tx1, 'R')):
    box(M['BN'], f'Tunnel_End_Window_{n}', (4, TUN_Y1 - TUN_Y0, TUN_Z1 - BZ), (x, (TUN_Y0 + TUN_Y1) / 2, (BZ + TUN_Z1) / 2), 'panel')
box(M['BN'], 'Tunnel_N2_Inlet_Diffuser', (300, 40, 12), (-300, -340, TUN_Z1 - 4), 'white')
box(M['BN'], 'Tunnel_O2_Sensor', (40, 30, 50), (700, -300, BZ + 40), 'dark')
box(M['BN'], 'Tunnel_N2_Line', (900, 10, 10), (-300, -275, TUN_Z1 - 4), 'steel')
# throats: tunnel back wall to each module front wall (keeps the N2 tunnel closed around every slit)
for x, w, name in ((LPX, 150, 'LP'), (AX, 600, 'A'), (0, 640, 'B'), (CX, 360, 'C')):
    depth = (-200.0 if name == 'C' else -240.0) - TUN_Y1
    for s in (-1, 1):
        box(M['BN'], f'Throat_{name}_Side_{"L" if s < 0 else "R"}', (6, depth, TUN_Z1 - BZ - 20), (x + s * (w / 2 - 3), TUN_Y1 + depth / 2, (BZ + TUN_Z1) / 2), 'panel')
    box(M['BN'], f'Throat_{name}_Roof', (w, depth, 6), (x, TUN_Y1 + depth / 2, TUN_Z1 - 7), 'panel')

# ================================================================ transfer robot (drawn at x = 0, blade retracted, blade top z = 0)
box(M['RB'], 'Robot_Track_Rail', (tx1 - tx0 - 40, 40, 12), ((tx0 + tx1) / 2, TRACK_Y, BZ + 12), 'steel')
box(M['RB'], 'Robot_Track_Cover', (tx1 - tx0 - 40, 20, 10), ((tx0 + tx1) / 2, TRACK_Y - 32, BZ + 11), 'black')
box(M['RB'], 'Robot_Carriage', (130, 66, 26), (0, TRACK_Y, BZ + 31), 'alud', 'rx')
box(M['RB'], 'Robot_Lift_Column', (56, 44, 190), (0, TRACK_Y, BZ + 44 + 95), 'white', 'rx')
box(M['RB'], 'Robot_Column_Cap', (60, 48, 8), (0, TRACK_Y, BZ + 44 + 194), 'alud', 'rx')
box(M['RB'], 'Robot_Lift_Block', (70, 44, 28), (0, TRACK_Y + 32, -30), 'alu', 'rz')
# 4-stage telescopic arm (Issue #23 follow-up): base guide + 3 nested slides + blade, each stage moves 1/4 of the stroke,
# so every slide keeps >= 23 mm of overlap on the one below at full reach (405 mm to the bonder stage) - nothing floats.
TELE_L = 124.0
for name, w, zc, g in (('Robot_Arm_Base_Guide', 34, -14.5, 'rz'), ('Robot_Arm_Slide1', 30, -11.5, 'r1'),
                       ('Robot_Arm_Slide2', 26, -8.5, 'r1b'), ('Robot_Arm_Slide3', 22, -5.5, 'r1c')):
    box(M['RB'], name, (w, TELE_L, 3), (0, HAND_Y0 - 7, zc), 'alud' if g != 'rz' else 'alu', g)   # 3 mm hard-anodised slides
box(M['RB'], 'Robot_Blade', (40, 110, 4), (0, HAND_Y0 - 10, -2), 'ceramic', 'r2')      # tip 45 mm past the wafer centre
box(M['RB'], 'Robot_Blade_Wrist', (52, 14, 10), (0, HAND_Y0 - 66, 1), 'dark', 'r2')
for s in (-1, 1):
    box(M['RB'], f'Robot_Blade_Vacuum_Pad_{"L" if s < 0 else "R"}', (8, 8, 1), (12 * s, HAND_Y0 + 20, 0.5), 'black', 'r2')
cyl(M['RB'], 'Robot_Wafer_Sensor', 4, 6, (0, HAND_Y0 - 66, 6), 'blue', 'r2')

# ================================================================ LP: load port (operator side door on the left)
lp0, lp1 = LPX - 75, LPX + 75
for i, (x, y) in enumerate([(lp0, -240), (lp1, -240), (lp0, -40), (lp1, -40)]):
    box(M['LP'], f'LP_Post_{i+1}', (14, 14, 340), (x, y, BZ + 170), 'alu')
box(M['LP'], 'LP_Roof', (164, 214, 10), (LPX, -140, BZ + 345), 'white')
box(M['LP'], 'LP_Side_Door_Operator', (4, 190, 300), (lp0 - 2, -140, BZ + 170), 'panel', 'lpdoor')
box(M['LP'], 'LP_Side_Door_Handle', (6, 10, 60), (lp0 - 8, -60, BZ + 170), 'alu', 'lpdoor')
box(M['LP'], 'LP_Back_Panel', (150, 4, 330), (LPX, -40, BZ + 170), 'panel')
box(M['LP'], 'LP_Right_Panel', (4, 196, 330), (lp1, -140, BZ + 170), 'panel')
panel_wall(M['LP'], 'LP_Front_Wall', lp0, lp1, -240, BZ, BZ + 340, (LPX, 120, 0, 50))
slit_door(M['LP'], 'LP_Slit', LPX, 120, 0, 50, -240, 'dLP', mat='panel')
box(M['LP'], 'LP_Cassette_Base', (140, 140, 8), (LPX, -150, BZ + 4 + 8), 'alud')
cyl(M['LP'], 'LP_Cassette_Pedestal', 20, -22 - (BZ + 16), (LPX, -150, BZ + 16), 'alud')
box(M['LP'], 'LP_Cassette_Floor', (128, 110, 2), (LPX, -150, -21), 'tray')
for s in (-1, 1):
    box(M['LP'], f'LP_Cassette_Rail_{"L" if s < 0 else "R"}', (8, 110, 40), (LPX + 60 * s, -150, 0), 'tray')
    box(M['LP'], f'LP_Cassette_Ledge_{"L" if s < 0 else "R"}', (14, 100, 3), (LPX + 52 * s, -150, RS['LP'][2] - 1.5), 'tray')
box(M['LP'], 'LP_Cassette_Back', (128, 8, 40), (LPX, -84, 0), 'tray')
box(M['LP'], 'LP_RFID_Reader', (30, 10, 16), (LPX, -70, 10), 'blue')

# ================================================================ A: die-prep module (own mini-environment, clear panels)
a0, a1 = AX - 300, AX + 300
for i, (x, y) in enumerate([(a0, -240), (a1, -240), (a0, 240), (a1, 240)]):
    box(M['A'], f'A_Post_{i+1}', (20, 20, 500), (x, y, BZ + 250), 'alu')
box(M['A'], 'A_Base_Plate', (600, 480, 12), (AX, 0, BZ + 6), 'alud')
for y, n in ((-240, 'Front'), (240, 'Back')):
    for z, t in ((BZ + 500, 'Top'), (BZ + 12, 'Low')):
        box(M['A'], f'A_Profile_{n}_{t}', (620, 20, 20), (AX, y, z), 'alu')
for x, n in ((a0, 'Left'), (a1, 'Right')):
    box(M['A'], f'A_Profile_{n}_Top', (20, 500, 20), (x, 0, BZ + 500), 'alu')
    box(M['A'], f'A_PC_Panel_{n}', (4, 460, 470), (x, 0, BZ + 255), 'panel')
box(M['A'], 'A_PC_Panel_Back', (580, 4, 470), (AX, 240, BZ + 255), 'panel')
A_ZB, A_ZT = -25.0, 40.0
wall_multi(M['A'], 'A_PC_Front', a0 + 10, a1 - 10, -240, BZ + 20, BZ + 490, A_ZB, A_ZT,
           [(RS['SRD'][0], 150), (RS['PL'][0], 150), (RS['GO'][0], 150)])
for k in ('SRD', 'PL', 'GO'):
    slit_door(M['A'], f'A_Slit_{k}', RS[k][0], 150, A_ZB, A_ZT, -240, 'dA' + k, mat='panel')
box(M['A'], 'A_FFU_Housing', (620, 500, 40), (AX, 0, BZ + 530), 'white')
box(M['A'], 'A_FFU_Fan', (200, 150, 34), (AX, 0, BZ + 567), 'white')
cyl(M['A'], 'A_Exhaust_Duct', 40, 120, (AX + 200, 150, BZ + 550), 'steel')
cyl(M['A'], 'A_Signal_Pole', 6, 20, (a1 - 30, -215, BZ + 550), 'alu')
cyl(M['A'], 'A_Signal_Green', 9, 15, (a1 - 30, -215, BZ + 570), 'green')
cyl(M['A'], 'A_Signal_Yellow', 9, 15, (a1 - 30, -215, BZ + 585), 'yellow')
cyl(M['A'], 'A_Signal_Red', 9, 15, (a1 - 30, -215, BZ + 600), 'red')
# --- SRD (spin chuck lifts to the load height for the robot, drops into the bowl to process)
sx, sy, szs = RS['SRD'][:3]
cyl(M['A'], 'SRD_Motor', 34, 46, (sx, sy, BZ + 12), 'black')
tube(M['A'], 'SRD_Bowl', 80, 74, 70, (sx, sy, BZ + 12), 'plastic')
cyl(M['A'], 'SRD_Bowl_Floor', 74, 4, (sx, sy, BZ + 12), 'plastic')
cyl(M['A'], 'SRD_Spin_Chuck', 44, 8, (sx, sy, szs - 8), 'ceramic', 'spin')
cyl(M['A'], 'SRD_Spin_Shaft', 9, 60, (sx, sy, szs - 68), 'steel', 'spin')
lift_pins(M['A'], 'SRD', sx, sy, szs, 'pSRD')       # the chuck is solid under the blade: 3 pins lift the carrier
cyl(M['A'], 'SRD_Lid_PC_Dome', 84, 4, (sx, sy, 2), 'panel', 'srdLid')
tube(M['A'], 'SRD_Lid_Rim', 86, 80, 8, (sx, sy, 0), 'alud', 'srdLid')
cyl(M['A'], 'SRD_DI_Nozzle', 3, 12, (sx, sy - 30, -6), 'steel', 'srdLid')
cyl(M['A'], 'SRD_N2_Nozzle', 3, 12, (sx, sy + 30, -6), 'steel', 'srdLid')
box(M['A'], 'SRD_Lid_Feed_Lines', (8, 70, 6), (sx, sy, 9), 'steel', 'srdLid')
box(M['A'], 'SRD_Lid_Arm', (24, 40, 8), (sx, sy + 100, 4), 'alud', 'srdLid')
box(M['A'], 'SRD_Lid_Lift_Column', (18, 18, 170), (sx, sy + 122, BZ + 12 + 85), 'alu')
box(M['A'], 'SRD_Lid_Interlock_Switch', (12, 10, 10), (sx + 20, sy + 112, 14), 'red')
box(M['A'], 'SRD_Resistivity_Meter', (60, 40, 40), (sx, 150, BZ + 32), 'dark')
# --- RF plasma chamber: steel frame, quartz windows (front upper, both sides), parallel-plate electrodes
px, py, pzs = RS['PL'][:3]
cx0, cx1, cy0, cy1, cz0, cz1 = px - 100, px + 100, -170.0, 50.0, -70.0, 120.0
box(M['A'], 'PL_Bottom_Plate', (200, 220, 12), (px, (cy0 + cy1) / 2, cz0 + 6), 'steel')
box(M['A'], 'PL_Top_Plate', (200, 220, 12), (px, (cy0 + cy1) / 2, cz1 - 6), 'steel')
for i, (x, y) in enumerate([(cx0, cy0), (cx1, cy0), (cx0, cy1), (cx1, cy1)]):
    box(M['A'], f'PL_Corner_Post_{i+1}', (16, 16, cz1 - cz0 - 24), (x + (8 if x < px else -8), y + (8 if y < py else -8), (cz0 + cz1) / 2), 'steel')
fy = cy0 + 6; fw = cx1 - cx0 - 32
box(M['A'], 'PL_Front_Wall_Below_Slit', (fw, 12, -20 - (cz0 + 12)), (px, fy, (cz0 + 12 - 20) / 2), 'steel')
for s_, n in ((-1, 'L'), (1, 'R')):
    box(M['A'], f'PL_Front_Wall_Slit_Jamb_{n}', (19, 12, 45), (px + s_ * 74.5, fy, 2.5), 'steel')
    box(M['A'], f'PL_Front_Window_Jamb_{n}', (14, 12, 56), (px + s_ * 77, fy, 68), 'steel')
box(M['A'], 'PL_Front_Wall_Band', (fw, 12, 15), (px, fy, 32.5), 'steel')
box(M['A'], 'PL_Front_Wall_Top_Band', (fw, 12, 12), (px, fy, 102), 'steel')
box(M['A'], 'PL_Front_Quartz_Window', (140, 6, 56), (px, fy, 68), 'quartz')
for x, n in ((cx0 + 3, 'L'), (cx1 - 3, 'R')):
    box(M['A'], f'PL_Side_Quartz_Window_{n}', (6, 188, 166), (x, (cy0 + cy1) / 2, (cz0 + cz1) / 2), 'quartz')
box(M['A'], 'PL_Back_Wall', (168, 12, 166), (px, cy1 - 6, (cz0 + cz1) / 2), 'steel')
slit_door(M['A'], 'PL_Slit_Valve', px, 130, -20, 25, cy0 + 2, 'dPLv', mat='viewport')
cyl(M['A'], 'PL_Lower_Electrode_Pedestal', 46, pzs - (cz0 + 12), (px, py, cz0 + 12), 'steel')
tube(M['A'], 'PL_Lower_Electrode_Insulator', 54, 46, 30, (px, py, cz0 + 12), 'ceramic')
lift_pins(M['A'], 'PL', px, py, pzs, 'pPL')
cyl(M['A'], 'PL_Showerhead_Upper_Electrode', 80, 8, (px, py, 42), 'steel')
cyl(M['A'], 'PL_Gas_Feed', 8, 62, (px, py, 50), 'steel')
box(M['A'], 'PL_RF_Match_Box', (140, 120, 50), (px, py, cz1 + 25), 'white')
cyl(M['A'], 'PL_Capacitance_Gauge', 14, 40, (px + 70, py + 40, cz1), 'steel')
cyl(M['A'], 'PL_Foreline', 14, 110, (px - 50, cy1, BZ + 40), 'steel', axis=(0, 1, 0))
box(M['A'], 'PL_Back_Bulkhead_Feedthrough', (220, 10, 80), (px, 236, 215), 'steel')   # RF, gas and vacuum leave module A here

# ================================================================ facility utilities, outside the cell (plasma support)
# Only the chamber, electrodes, RF matching box and gauges sit in module A. The dry pump stands on the floor under the
# bench; the 13.56 MHz RF generator, MFC gas box and vacuum controller sit in a 19-inch rack behind the bench; N2/O2
# come from cylinders in a gas cabinet; the pump exhaust (ozone) goes to the building exhaust.
FLOOR = BZ - 730.0
UY = 470.0                                          # rack centre line, behind the bench back edge (y = 300)
box(M['U'], 'U_Dry_Pump_Body', (360, 220, 240), (px, 20, FLOOR + 140), 'alud')
cyl(M['U'], 'U_Dry_Pump_Motor', 80, 160, (px + 260, 20, FLOOR + 140), 'black', axis=(1, 0, 0))
box(M['U'], 'U_Dry_Pump_Skid', (420, 260, 20), (px + 40, 20, FLOOR + 10), 'black')
cyl(M['U'], 'U_Foreline_Riser', 14, (BZ + 40) - (FLOOR + 260), (px - 50, 160, FLOOR + 260), 'steel')
cyl(M['U'], 'U_Foreline_Bellows', 18, 40, (px - 50, 160, FLOOR + 260), 'alu')
cyl(M['U'], 'U_Pump_Exhaust_Line', 16, 210, (px + 120, 130, FLOOR + 200), 'steel', axis=(0, 1, 0))
cyl(M['U'], 'U_Pump_Exhaust_Run', 16, 180, (px + 120, 340, FLOOR + 200), 'steel', axis=(1, 0, 0))
cyl(M['U'], 'U_Exhaust_Riser_To_Scrubber', 22, 1500, (px + 300, 340, FLOOR + 184), 'steel')
box(M['U'], 'U_Rack_Frame', (520, 300, 1000), (px, UY, FLOOR + 500), 'alud')
for nm, h, zc, mat in (('U_RF_Generator_13_56MHz_300W', 90, 820, 'white'), ('U_MFC_Gas_Box_N2_O2', 140, 670, 'alu'),
                       ('U_Vacuum_Controller', 60, 560, 'white'), ('U_Plasma_PLC_Interlock', 90, 450, 'white')):
    box(M['U'], nm, (460, 12, h), (px, UY + 156, FLOOR + zc), mat)      # front panels face the service aisle behind the bench
box(M['U'], 'U_Gas_Cabinet', (340, 300, 1400), (px - 560, UY, FLOOR + 700), 'panel')
for nm, dx in (('U_N2_Cylinder', -80), ('U_O2_Cylinder', 80)):
    cyl(M['U'], nm, 70, 1250, (px - 560 + dx, UY, FLOOR + 20), 'steel')
# lines: RF coax and gas tubing run up behind module A, cross the back panel at the bulkhead and drop to the chamber
for nm, dx, mat in (('U_RF_Coax', 60, 'black'), ('U_Gas_Line', -85, 'steel')):
    box(M['U'], nm + '_Riser', (12, 12, 230 - (FLOOR + 900)), (px + dx, 316, (230 + FLOOR + 900) / 2), mat)
    box(M['U'], nm + '_Over', (12, 316 - 236, 12), (px + dx, (316 + 236) / 2, 230), mat)
    box(M['A'], nm.replace('U_', 'PL_') + '_In', (12, 236 - py, 12), (px + dx, (236 + py) / 2, 230), mat)
box(M['A'], 'PL_RF_Coax_Drop', (12, 12, 60), (px + 60, py, 200), 'black')
box(M['A'], 'PL_Gas_Line_Drop', (12, 12, 110), (px - 85, py, 175), 'steel')     # enters through the top plate to the showerhead
cyl(M['A'], 'PL_Vent_Valve', 8, 30, (px - 70, py + 60, cz1), 'steel')
# --- integrated goniometer: carrier on a pin pedestal, needle above the monitor coupon, back-light | camera along x
gx, gy, gzs = RS['GO'][:3]
nx, ny = GONIO_NEEDLE
cyl(M['A'], 'GO_Pedestal', 40, gzs - (BZ + 12), (gx, gy, BZ + 12), 'alud')
lift_pins(M['A'], 'GO', gx, gy, gzs, 'pGO', r=30.0)
box(M['A'], 'GO_Column', (16, 16, 190), (gx, gy + 70, BZ + 12 + 95), 'alu')
box(M['A'], 'GO_Arm', (12, 175, 12), (gx, (ny + gy + 70) / 2, 98), 'alu')
box(M['A'], 'GO_Syringe_Pump', (22, 22, 60), (nx, ny, 66), 'white', 'needle')
cyl(M['A'], 'GO_Syringe_Barrel', 4, 22, (nx, ny, 14), 'glass', 'needle')
cyl(M['A'], 'GO_Needle', 0.6, 14, (nx, ny, 0), 'steel', 'needle')
box(M['A'], 'GO_Backlight_LED', (6, 40, 40), (nx - 75, ny, -8), 'white')
box(M['A'], 'GO_Backlight_Post', (10, 10, 60), (nx - 75, ny, BZ + 12 + 30), 'alu')
box(M['A'], 'GO_Camera', (30, 26, 26), (nx + 90, ny, -8), 'black')
cyl(M['A'], 'GO_Lens', 7, 14, (nx + 75, ny, -8), 'lens', axis=(-1, 0, 0))
box(M['A'], 'GO_Camera_Post', (10, 10, 60), (nx + 90, ny, BZ + 12 + 30), 'alu')

# ================================================================ B: bonder base + enclosure (front split: robot slit low, operator door high)
B1, B3, B4, B5, B6 = M['B1'], M['B3'], M['B4'], M['B5'], M['B6']
box(B1, 'Granite_Base_640x520x50', (2 * W_HALF, 2 * D_HALF, 50), (0, 0, -25), 'granite')
for i, (x, y) in enumerate([(-270, -210), (270, -210), (-270, 210), (270, 210)]):
    cyl(B1, f'Isolator_{i+1}', 25, 30, (x, y, BZ), 'rubber')
for i, (x, y) in enumerate([(-POST_X, -POST_Y), (POST_X, -POST_Y), (-POST_X, POST_Y), (POST_X, POST_Y)]):
    box(B1, f'Profile_Post_{i+1}_20x20', (20, 20, 460), (x, y, 230), 'alu')
for z, tag in [(450, 'Top'), (10, 'Bottom')]:
    box(B1, f'Profile_{tag}_Front', (2 * POST_X + 20, 20, 20), (0, -POST_Y, z), 'alu')
    box(B1, f'Profile_{tag}_Back', (2 * POST_X + 20, 20, 20), (0, POST_Y, z), 'alu')
    box(B1, f'Profile_{tag}_Left', (20, 2 * POST_Y + 20, 20), (-POST_X, 0, z), 'alu')
    box(B1, f'Profile_{tag}_Right', (20, 2 * POST_Y + 20, 20), (POST_X, 0, z), 'alu')
box(B1, 'Profile_Mid_Front', (2 * POST_X + 20, 20, 16), (0, -POST_Y, 168), 'alu')
box(B1, 'PC_Panel_Back_t4', (2 * POST_X - 20, 4, 420), (0, POST_Y, 230), 'panel')
box(B1, 'PC_Panel_Left_t4', (4, 2 * POST_Y - 20, 420), (-POST_X, 0, 230), 'panel')
box(B1, 'PC_Panel_Right_t4', (4, 2 * POST_Y - 20, 420), (POST_X, 0, 230), 'panel')
B_SLIT = (-80.0, 340.0, 25.0, 100.0)                # xc, w, zb, zt  (indexer at +/-24 AND stage at +/-24 reachable)
panel_wall(B1, 'PC_Front_Lower', -POST_X + 10, POST_X - 10, -POST_Y, 20, 160, B_SLIT)
slit_door(B1, 'B_Slit', *B_SLIT, -POST_Y, 'dB', mat='panel')
box(B1, 'PC_Door_Front_Upper_t4', (2 * POST_X - 20, 4, 270), (0, -POST_Y, 305), 'panel', 'door')
box(B1, 'Door_Handle', (6, 5, 80), (250, -POST_Y - 5, 300), 'alu', 'door')
box(B1, 'HEPA_FFU_Housing', (2 * W_HALF, 2 * D_HALF, 50), (0, 0, 485), 'white')
box(B1, 'FFU_Fan_Motor', (220, 160, 40), (0, 0, 530), 'white')
box(B1, 'Ionizer_Bar', (560, 12, 10), (0, -215, 430), 'black')
cyl(B1, 'Signal_Tower_Pole', 6, 20, (280, -215, 510), 'alu')
cyl(B1, 'Signal_Tower_Green', 9, 15, (280, -215, 530), 'green')
cyl(B1, 'Signal_Tower_Yellow', 9, 15, (280, -215, 545), 'yellow')
cyl(B1, 'Signal_Tower_Red', 9, 15, (280, -215, 560), 'red')

cx, cy = CAR
box(B3, 'Indexer_Base', (170, 170, 10), (cx, cy, 5), 'alud')
box(B3, 'Indexer_XY_Table', (150, 150, 12), (cx, cy, 16), 'alu', 'carrier')
cyl(B3, 'Carrier_Vacuum_Chuck', 46, 12, (cx, cy, 22), 'ceramic', 'carrier')
lift_pins(B3, 'IND', cx, cy, CAR_TOP, 'pIND')
px_, py_, pz_ = FLIP_PIVOT
box(B3, 'Flipper_Post', (20, 20, 30), (px_, -70, 15), 'alud')
box(B3, 'Flipper_Rotary_Actuator', (30, 30, 30), (px_, -70, pz_), 'black')
cyl(B3, 'Flipper_Shaft', 5, 37, (px_, -122, pz_), 'steel', axis=(0, 1, 0))
pad_bot = DIE_TOP_ON_CARRIER + PAD_GAP
cyl(B3, 'Bernoulli_Pad', 12, 4, (cx, cy, pad_bot), 'steel', 'flipper')
for k, (ex, ey) in enumerate([(-11.5, 0), (11.5, 0), (0, -11.5), (0, 11.5)]):
    cyl(B3, f'Bernoulli_Edge_Pin_{k+1}', 1.0, 1.2, (cx + ex, cy + ey, pad_bot - 0.9), 'black', 'flipper')
box(B3, 'Bernoulli_Pad_Holder', (26, 26, 4), (cx, cy, pad_bot + 6), 'alud', 'flipper')
box(B3, 'Flipper_Arm', (64, 12, 6), (cx + 30, cy, pad_bot + 11), 'alu', 'flipper')
cyl(B3, 'Flipper_Hub', 8, 16, (px_, cy - 8, pz_), 'alud', 'flipper', axis=(0, 1, 0))
box(B3, 'Reject_Bin', (50, 50, 30), (REJECT[0], REJECT[1], 15), 'tray')

for s in (-1, 1):
    side = 'L' if s < 0 else 'R'
    box(B4, f'Y_Linear_Guide_{side}', (15, 440, 10), (RAIL_X * s, 0, 5), 'steel')
    box(B4, f'Y_Linear_Motor_Track_{side}', (10, 420, 14), ((RAIL_X - 22) * s, 0, 7), 'black')
    box(B4, f'Gantry_Carriage_{side}', (30, 50, 12), (RAIL_X * s, YG0, 16), 'alud', 'gantry')
    box(B4, f'Gantry_Pillar_{side}', (40, 60, 288), (RAIL_X * s, YG0, 166), 'alu', 'gantry')
box(B4, 'Gantry_Beam', (580, 50, 60), (0, YG0, 340), 'alu', 'gantry')
box(B4, 'X_Linear_Guide', (540, 6, 12), (0, YG0 - 28, 352), 'steel', 'gantry')
box(B4, 'X_Linear_Motor_Track', (520, 6, 16), (0, YG0 - 28, 328), 'black', 'gantry')
hy = HOME[1]
box(B4, 'X_Carriage_Plate', (110, 10, 120), (0, hy + 50.5, 340), 'alud', 'carriage')
box(B4, 'Z_Axis_Body', (50, 16, 200), (0, hy + 37.5, 300), 'black', 'carriage')
z0 = HOME[2]
box(B4, 'Z_Slide_Plate', (44, 8, 120), (0, hy + 25.5, z0 + 100), 'alud', 'head')
box(B4, 'BondHead_Top_Plate', (43, 43, 5), (0, hy, z0 + 101.25), 'alu', 'head')
cyl(B4, 'BondHead_VCM', 18, 36, (0, hy, z0 + 62.75), 'black', 'head')
cyl(B4, 'BondHead_VCM_Coil', 18.5, 5, (0, hy, z0 + 78), 'copper', 'head')
cyl(B4, 'BondHead_LoadCell_20N', 12, 11, (0, hy, z0 + 51.75), 'blue', 'head')
cyl(B4, 'BondHead_Gimbal', 7.5, 12, (0, hy, z0 + 39.75), 'steel', 'head')
cyl(B4, 'BondHead_Shank', 4.5, 33, (0, hy, z0 + 6.75), 'steel', 'head')
box(B4, 'BondHead_Backside_Vacuum_Collet', (18, 18, 6), (0, hy, z0 + TD + 3), 'black', 'head')
box(B4, 'Cable_Chain_Y', (40, 300, 15), (-200, 30, 427.5), 'black')

sx_, sy_ = STAGE
for s in (-1, 1):
    box(B5, f'Stage_Y_Guide_{"L" if s < 0 else "R"}', (10, 224, 7), (sx_ + 69 * s, sy_, 3.5), 'steel')
box(B5, 'Stage_Y_Carriage', (206, 172, 10), (sx_, sy_, 12), 'alu')
box(B5, 'Stage_X_Guide_F', (198, 9, 5), (sx_, sy_ - 60, 19.5), 'steel')
box(B5, 'Stage_X_Guide_B', (198, 9, 5), (sx_, sy_ + 60, 19.5), 'steel')
box(B5, 'Stage_X_Carriage', (172, 155, 9), (sx_, sy_, 26.5), 'alu')
cyl(B5, 'Theta_Rotary_Stage', 67, 11, (sx_, sy_, 31), 'black')
box(B5, 'Piezo_Flexure_Stage', (129, 129, 7), (sx_, sy_, 45.5), 'piezo', 'fine')
cyl(B5, 'Vacuum_Chuck_Ceramic', 47, 7, (sx_, sy_, 49), 'ceramic', 'fine')
lift_pins(B5, 'STG', sx_, sy_, 56.0, 'pSTG')
box(B5, 'Probe_Column', (22, 26, 146), (-200, sy_ + 40, 73), 'alu')
box(B5, 'Probe_Rail_Arm', (12, 40, 7), (-200, sy_ + 20, 132.5), 'alu')
box(B5, 'Probe_Rail', (132, 10, 7), (-174, sy_, 132.5), 'steel')
box(B5, 'Probe_Hanger', (12, 12, 10), (PRX - 60, sy_, 124), 'alud', 'probe')
box(B5, 'Probe_Body', (138, 22, 14), (PRX, sy_, 112), 'white', 'probe')
box(B5, 'Probe_Optics', (31, 26, 17), (PRX + 58, sy_, 112), 'black', 'probe')
cyl(B5, 'Probe_Lens_Up', 6, 7, (PRX + 58, sy_, 120.5), 'lens', 'probe')
cyl(B5, 'Probe_Lens_Down', 6, 7, (PRX + 58, sy_, 103.5), 'lens', 'probe', axis=(0, 0, -1))
cyl(B5, 'Target_Wafer_100mm', 50, WT, (sx_, sy_, 56), 'silicon', 'wafer')

ix, iy = INSP
box(B6, 'DarkField_Base', (60, 50, 8), (ix, iy, 4), 'alud')
box(B6, 'DarkField_UpCamera', (24, 24, 30), (ix, iy, 23), 'black')
cyl(B6, 'DarkField_UpLens', 8, 10, (ix, iy, 38), 'lens')
for s in (-1, 1):
    box(B6, f'DarkField_Laser_Post_{"L" if s < 0 else "R"}', (6, 6, 52), (ix + 32 * s, iy, 30), 'alu')
    box(B6, f'DarkField_Laser_{"L" if s < 0 else "R"}', (20, 8, 8), (ix + 28 * s, iy, 57), 'black')
box(B6, 'IR_Camera_Arm_X', (40, 10, 12), (-67, hy + 50.5, 290), 'alu', 'carriage')
box(B6, 'IR_Camera_Arm_Y', (12, 50, 12), (IRX, hy + 25, 290), 'alu', 'carriage')
box(B6, 'IR_Camera_Body', (30, 30, 45), (IRX, hy, 262.5), 'black', 'carriage')
box(B6, 'IR_Camera_Band', (31, 31, 5), (IRX, hy, 275), 'irband', 'carriage')
cyl(B6, 'IR_Lens', 9, 20, (IRX, hy, 220), 'black', 'carriage')
cyl(B6, 'IR_Window_1300nm', 8, 2, (IRX, hy, 218), 'irlens', 'carriage')

# ================================================================ C: N2 batch anneal oven (load door to the tunnel, quartz side window)
C = M['C']
o0, o1, oy0, oy1, oz0, oz1 = CX - 180, CX + 180, -200.0, 200.0, BZ, BZ + 400
box(C, 'Oven_Floor', (360, 400, 14), (CX, 0, oz0 + 7), 'white')
box(C, 'Oven_Roof', (360, 400, 20), (CX, 0, oz1 - 10), 'white')
box(C, 'Oven_Left_Wall', (20, 400, 366), (o0 + 10, 0, (oz0 + oz1) / 2), 'white')
box(C, 'Oven_Back_Wall', (320, 20, 366), (CX, oy1 - 10, (oz0 + oz1) / 2), 'white')
# right wall with a quartz window (x = o1)
WZ0, WZ1, WY0, WY1 = -40.0, 140.0, -130.0, 130.0
box(C, 'Oven_Right_Wall_Low', (20, 400, WZ0 - oz0 - 14), (o1 - 10, 0, (oz0 + 14 + WZ0) / 2), 'white')
box(C, 'Oven_Right_Wall_High', (20, 400, oz1 - 20 - WZ1), (o1 - 10, 0, (WZ1 + oz1 - 20) / 2), 'white')
box(C, 'Oven_Right_Wall_Front', (20, WY0 - oy0, WZ1 - WZ0), (o1 - 10, (oy0 + WY0) / 2, (WZ0 + WZ1) / 2), 'white')
box(C, 'Oven_Right_Wall_Back', (20, oy1 - WY1, WZ1 - WZ0), (o1 - 10, (WY1 + oy1) / 2, (WZ0 + WZ1) / 2), 'white')
box(C, 'Oven_Quartz_Side_Window', (8, WY1 - WY0, WZ1 - WZ0), (o1 - 6, 0, (WZ0 + WZ1) / 2), 'quartz')
C_SLIT = (CX, 140.0, 0.0, 100.0)
panel_wall(C, 'Oven_Front_Wall', o0, o1, oy0, oz0 + 14, oz1 - 20, C_SLIT, mat='white', t=20)
slit_door(C, 'Oven_Load_Door', *C_SLIT, oy0 - 10, 'dC')
box(C, 'Oven_Control_Panel', (120, 8, 90), (CX + 100, oy0 - 14, 240), 'black')
box(C, 'Oven_N2_Flowmeter', (24, 20, 80), (CX - 120, oy0 - 18, 240), 'glass')
cyl(C, 'Oven_Exhaust', 25, 80, (CX + 100, 100, oz1), 'steel')
cyl(C, 'Oven_Signal_Pole', 6, 20, (CX - 150, -170, oz1), 'alu')
cyl(C, 'Oven_Signal_Green', 9, 15, (CX - 150, -170, oz1 + 20), 'green')
cyl(C, 'Oven_Signal_Red', 9, 15, (CX - 150, -170, oz1 + 35), 'red')
for i, y in enumerate((-60, 60)):
    box(C, f'Oven_Heater_Panel_Back_{i+1}', (140, 6, 200), (CX + (i * 2 - 1) * 75, oy1 - 24, 40), 'heater')
box(C, 'Oven_Heater_Panel_Left', (6, 300, 200), (o0 + 24, 0, 40), 'heater')
box(C, 'Oven_Heater_Panel_Right_Rear', (6, 60, 200), (o1 - 24, 160, 40), 'heater')
cyl(C, 'Oven_Cassette_Pedestal', 24, 0 - (oz0 + 14) - 6, (CX, 0, oz0 + 14), 'steel')
box(C, 'Oven_Cassette_Base', (140, 140, 6), (CX, 0, -3), 'steel')
for s in (-1, 1):
    for j, yy in enumerate((-50, 50)):
        box(C, f'Oven_Cassette_Post_{"L" if s < 0 else "R"}{j+1}', (8, 14, 92), (CX + 60 * s, yy, 46), 'steel')
    for k, z in enumerate(OVEN_SLOTS):
        box(C, f'Oven_Slot_Ledge_{"L" if s < 0 else "R"}{k+1}', (14, 114, 2), (CX + 52 * s, 0, z - 1), 'steel')
box(C, 'Oven_Cassette_Back_Post', (14, 8, 92), (CX, 58, 46), 'steel')
for k, z in enumerate(OVEN_SLOTS[:4]):
    cyl(C, f'Oven_Wafer_{k+1}', 50, WT, (CX, 0, z), 'silicon')
cyl(C, 'Oven_Thermocouple', 2, 120, (CX + 40, 50, 0), 'steel')

# ================================================================ HMI: cell controller screen above the tunnel, in front of B
box(M['HM'], 'HMI_Stand', (30, 30, 300), (800, -330, BZ + 150), 'alud')
box(M['HM'], 'HMI_Cell_Controller_Panel', (230, 10, 150), (800, -350, BZ + 340), 'black', R=rotz(-20))
box(M['HM'], 'HMI_Panel_Mount', (60, 20, 40), (806, -322, BZ + 300), 'alud')

# ================================================================ bonder motion keyframes
def _kf():
    H, FL, IN, RB, CT = HOME, FLIP, INSP, REJECT, WAFER_TOP
    steps = {
        'PICK':    [[0, *H], [1.6, FL[0], FL[1], ZT], [2.4, FL[0], FL[1], ZT], [3.0, FL[0], FL[1], FLIP_TIP_Z],
                    [3.5, FL[0], FL[1], FLIP_TIP_Z], [4.3, FL[0], FL[1], ZT]],
        'DIE_INSPECT': [[0, FL[0], FL[1], ZT], [1.3, IN[0], IN[1], ZT], [2.2, IN[0], IN[1], 60]],
        'ALIGN':   [[0, IN[0], IN[1], 60], [0.7, IN[0], IN[1], ZT], [2.3, *STAGE, ZT], [3.0, *STAGE, 140]],
        'BOND':    [[0, *STAGE, 140], [1.0, *STAGE, 140], [2.2, *STAGE, CT], [4.4, *STAGE, CT], [5.3, *STAGE, 120]],
        'IR_INSPECT': [[0, *STAGE, 120], [1.2, STAGE[0] - IRX, STAGE[1], 120], [3.0, STAGE[0] - IRX, STAGE[1], 120],
                       [4.2, *H]],
        'REJECT':  [[0, IN[0], IN[1], 60], [0.6, IN[0], IN[1], ZT], [1.6, RB[0], RB[1], ZT], [2.2, RB[0], RB[1], 40],
                    [2.6, RB[0], RB[1], 40], [3.4, RB[0], RB[1], ZT], [4.6, *H]],
    }
    S = STATIONS['stage']
    steps['REALIGN'] = [[0, S[0], S[1], 140], [2.8, S[0], S[1], 140]]
    steps['BOND_TRIP'] = [[0, S[0], S[1], 140], [1.0, S[0], S[1], 140], [2.2, S[0], S[1], S[2]], [3.2, S[0], S[1], S[2]],
                          [3.6, S[0], S[1], S[2] + 2], [5.0, S[0], S[1], S[2] + 2]]
    return steps
KEYS = _kf()

DUR = dict(PICK=5.0, DIE_INSPECT=4.0, ALIGN=5.8, BOND=5.8, IR_INSPECT=4.6, REJECT=5.0, REALIGN=2.8, BOND_TRIP=5.0)
STEP_NAMES = ['PICK', 'DIE_INSPECT', 'ALIGN', 'BOND', 'IR_INSPECT']
SWEEP = STEP_NAMES + ['REJECT']


def _e(a, b, t):
    y = min(1, max(0, (t - a) / (b - a))); return y * y * (3 - 2 * y)


def flip_angle(step, t):
    """Flipper angle (deg): 0 = pick pose over the carrier, 180 = hand-over pose (also its parking pose for the robot)."""
    return 180 * (_e(.6, 1.8, t) - _e(3.8, 4.8, t)) if step == 'PICK' else 0.0


def flip_rot(deg):
    a = np.radians(deg); c, s_ = np.cos(a), np.sin(a)
    return np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])


def tip(step, t):
    k = KEYS[step]
    if t <= k[0][0]: return np.array(k[0][1:], float)
    for i in range(1, len(k)):
        if t <= k[i][0]:
            e = _e(0, 1, (t - k[i - 1][0]) / (k[i][0] - k[i - 1][0]))
            return np.array(k[i - 1][1:]) * (1 - e) + np.array(k[i][1:]) * e
    return np.array(k[-1][1:], float)


def probe_in(step, t):
    return _e(3.0, 3.8, t) if step == 'ALIGN' else (1 - _e(0, 0.8, t) if step == 'BOND' else 0.0)


def poses(step, t):
    tp = tip(step, t)
    return dict(gantry=np.array([0, tp[1] - HOME[1], 0]), carriage=np.array([tp[0], tp[1] - HOME[1], 0]),
                head=tp - HOME, probe=np.array([(-58 - PRX) * probe_in(step, t), 0, 0]), flipper=flip_rot(flip_angle(step, t)))


if __name__ == '__main__':
    import os
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    ne, nedge = L.write_step(os.path.join(out, 'HB-EDU_v3_Cell.step'), 'HB-EDU_v3_Cell_Assembly',
                             'HB-EDU v3 automated hybrid bonding training cell - load port, prep module, bonder, oven, N2 tunnel robot')
    nt = L.write_stl(os.path.join(out, 'HB-EDU_v3_Cell.stl'), b'HB-EDU v3 automated hybrid bonding training cell (mm)')
    print(f'{len(PARTS)} bodies -> STEP ({ne} entities, every edge shared by exactly two faces), STL ({nt} triangles)')
    import hbedu_collision_check as cc
    print('bonder sweep (pick/flip, die inspection, align, bond, IR, reject):')
    cc.run('hbedu_v3_cad')
    import hbedu_robot_check as rc
    print('robot path sweep (every transfer of a lot, doors / pins / lids / flipper as the controller moves them):')
    rc.run('hbedu_v3_cad')
