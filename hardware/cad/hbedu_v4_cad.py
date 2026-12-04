# -*- coding: utf-8 -*-
"""HB-EDU v4 concept CAD generator: a three-tool hybrid-bonding training CELL (mm, Z up, front = -Y).
Run: python hbedu_v4_cad.py <output folder>  ->  AP214 STEP assembly, binary STL, collision sweep.

Why v4 (Issue #22): production D2W hybrid bonding never activates and anneals inside the die bonder. Dies are
singulated, re-populated face-up on a cleaning carrier, cleaned / plasma-activated / hydrated together in a separate
die-prep tool, bonded one by one on a flip-chip bonder, and the bonded wafers are annealed in batches in a furnace.
v4 copies that split on a bench scale:

  A  die-prep station (x = -900): spin-rinse-dryer for the carrier, desktop RF (vacuum) plasma chamber,
     benchtop goniometer for the monitor coupon, N2 transfer pod.          -> one batch per carrier (9 dies)
  B  flip-chip bonder (x = 0): carrier indexer + Bernoulli (non-contact) flipper, die face inspection camera,
     dual-vision alignment, VCM bond head, IR overlay camera, mini-environment FFU.   -> one die at a time
  C  N2 batch anneal oven (x = +800): 5-slot wafer cassette, 300 C.          -> one batch per 5 wafers

The bonder head never touches the activated face: the flipper holds it on an air film (edge pins only) and turns it
face-down; the head then takes the die by its BACK side. Each part: (module, name, kind, params, material, group)."""
import numpy as np
import cadlib as L
from cadlib import box, cyl, tube, rotz, MAT, PARTS

L.reset()
TD = 0.75                       # die thickness
DIE = 20.0                      # 20 x 20 mm test die
PITCH = 24.0                    # 3 x 3 dies on a 100 mm carrier / target wafer
SITES = [(dx, dy) for dy in (-PITCH, 0, PITCH) for dx in (-PITCH, 0, PITCH)]
BENCH_Z = -80.0                 # lab bench top (all three tools stand on it)

# ================================================================= B  flip-chip bonder (origin = centre of its granite)
HOME = np.array([0.0, 60.0, 180.0])   # bond-head tip (die-bottom level) at home, above the bond stage
YOFF = -86.5
YG0 = HOME[1] - YOFF            # gantry beam centre y at home (146.5)
ZT = 180.0                      # travel height of the tip
W_HALF, D_HALF = 320.0, 260.0   # granite 640 x 520
POST_X, POST_Y = 300.0, 240.0
RAIL_X = 270.0                  # Y guides / pillars -> beam span 540 mm
STAGE = np.array([0.0, 60.0]); WT_WAFER = 0.525; WAFER_TOP = 56.0 + WT_WAFER
CAR = np.array([-150.0, -130.0])          # carrier indexer: the die to pick sits here (pick point)
CAR_TOP = 34.0                             # carrier chuck top -> carrier wafer 34 .. 34.525, dies to 35.275
DIE_TOP_ON_CARRIER = CAR_TOP + WT_WAFER + TD
FLIP_PIVOT = np.array([-90.0, -130.0, 46.0])    # flipper turns about +Y here: outside the carrier (r 52), so the
                                                 # flipped arm never hangs over the remaining dies
PAD_GAP = 0.3                              # Bernoulli air film
FLIP = np.array([2 * FLIP_PIVOT[0] - CAR[0], CAR[1]])        # hand-over point (-30, -130)
FLIP_TIP_Z = 2 * FLIP_PIVOT[2] - DIE_TOP_ON_CARRIER          # die face (bottom) after the flip: 56.725
INSP = np.array([40.0, -130.0])            # up-looking dark-field die-face camera
REJECT = np.array([140.0, -130.0])         # reject bin
STATIONS = dict(carrier=(*CAR, DIE_TOP_ON_CARRIER), handover=(*FLIP, FLIP_TIP_Z), inspect=(*INSP, 60.0),
                stage=(*STAGE, WAFER_TOP), reject=(*REJECT, 40.0))
IRX = -80.0                    # IR camera 80 mm left of the head on the X carriage
PRX = -170.0                   # vision probe body x at home (retracted); inserted = -58

# ================================================================= cell layout
AX, CX = -900.0, 800.0         # prep station / oven centres
GONIO = np.array([AX + 410.0, -110.0])   # benchtop goniometer on the bench, just outside the prep hood
HMI_C = np.array([365.0, -252.0, 180.0]); HMI_ROT = 25.0

A1, A2, A3, A4, A5, A6, A7, A8, A9, A10 = ('01_Bench_Bonder_Base', '02_Bonder_Mini_Environment', '03_Die_Supply_Flipper',
                                           '04_Gantry_BondHead', '05_Align_Stage', '06_Die_and_IR_Inspection', '07_HMI',
                                           '08_Die_Prep_Station', '09_Anneal_Oven', '10_Transfer_Pods')

# ---------------------------------------------------------------- 01 lab bench + bonder base
box(A1, 'Lab_Bench_Top_2700x620', (2700, 620, 30), (-50, 0, BENCH_Z - 15), 'white')
for i, x in enumerate((-1350, -450, 450, 1250)):
    for s in (-1, 1):
        box(A1, f'Lab_Bench_Leg_{i+1}{"F" if s < 0 else "B"}', (40, 40, 700), (x, 270 * s, BENCH_Z - 380), 'alud')
box(A1, 'Granite_Base_640x520x50', (2 * W_HALF, 2 * D_HALF, 50), (0, 0, -25), 'granite')
for i, (x, y) in enumerate([(-270, -210), (270, -210), (-270, 210), (270, 210)]):
    cyl(A1, f'Isolator_{i+1}', 25, 30, (x, y, BENCH_Z), 'rubber')
for i, (x, y) in enumerate([(-POST_X, -POST_Y), (POST_X, -POST_Y), (-POST_X, POST_Y), (POST_X, POST_Y)]):
    box(A1, f'Profile_Post_{i+1}_20x20', (20, 20, 460), (x, y, 230), 'alu')
for z, tag in [(450, 'Top'), (10, 'Bottom')]:
    box(A1, f'Profile_{tag}_Front', (2 * POST_X + 20, 20, 20), (0, -POST_Y, z), 'alu')
    box(A1, f'Profile_{tag}_Back', (2 * POST_X + 20, 20, 20), (0, POST_Y, z), 'alu')
    box(A1, f'Profile_{tag}_Left', (20, 2 * POST_Y + 20, 20), (-POST_X, 0, z), 'alu')
    box(A1, f'Profile_{tag}_Right', (20, 2 * POST_Y + 20, 20), (POST_X, 0, z), 'alu')

# ---------------------------------------------------------------- 02 mini-environment (ISO 5 class, FFU down-flow)
box(A2, 'PC_Panel_Back_t4', (2 * POST_X - 20, 4, 420), (0, POST_Y, 230), 'panel')
box(A2, 'PC_Panel_Left_t4', (4, 2 * POST_Y - 20, 420), (-POST_X, 0, 230), 'panel')
box(A2, 'PC_Panel_Right_t4', (4, 2 * POST_Y - 20, 420), (POST_X, 0, 230), 'panel')
box(A2, 'PC_Door_Front_t4', (2 * POST_X - 20, 4, 420), (0, -POST_Y, 230), 'panel', 'door')
box(A2, 'Door_Handle', (6, 5, 80), (250, -POST_Y - 5, 230), 'alu', 'door')
box(A2, 'Carrier_Load_Hatch_Frame', (130, 6, 40), (CAR[0], -POST_Y - 1, 40), 'alud', 'door')
box(A2, 'HEPA_FFU_Housing', (2 * W_HALF, 2 * D_HALF, 50), (0, 0, 485), 'white')
box(A2, 'FFU_Fan_Motor', (220, 160, 40), (0, 0, 530), 'white')
box(A2, 'Ionizer_Bar', (560, 12, 10), (0, -215, 430), 'black')
cyl(A2, 'Signal_Tower_Pole', 6, 20, (280, -215, 510), 'alu')
cyl(A2, 'Signal_Tower_Green', 9, 15, (280, -215, 530), 'green')
cyl(A2, 'Signal_Tower_Yellow', 9, 15, (280, -215, 545), 'yellow')
cyl(A2, 'Signal_Tower_Red', 9, 15, (280, -215, 560), 'red')

# ---------------------------------------------------------------- 03 die supply: carrier indexer + Bernoulli flipper
cx, cy = CAR
box(A3, 'Indexer_Base', (170, 170, 10), (cx, cy, 5), 'alud')
box(A3, 'Indexer_XY_Table', (150, 150, 12), (cx, cy, 16), 'alu', 'carrier')
cyl(A3, 'Carrier_Vacuum_Chuck', 52, 12, (cx, cy, 22), 'ceramic', 'carrier')
cyl(A3, 'Die_Carrier_Wafer_100mm', 50, WT_WAFER, (cx, cy, CAR_TOP), 'silicon', 'carrier')
LEFT_ON_CARRIER = [(0, 0), (PITCH, 0), (-PITCH, PITCH), (0, PITCH), (PITCH, PITCH)]   # 4 already bonded
for i, (dx, dy) in enumerate(LEFT_ON_CARRIER):
    grp = 'die' if (dx, dy) == (0, 0) else 'carrier'
    name = 'Test_Die_20x20_FaceUp_Active' if grp == 'die' else f'Carrier_Die_{i}'
    box(A3, name, (DIE, DIE, TD), (cx + dx, cy + dy, CAR_TOP + WT_WAFER + TD / 2), 'violet' if grp == 'die' else 'silicon', grp)
px_, py_, pz_ = FLIP_PIVOT
box(A3, 'Flipper_Post', (20, 20, 30), (px_, -225, 15), 'alud')
box(A3, 'Flipper_Rotary_Actuator', (30, 30, 30), (px_, -212, pz_), 'black')
cyl(A3, 'Flipper_Shaft', 5, 61, (px_, -197, pz_), 'steel', axis=(0, 1, 0))
# flipper drawn in its PICK pose (pad face-down over the carrier die); it turns 180 deg about the shaft
pad_bot = DIE_TOP_ON_CARRIER + PAD_GAP
cyl(A3, 'Bernoulli_Pad', 12, 4, (cx, cy, pad_bot), 'steel', 'flipper')
for k, (ex, ey) in enumerate([(-11.5, 0), (11.5, 0), (0, -11.5), (0, 11.5)]):
    cyl(A3, f'Bernoulli_Edge_Pin_{k+1}', 1.0, 1.2, (cx + ex, cy + ey, pad_bot - 0.9), 'black', 'flipper')   # edge contact only
box(A3, 'Bernoulli_Pad_Holder', (26, 26, 4), (cx, cy, pad_bot + 6), 'alud', 'flipper')
box(A3, 'Flipper_Arm', (64, 12, 6), (cx + 30, cy, pad_bot + 11), 'alu', 'flipper')
cyl(A3, 'Flipper_Hub', 8, 16, (px_, cy - 8, pz_), 'alud', 'flipper', axis=(0, 1, 0))
box(A3, 'Reject_Bin', (50, 50, 30), (REJECT[0], REJECT[1], 15), 'tray')

# ---------------------------------------------------------------- 04 moving gantry + bond head
for s in (-1, 1):
    side = 'L' if s < 0 else 'R'
    box(A4, f'Y_Linear_Guide_{side}', (15, 440, 10), (RAIL_X * s, 0, 5), 'steel')
    box(A4, f'Y_Linear_Motor_Track_{side}', (10, 420, 14), ((RAIL_X - 22) * s, 0, 7), 'black')
    box(A4, f'Gantry_Carriage_{side}', (30, 50, 12), (RAIL_X * s, YG0, 16), 'alud', 'gantry')
    box(A4, f'Gantry_Pillar_{side}', (40, 60, 288), (RAIL_X * s, YG0, 166), 'alu', 'gantry')
box(A4, 'Gantry_Beam', (580, 50, 60), (0, YG0, 340), 'alu', 'gantry')   # pillar centres 540 apart
box(A4, 'X_Linear_Guide', (540, 6, 12), (0, YG0 - 28, 352), 'steel', 'gantry')
box(A4, 'X_Linear_Motor_Track', (520, 6, 16), (0, YG0 - 28, 328), 'black', 'gantry')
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
box(A4, 'BondHead_Backside_Vacuum_Collet', (18, 18, 6), (0, hy, z0 + TD + 3), 'black', 'head')
box(A4, 'Cable_Chain_Y', (40, 300, 15), (-200, 30, 427.5), 'black')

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
cyl(A5, 'Vacuum_Chuck_Ceramic', 47, 7, (sx, sy, 49), 'ceramic', 'fine')
box(A5, 'Probe_Column', (22, 26, 146), (-200, sy + 40, 73), 'alu')
box(A5, 'Probe_Rail_Arm', (12, 40, 7), (-200, sy + 20, 132.5), 'alu')
box(A5, 'Probe_Rail', (132, 10, 7), (-174, sy, 132.5), 'steel')
box(A5, 'Probe_Hanger', (12, 12, 10), (PRX - 60, sy, 124), 'alud', 'probe')
box(A5, 'Probe_Body', (138, 22, 14), (PRX, sy, 112), 'white', 'probe')
box(A5, 'Probe_Optics', (31, 26, 17), (PRX + 58, sy, 112), 'black', 'probe')
cyl(A5, 'Probe_Lens_Up', 6, 7, (PRX + 58, sy, 120.5), 'lens', 'probe')
cyl(A5, 'Probe_Lens_Down', 6, 7, (PRX + 58, sy, 103.5), 'lens', 'probe', axis=(0, 0, -1))
cyl(A5, 'Target_Wafer_100mm', 50, WT_WAFER, (sx, sy, 56), 'silicon', 'wafer')
for i, (dx, dy) in enumerate(SITES[:4], 1):            # sites already bonded on this wafer
    box(A5, f'Bonded_Die_{i}', (DIE, DIE, TD), (sx + dx, sy + dy, WAFER_TOP + TD / 2), 'silicon', 'wafer')

# ---------------------------------------------------------------- 06 die-face inspection (up-looking dark-field) + IR overlay camera
ix, iy = INSP
box(A6, 'DarkField_Base', (60, 50, 8), (ix, iy, 4), 'alud')
box(A6, 'DarkField_UpCamera', (24, 24, 30), (ix, iy, 23), 'black')
cyl(A6, 'DarkField_UpLens', 8, 10, (ix, iy, 38), 'lens')
for s in (-1, 1):
    box(A6, f'DarkField_Laser_Post_{"L" if s < 0 else "R"}', (6, 6, 52), (ix + 32 * s, iy, 30), 'alu')
    box(A6, f'DarkField_Laser_{"L" if s < 0 else "R"}', (20, 8, 8), (ix + 28 * s, iy, 57), 'black')
box(A6, 'IR_Camera_Arm_X', (40, 10, 12), (-67, hy + 50.5, 290), 'alu', 'carriage')
box(A6, 'IR_Camera_Arm_Y', (12, 50, 12), (IRX, hy + 25, 290), 'alu', 'carriage')
box(A6, 'IR_Camera_Body', (30, 30, 45), (IRX, hy, 262.5), 'black', 'carriage')
box(A6, 'IR_Camera_Band', (31, 31, 5), (IRX, hy, 275), 'irband', 'carriage')
cyl(A6, 'IR_Lens', 9, 20, (IRX, hy, 220), 'black', 'carriage')
cyl(A6, 'IR_Window_1300nm', 8, 2, (IRX, hy, 218), 'irlens', 'carriage')

# ---------------------------------------------------------------- 07 HMI (bonder front-right) + cell controller screen
box(A7, 'HMI_Arm', (55, 5, 5), (327, -237, 180), 'alu')
box(A7, 'HMI_Touch_Panel_7in', (105, 8, 69), tuple(HMI_C), 'black', R=rotz(HMI_ROT))

# ---------------------------------------------------------------- 08 A: die-prep station (on the bench, left)
B = BENCH_Z
box(A8, 'Prep_Base_Plate', (620, 440, 12), (AX, 0, B + 6), 'alud')
for i, (x, y) in enumerate([(-300, -210), (300, -210), (-300, 210), (300, 210)]):
    box(A8, f'Prep_Hood_Post_{i+1}', (20, 20, 420), (AX + x, y, B + 222), 'alu')
box(A8, 'Prep_Hood_Back_Panel', (580, 4, 400), (AX, 210, B + 222), 'panel')
box(A8, 'Prep_Hood_Top_Exhaust_Plenum', (620, 440, 40), (AX, 0, B + 452), 'white')
cyl(A8, 'Prep_Exhaust_Duct', 45, 200, (AX - 150, 120, B + 472), 'steel')
# spin-rinse-dryer for the 100 mm carrier (DI pre-clean and post-plasma hydration, N2 spin dry)
sxa, sya = AX - 170, -20
cyl(A8, 'SRD_Motor', 40, 50, (sxa, sya, B + 12), 'black')
tube(A8, 'SRD_Bowl', 90, 84, 70, (sxa, sya, B + 12), 'plastic')
cyl(A8, 'SRD_Spin_Chuck', 48, 8, (sxa, sya, B + 62), 'ceramic')
cyl(A8, 'Carrier_Next_Lot_100mm', 50, WT_WAFER, (sxa, sya, B + 70), 'silicon')
for i, (dx, dy) in enumerate(SITES):
    box(A8, f'Next_Lot_Die_{i+1}', (DIE, DIE, TD), (sxa + dx, sya + dy, B + 70 + WT_WAFER + TD / 2), 'silicon')
box(A8, 'SRD_DI_Nozzle_Arm', (90, 10, 10), (sxa + 50, sya - 60, B + 110), 'steel')
cyl(A8, 'SRD_DI_Nozzle', 3, 14, (sxa + 6, sya - 60, B + 96), 'steel')
box(A8, 'SRD_N2_Nozzle_Arm', (90, 10, 10), (sxa - 50, sya + 60, B + 110), 'steel')
box(A8, 'SRD_Arm_Column_L', (12, 12, 110), (sxa + 95, sya - 60, B + 67), 'alu')
box(A8, 'SRD_Arm_Column_R', (12, 12, 110), (sxa - 95, sya + 60, B + 67), 'alu')
# desktop RF plasma chamber (vacuum, N2/O2), batch: one carrier + one monitor coupon per run
pxa, pya = AX + 60, 20
box(A8, 'Plasma_Chamber_Body', (240, 240, 190), (pxa, pya, B + 107), 'white')
box(A8, 'Plasma_Chamber_Door', (160, 6, 120), (pxa, pya - 123, B + 107), 'alud')
cyl(A8, 'Plasma_Chamber_Viewport', 35, 4, (pxa, pya - 126, B + 112), 'glass', axis=(0, -1, 0))
box(A8, 'Plasma_RF_Controller', (240, 60, 40), (pxa, pya - 90, B + 222), 'black')
box(A8, 'Plasma_Vacuum_Pump', (160, 120, 120), (pxa + 40, 330 - 60, B + 60), 'alud')
cyl(A8, 'Plasma_Vacuum_Line', 12, 120, (pxa + 40, pya + 120, B + 140), 'steel', axis=(0, 1, 0))
box(A8, 'Plasma_Gas_MFC_N2_O2', (80, 60, 90), (pxa - 110, 150, B + 57), 'alud')
# benchtop goniometer (monitor coupon contact angle)
gx, gy = GONIO
box(A8, 'Goniometer_Base', (190, 120, 10), (gx, gy, B + 17), 'alud')
box(A8, 'Goniometer_Stage', (50, 50, 12), (gx, gy, B + 28), 'alu')
box(A8, 'Goniometer_Dispenser', (16, 16, 50), (gx, gy, B + 77), 'alu')
cyl(A8, 'Goniometer_Needle', 1.0, 10, (gx, gy, B + 42), 'steel')
box(A8, 'Goniometer_Column', (12, 12, 90), (gx, gy + 40, B + 67), 'alu')
box(A8, 'Goniometer_Backlight', (6, 40, 40), (gx - 70, gy, B + 42), 'white')
box(A8, 'Goniometer_Camera', (30, 26, 26), (gx + 72, gy, B + 42), 'black')
cyl(A8, 'Goniometer_Lens', 7, 16, (gx + 57, gy, B + 42), 'lens', axis=(-1, 0, 0))
box(A8, 'Monitor_Coupon_20x20', (DIE, DIE, TD), (gx, gy, B + 34 + TD / 2), 'violet', 'coupon')
box(A8, 'Prep_HMI_Panel', (105, 8, 69), (AX - 230, -232, B + 160), 'black', R=rotz(15))

# ---------------------------------------------------------------- 09 C: N2 batch anneal oven (on the bench, right)
ox_, oy_ = CX, 20
box(A9, 'Oven_Body', (380, 360, 330), (ox_, oy_, B + 165), 'white')
box(A9, 'Oven_Door', (260, 8, 230), (ox_ - 40, oy_ - 184, B + 160), 'alud', 'ovendoor')
box(A9, 'Oven_Door_Window', (140, 4, 110), (ox_ - 40, oy_ - 190, B + 170), 'glass', 'ovendoor')
box(A9, 'Oven_Door_Handle', (10, 10, 120), (ox_ + 75, oy_ - 194, B + 160), 'alu', 'ovendoor')
box(A9, 'Oven_Control_Panel', (80, 6, 230), (ox_ + 140, oy_ - 182, B + 160), 'black')
box(A9, 'Oven_N2_Flowmeter', (24, 20, 80), (ox_ + 140, oy_ - 190, B + 260), 'glass')
cyl(A9, 'Oven_Exhaust', 25, 80, (ox_ + 100, oy_ + 100, B + 330), 'steel')
box(A9, 'Oven_Wafer_Cassette_5slot', (120, 120, 90), (ox_ - 40, oy_, B + 95), 'tray')
for k in range(5):
    cyl(A9, f'Oven_Wafer_{k+1}', 50, WT_WAFER, (ox_ - 40, oy_, B + 60 + 15 * k), 'silicon')
box(A9, 'Oven_Cooling_Shelf', (160, 160, 8), (ox_ - 290, -60, B + 4), 'alud')

# ---------------------------------------------------------------- 10 transfer pods (N2-purged, carried by the operator)
def pod(name, x, y, grp):
    box(A10, f'{name}_Body', (140, 140, 36), (x, y, B + 18), 'alud', grp)
    box(A10, f'{name}_Lid', (144, 144, 6), (x, y, B + 39), 'glass', grp)
    cyl(A10, f'{name}_N2_Valve', 5, 10, (x + 60, y - 60, B + 42), 'steel', grp)
pod('Carrier_N2_Pod', AX + 230, 120, 'pod')          # leaves the prep station with the activated carrier
pod('Wafer_N2_Pod', CX - 290, 110, 'wpod')           # takes the bonded wafer to the oven

# ================================================================= bonder motion keyframes (tip = die-bottom point, [t, x, y, z])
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
    dur = dict(PICK=5.0, DIE_INSPECT=4.0, ALIGN=5.8, BOND=5.8, IR_INSPECT=4.6, REJECT=5.0)
    return steps, dur
KEYS, DUR = _kf()
STEP_NAMES = ['PICK', 'DIE_INSPECT', 'ALIGN', 'BOND', 'IR_INSPECT']       # per die on the bonder
SWEEP = STEP_NAMES + ['REJECT']

def flip_angle(step, t):
    """Flipper angle in degrees (0 = pick pose over the carrier, 180 = hand-over pose) during the bonder steps."""
    e = lambda a, b: (lambda y: y * y * (3 - 2 * y))(min(1, max(0, (t - a) / (b - a))))
    if step == 'PICK':
        return 180 * (e(0.6, 1.8) - e(3.8, 4.8))
    return 0.0

def flip_rot(deg):
    """Rotation (about +Y through FLIP_PIVOT) used by the flipper; positive angles swing the pad up and over."""
    a = np.radians(deg); c, s_ = np.cos(a), np.sin(a)
    return np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])

def tip(step, t):
    k = KEYS[step]
    ease = lambda y: y * y * (3 - 2 * y)
    if t <= k[0][0]: return np.array(k[0][1:], float)
    for i in range(1, len(k)):
        if t <= k[i][0]:
            e = ease((t - k[i - 1][0]) / (k[i][0] - k[i - 1][0]))
            return np.array(k[i - 1][1:]) * (1 - e) + np.array(k[i][1:]) * e
    return np.array(k[-1][1:], float)

def poses(step, t):
    """Pose of every moving group at time t of a bonder step: translations (mm) and the flipper rotation."""
    tp = tip(step, t)
    return dict(gantry=np.array([0, tp[1] - HOME[1], 0]), carriage=np.array([tp[0], tp[1] - HOME[1], 0]),
                head=tp - HOME, probe=np.array([(-58 - PRX) * probe_in(step, t), 0, 0]),
                flipper=flip_rot(flip_angle(step, t)))

def probe_in(step, t):
    e = lambda a, b: (lambda y: y * y * (3 - 2 * y))(min(1, max(0, (t - a) / (b - a))))
    return e(3.0, 3.8) if step == 'ALIGN' else (1 - e(0, 0.8) if step == 'BOND' else 0.0)


if __name__ == '__main__':
    import sys, os
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    ne, nedge = L.write_step(os.path.join(out, 'HB-EDU_v4_Cell.step'), 'HB-EDU_v4_Cell_Assembly',
                             'HB-EDU v4 educational hybrid bonding cell - prep station, flip-chip bonder, batch oven')
    nt = L.write_stl(os.path.join(out, 'HB-EDU_v4_Cell.stl'), b'HB-EDU v4 hybrid bonding training cell (mm)')
    print(f'{len(PARTS)} bodies -> STEP ({ne} entities, every edge shared by exactly two faces), STL ({nt} triangles)')
    import hbedu_collision_check as cc
    print('collision sweep over the bonder die cycle (pick/flip, die inspection, align, bond, IR, reject path):')
    cc.run('hbedu_v4_cad')
