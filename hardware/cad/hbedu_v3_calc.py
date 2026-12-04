"""HB-EDU v3 engineering calculations -> calc_results.json (bonder structure / motors / force + oven thermal loops,
alignment budget, transfer robot, N2 tunnel, cycle time and Q-time of one lot)."""
import numpy as np, json, math
import hbedu_v3_cad as V
import hbedu_robot_check as RC
rng = np.random.default_rng(7)
R = {}

# ---------------------------------------------------------------- 1. masses from the CAD part list
RHO = dict(alu=2.70, alud=2.70, piezo=2.70, steel=7.85, copper=8.9, black=3.0, blue=7.8, lens=2.5, irlens=2.5, irband=2.7,
           white=1.4, glass=2.2, ceramic=3.9, silicon=2.33, granite=2.7, plastic=1.2, rubber=1.2, panel=1.2, tray=1.3,
           green=1.2, yellow=1.2, red=1.2, violet=2.7, orange=1.2, heater=8.0, quartz=2.2, dark=1.4)
def vol(k, p):
    if k == 'box': return float(np.prod(p['size']))
    if k == 'cyl': return math.pi * p['r'] ** 2 * p['h']
    return math.pi * (p['ro'] ** 2 - p['ri'] ** 2) * p['h']
mass = {}
for a, n, k, p, m, g in V.PARTS:
    v = vol(k, p)
    if n == 'Gantry_Beam': v -= 4 * 105 * 40 * 25          # back-face pockets (drawing HB4-402)
    if n.startswith('Gantry_Pillar'): v -= 40 * 240 * 10    # side pocket (HB2-401)
    if not a.startswith(('02_', '03_', '04_', '05_', '06_')): continue                # bonder only (robot: section 9)
    mass[g] = mass.get(g, 0) + v * RHO[m] / 1e6           # kg
alw = 1.10   # guide blocks, fasteners, cables
m_head = (mass['head'] + 20 * 20 * 0.75 * 2.33e-6) * alw            # + one 20 mm die
m_car = mass['carriage'] * alw + m_head
m_gan = mass['gantry'] * alw + m_car
m_beam = 580 * 50 * 60 * 2.7e-6 - 4 * 105 * 40 * 25 * 2.7e-6
R['mass'] = dict(head=m_head, carriage_plus_head=m_car, gantry_total=m_gan, beam=m_beam)

# ---------------------------------------------------------------- 2. motor sizing (trapezoid 1/3-1/3-1/3)
g = 9.81; mu = 0.005; F_cable = 2.0
def axis(m, d_mm, t_s, n_motor, duty=0.3):
    d = d_mm / 1000; a = 4.5 * d / t_s ** 2; v = 1.5 * d / t_s
    Fa = m * a + mu * m * g + F_cable; Fc = mu * m * g + F_cable
    Frms = math.sqrt(duty * ((2 / 3) * Fa ** 2 + (1 / 3) * Fc ** 2) + (1 - duty) * 0.0 ** 2)
    return dict(mass=m, dist_mm=d_mm, time_s=t_s, acc=a, vmax=v, F_peak_per_motor=Fa / n_motor, F_rms_per_motor=Frms / n_motor,
                rec_cont=1.5 * Frms / n_motor, rec_peak=1.5 * Fa / n_motor)
R['Y'] = axis(m_gan, 190, 1.0, 2)     # stage row (y 60) <-> die supply row (y -130)
R['X'] = axis(m_car, 170, 1.0, 1)     # hand-over (x -30) <-> reject bin (x 140)
# Z: stepper + ball screw (lead 2 mm, eta 0.9)
mz = m_head; az = 1.0; lead = 0.002; eta = 0.9
Fz = mz * (g + az); Tz = Fz * lead / (2 * math.pi * eta)
R['Z'] = dict(mass=mz, force=Fz, torque_Nm=Tz, step_um=lead * 1e6 / (200 * 16))
# VCM
m_vcm_moving = sum(vol(k, p) * RHO[m] / 1e6 for a, n, k, p, m, g2 in V.PARTS
                   if n in ('BondHead_LoadCell_20N', 'BondHead_Gimbal', 'BondHead_Shank', 'BondHead_Die_Bowing_Chuck')) + 0.0003
Kf = 10.0; Rcoil = 3.0
R['VCM'] = dict(moving_mass=m_vcm_moving, gravity_N=m_vcm_moving * g, I_bond2N=(2 + m_vcm_moving * g) / Kf,
                I_peak20N=(20 + m_vcm_moving * g) / Kf, P_bond_W=((2 + m_vcm_moving * g) / Kf) ** 2 * Rcoil,
                P_peak_W=((20 + m_vcm_moving * g) / Kf) ** 2 * Rcoil)

# ---------------------------------------------------------------- 3. structure: beam + pillars
E = 69e9; L = 0.540
def I_rect(b, h): return b * h ** 3 / 12
# section 50 x 60 with back pocket (y depth 25 from back, z 10..50); bending under vertical load -> about horizontal axis
Iv = (I_rect(0.050, 0.060) - I_rect(0.025, 0.040))
# horizontal bending (Y accel): composite about vertical axis, numerically
ys = np.linspace(0, 0.05, 501); zs = np.linspace(0, 0.06, 601); Y, Z = np.meshgrid(ys, zs)
solid = ~((Y > 0.025) & (Z > 0.010) & (Z < 0.050)); dA = (ys[1] - ys[0]) * (zs[1] - zs[0])
yc = (Y[solid]).mean(); Ih = ((Y[solid] - yc) ** 2).sum() * dA
w_beam = m_beam * g / L
F_v = m_car * g
d_static = F_v * L ** 3 / (48 * E * Iv) + 5 * w_beam * L ** 4 / (384 * E * Iv)
slope_end = F_v * L ** 2 / (16 * E * Iv)
F_h = m_car * R['Y']['acc']
d_dyn = F_h * L ** 3 / (48 * E * Ih) + 5 * (m_beam * R['Y']['acc'] / L) * L ** 4 / (384 * E * Ih)
k_v = 48 * E * Iv / L ** 3; f_beam_v = math.sqrt(k_v / (m_car + 0.49 * m_beam)) / (2 * math.pi)
k_h = 48 * E * Ih / L ** 3; f_beam_h = math.sqrt(k_h / (m_car + 0.49 * m_beam)) / (2 * math.pi)
# pillar sway (Y direction): cantilever 0.288 m, section 40 (x) x 60 (y) minus side pocket -> bending about x-axis uses y-depth 60
Ip = I_rect(0.040, 0.060) - I_rect(0.010, 0.040)
k_p = 3 * E * Ip / 0.288 ** 3
m_top = m_beam + m_car
f_sway = math.sqrt(2 * k_p / m_top) / (2 * math.pi)
zeta = 0.02
t_settle = 4 / (zeta * 2 * math.pi * f_sway)
x_sway = F_h / (2 * k_p)
R['struct'] = dict(Iv_mm4=Iv * 1e12, Ih_mm4=Ih * 1e12, sag_um=d_static * 1e6, slope_urad=slope_end * 1e6,
                   abbe_um=slope_end * 0.200 * 1e6, dyn_um=d_dyn * 1e6, f_beam_v=f_beam_v, f_beam_h=f_beam_h,
                   f_sway=f_sway, sway_um=x_sway * 1e6, t_settle_s=t_settle)

# ---------------------------------------------------------------- 4. thermal: N2 batch anneal oven (tool C), 5 wafers per batch
Ta = 23.0; Th = 300.0
A_oven = 6 * 0.30 ** 2 * 0.7; k_ins = 0.04; t_ins = 0.05         # 300 mm inner chamber, mineral wool 50 mm (door 30 %)
Q_wall = k_ins * A_oven * (Th - Ta) / t_ins
Q_door = 0.3 * 6 * 0.30 ** 2 * 0.15 * (Th - Ta) / 0.03 * 0.1     # door seal / window leak, lumped
Q_n2 = 5 / 60000 * 1.16 * 1040 * (Th - Ta)                          # N2 purge 5 L/min heated to 300 C
Q_loss = Q_wall + Q_door + Q_n2
C_th = 8.0 * 500 + 1.2 * 900 + 5 * 0.0092                          # stainless liner 8 kg + Al cassette 1.2 kg + 5 wafers
ramp = 5 / 60.0
P_need = C_th * ramp + Q_loss
R_th = (Th - Ta) / Q_loss
HEATER = 1000.0
alpha_al = 23.6e-6
R['thermal'] = dict(Q_wall=Q_wall, Q_door=Q_door, Q_n2=Q_n2, Q_loss=Q_loss, C=C_th, P_ramp=P_need, heater_W=HEATER,
                    R_KperW=R_th, tau_min=R_th * C_th / 60, drift_um_per_K_100mm=alpha_al * 0.1 * 1e6,
                    note='anneal heat is no longer inside the bonder: the stage sees only room temperature')

# ---------------------------------------------------------------- 5. alignment error budget (Monte Carlo)
N = 200000
BUDGET = dict(detect=0.07, coreg=0.10, piezo=0.02, retract=0.08, thermal=0.03, vib=0.05, slip=0.10)
def mc(sys_shift, budget, th_sig=5e-6):
    def axis(extra=0.0):
        return sum(rng.normal(0, sg, N) for sg in budget.values()) + extra
    dx = axis(sys_shift); dy = axis(0.0); th = rng.normal(0, th_sig, N)
    ex = dx - th * 10e3; ey = dy + th * 10e3; r = np.hypot(ex, ey)
    return dict(sigma_x=float(ex.std()), three_sigma_x=float(3 * ex.std() + abs(ex.mean())), mean_x=float(ex.mean()),
                r_p997=float(np.quantile(r, 0.997)), within_05=float((r <= 0.5).mean() * 100))
improved = dict(BUDGET, coreg=0.05, slip=0.05, retract=0.05)
R['budget'] = dict(base=BUDGET, improved=improved)
R['align_nolearn'] = mc(0.30, BUDGET)
R['align_learn'] = mc(0.03, BUDGET)
R['align_improved'] = mc(0.03, improved, 3e-6)
# EWMA convergence over 30 bonds
alpha = 0.3; off = 0.0; series = []
for n in range(1, 31):
    noise = rng.normal(0, 0.12)
    ov = 0.30 - off + noise
    series.append(dict(bond=n, overlay=round(float(ov), 3)))
    off = off + alpha * ov            # EWMA of the measured systematic offset
R['ewma'] = series

# ---------------------------------------------------------------- 6. force loop simulation (controller 1 kHz, plant 10 us)
dt = 1e-3; sub = 100; h = dt / sub
m = m_vcm_moving + 0.02; kf = 2000.0; c = 6.0; kc = 5e5; cc = 40.0
surf = 200e-6; x = surf - 120e-6; v = 0.0; xs = x       # tool 120 um above the coupon after the fast approach
vz = 20e-6
Kp, Ki, Kd = 0.25, 25.0, 0.0
integ = 0.0; ff = 0.0; fprev = 0.0; mode = 'approach'; contact_t = None; u = 0.0
alpha_lp = math.exp(-2 * math.pi * 200 * dt); fnoise = 0.004
logF = []
for i in range(int(9.0 / dt)):
    t = i * dt
    Fc_true = max(0.0, kc * (x - surf) + cc * v) if x > surf else 0.0
    ff = alpha_lp * ff + (1 - alpha_lp) * (Fc_true + rng.normal(0, fnoise))
    if mode == 'approach':
        xs += vz * dt
        if ff > 0.05 and (ff - fprev) / dt > 2.0: mode = 'force'; contact_t = t; t0 = t
    else:
        fref = 2.0 * min(1.0, (t - t0) / 0.3)
        e = fref - ff; integ = min(max(integ + e * dt, -0.5), 0.5)
        u = Kp * e + Ki * integ
    fprev = ff
    for _ in range(sub):
        Fc = max(0.0, kc * (x - surf) + cc * v) if x > surf else 0.0
        a = (u + kf * (xs - x) - c * v - Fc) / m
        v += a * h; x += v * h
    if i % 10 == 0: logF.append((t, Fc_true))
Fr = np.array(logF); ct = contact_t
win = Fr[(Fr[:, 0] > ct + 1.0)]
outside = [tt for tt, f in logF if tt > ct and abs(f - 2.0) > 0.04]
R['force'] = dict(contact_t=ct, overshoot_pct=float((Fr[Fr[:, 0] > ct, 1].max() - 2.0) / 2.0 * 100),
                  mean_after=float(win[:, 1].mean()), std_after=float(win[:, 1].std()),
                  settle_s=float((max(outside) - ct) if outside else 0.0))
R['force_series'] = [dict(t=round(tt - ct, 2), F=round(f, 3)) for tt, f in logF if ct - 0.2 <= tt <= ct + 1.5][::4]

# ---------------------------------------------------------------- 7. anneal temperature loop (10 ms sampling)
dt2 = 0.05; HOLD_S = 120 * 60; t_tot = (Th - Ta) / ramp + HOLD_S + 40 * 60; Ns = int(t_tot / dt2)
T = Ta; Tm = Ta; tau_tc = 2.0; integ = 0.0
Kp2, Ki2 = 190.0, 0.3
logT = []; maxover = 0
for i in range(Ns):
    t = i * dt2
    if t < (Th - Ta) / ramp: Tref = Ta + ramp * t; dTref = ramp
    elif t < (Th - Ta) / ramp + HOLD_S: Tref = Th; dTref = 0
    else: Tref = max(Ta, Th - (t - (Th - Ta) / ramp - HOLD_S) * ramp * 0.6); dTref = -ramp * 0.6 if Tref > Ta else 0
    Tm += (T - Tm) * dt2 / tau_tc
    meas = Tm + rng.normal(0, 0.2)
    e = Tref - meas
    Pff = C_th * dTref + (Tref - Ta) / R_th
    P = Pff + Kp2 * e + Ki2 * integ
    if 0 < P < HEATER: integ += e * dt2
    P = min(max(P, 0.0), HEATER)
    T += (P - (T - Ta) / R_th) / C_th * dt2
    if Tref == Th: maxover = max(maxover, T - Th)
    if i % 1200 == 0: logT.append(dict(min=round(t / 60, 1), T=round(T, 1), ref=round(Tref, 1)))
R['temp'] = dict(overshoot_C=maxover, ramp_min=(Th - Ta) / ramp / 60, hold_min=HOLD_S / 60)
R['temp_series'] = logT

# ---------------------------------------------------------------- 9. transfer robot (track + lift + 4-stage telescopic arm)
rmass = {}
for a_, n, k, p, m, g2 in V.PARTS:
    if g2 in ('rx', 'rz', 'r1', 'r1b', 'r1c', 'r2'):
        rmass[g2] = rmass.get(g2, 0) + vol(k, p) * RHO[m] / 1e6
payload = math.pi * 50 ** 2 * V.WT * 2.33e-6 + 9 * 20 * 20 * V.TD * 2.33e-6 + 10 * 10 * V.TD * 2.33e-6
m_track = (sum(rmass.values()) + 1.5) * 1.15 + payload       # + linear motor forcer, cable carrier share
moves = {}
for sn, dn, piece in RC.ROUTES:
    st = RC.station(V, sn, (0, 0), (-24, -24))
    T, at, _ = RC.build_move(V, sn, dn, (st['x'], st['zs'] + V.BLADE_GAP.get(sn, RC.BLADE)), (0, 0), (-24, -24))
    moves[f'{sn}->{dn}'] = round(T, 2)
d_long = abs(V.RS['OVN'][0] - V.RS['LP'][0]) / 1000; t_long = .7 + d_long * 1000 / 650
a_tr = 4.5 * d_long / t_long ** 2; v_tr = 1.5 * d_long / t_long
F_tr = m_track * a_tr + 0.005 * m_track * g + 3.0
reach = (V.RS['STG'][1] + 24 - V.HAND_Y0) / 1000; t_ext = .4 + reach * 1000 / 700
a_blade = 4.5 * reach / t_ext ** 2                      # trapezoid 1/3-1/3-1/3 at robot speed 50 %
mu_dry = 0.5                                            # carrier back side on ceramic blade, vacuum lost (design case)
spd_limit = 50 * math.sqrt(mu_dry * g / a_blade)
R['robot'] = dict(mass_groups=rmass, payload_kg=payload, moving_mass_track=m_track, longest_move_mm=d_long * 1000, longest_move_s=t_long,
                  track_acc=a_tr, track_vmax=v_tr, track_F_peak=F_tr, blade_reach_mm=reach * 1000, blade_acc_50pct=a_blade,
                  blade_acc_100pct=a_blade * 4, slip_speed_limit_pct=spd_limit, move_times_s_50pct=moves,
                  note='no vacuum: a_blade must stay below mu*g = %.1f m/s2 -> speed limit %.0f %% (E18 above 80 %%)' % (mu_dry * g, spd_limit))
# ---------------------------------------------------------------- 10. N2 tunnel
Vt = (V.tx1 - V.tx0) * (V.TUN_Y1 - V.TUN_Y0) * (V.TUN_Z1 - V.BZ) * 1e-9          # m3
Q_purge = 30 / 60000                                                         # 30 L/min
tau = Vt / Q_purge / 60
t_100ppm = tau * math.log(0.209 / 100e-6)
dP = 1.0; v_out = math.sqrt(2 * dP / 1.16)
A_slit = 0.150 * 0.065
n_open = 2 * (len(['LP->SRD', 'SRD->PL', 'PL->SRD', 'SRD->GO', 'GO->IND']) + 1)    # each move opens two doors (A and B side)
n2_per_open = v_out * A_slit * 3.0 * 1000                                     # L, door open about 3 s
R['tunnel'] = dict(volume_L=Vt * 1000, purge_Lpm=30, tau_min=tau, start_to_100ppm_min=t_100ppm, overpressure_Pa=dP,
                   outflow_mps=v_out, slit_area_m2=A_slit, n2_per_door_opening_L=n2_per_open, door_openings_per_lot=n_open,
                   n2_per_lot_L=n2_per_open * n_open + 30 * 60,
                   note='tunnel kept 1 Pa above the modules: air never flows in through an open slit, N2 flows out')

# ---------------------------------------------------------------- 8. cycle time and Q-time (one carrier = 9 dies = one target wafer)
prep = [('R LP → SRD', moves['LP->SRD']), ('A 사전 세정 (덮개 닫힘, DI 린스·스핀 건조)', 180), ('R SRD → 플라즈마', moves['SRD->PL']),
        ('A 진공 배기', 180), ('A 플라즈마 활성화 (N2/O2, RF)', 60), ('A 벤트', 60), ('R 플라즈마 → SRD', moves['PL->SRD']),
        ('A 수화 (SRD DI 린스·스핀 건조)', 180), ('R SRD → 쿠폰 측정대', moves['SRD->GO']), ('A 모니터 쿠폰 접촉각', 120)]
die = [('인덱서 이동 + 베르누이 플립', 2), ('수취 위치 이동·뒷면 진공', 2.5), ('다이 면 다크필드 검사', 4.5),
       ('스테이지로 이송·정렬 높이', 2), ('듀얼 비전 정렬 (평균 3회 반복)', 5.5), ('접합 (접근·본드 웨이브·유지)', 9),
       ('IR 오버레이 검사·복귀', 7)]                 # matches the digital twin (software/hbedu/twin.py): about 32 s
transfer_s = moves['GO->IND']; load_s = 20; unload_s = moves['STG->OVN']
die_s = sum(s for _, s in die); n_die = 9
bond_carrier_s = load_s + n_die * die_s + unload_s
# Q-time runs from the end of plasma activation to the bond of the LAST die of that carrier.
# The coupon reading is a release gate, so it is in series: vent + hydrate + coupon + transfer + load + dies.
q_pre = 60 + moves['PL->SRD'] + 180 + moves['SRD->GO'] + 120 + transfer_s + load_s
q_first = q_pre + die_s
q_last = q_pre + n_die * die_s
oven = [('장입·N2 퍼지', 20 * 60), ('승온 5 °C/min', int((Th - Ta) / ramp)), ('300 °C 유지', HOLD_S), ('N2 냉각 (80 °C까지)', 60 * 60)]
oven_s = sum(s for _, s in oven)
R['cycle'] = dict(prep_items=prep, prep_s=sum(s for _, s in prep), die_items=die, die_s=die_s, n_die=n_die,
                  bond_carrier_s=bond_carrier_s, transfer_s=transfer_s, q_first_s=q_first, q_last_s=q_last, q_limit_s=3600,
                  oven_items=oven, oven_batch_s=oven_s, oven_wafers=5,
                  per_wafer_s=dict(prep=sum(s for _, s in prep), bond=bond_carrier_s, oven=oven_s / 5),
                  bottleneck='oven' if oven_s / 5 > max(bond_carrier_s, sum(s for _, s in prep)) else 'bonder',
                  in_bonder_anneal_s=oven_s)   # what one wafer would cost the bonder if it annealed inside (v2, v3 stage 1)
json.dump(R, open('calc_results.json', 'w'), ensure_ascii=False, indent=1, default=float)
for k, v in R.items():
    if k.endswith('series') or k == 'ewma': print(k, len(v), v[:3]); continue
    print(k, json.dumps(v, ensure_ascii=False, default=float)[:400])
