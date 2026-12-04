"""Real-time loops of HB-EDU (v4 cell: bonder force loop, oven thermal loop), written as simulators that use the same equations as firmware/src.

* force loop   : VCM bond force, 1 kHz PI + gravity feed-forward, plant integrated at 10 us
* anneal loop  : hot-plate temperature, 10 ms PID with ramp feed-forward, 200 W heater
* align loop   : gantry coarse + piezo fine with EWMA learning of the systematic offset
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

G = 9.81


# ------------------------------------------------------------------ force
@dataclass
class ForceGains:
    kp: float = 0.25          # N(coil force) per N(error)
    ki: float = 25.0
    i_clamp: float = 0.5
    contact_N: float = 0.05   # contact detect threshold
    contact_dFdt: float = 2.0  # N/s


@dataclass
class ForceResult:
    t: np.ndarray
    F: np.ndarray
    contact_t: float
    overshoot_pct: float
    settle_s: float
    std_N: float
    tripped: bool = False


def simulate_force(F_ref=2.0, ramp_s=0.3, t_end=4.5, gap_um=30.0, gains: ForceGains | None = None, seed=7,
                   disturbance_N=0.0, disturbance_t=None, trip_N=20.0) -> ForceResult:
    """Approach the last gap_um at 20 um/s, detect contact, switch to force control.

    If the filtered force exceeds trip_N the loop trips: coil current 0 and the Z axis retracts at 2 mm/s
    (same reaction as firmware/src/force_loop.c). Returns the true contact force.
    """
    g = gains or ForceGains()
    rng = np.random.default_rng(seed)
    dt, sub = 1e-3, 100
    h = dt / sub
    m, kf, c, kc, cc = 0.101, 2000.0, 6.0, 5e5, 40.0
    surf = 200e-6
    x = surf - gap_um * 1e-6
    xs, v, vz = x, 0.0, 20e-6
    integ = u = ff = fprev = 0.0
    a_lp = math.exp(-2 * math.pi * 200 * dt)
    mode, t0 = "approach", None
    ts, Fs = [], []
    tripped = False
    for i in range(int(t_end / dt)):
        t = i * dt
        Fc_true = max(0.0, kc * (x - surf) + cc * v) if x > surf else 0.0
        ff = a_lp * ff + (1 - a_lp) * (Fc_true + rng.normal(0, 0.004))
        if ff > trip_N:
            tripped = True
        if tripped:
            u = 0.0
            xs -= 2e-3 * dt                     # Z stepper retract
        if mode == "approach":
            xs += vz * dt
            if ff > g.contact_N and (ff - fprev) / dt > g.contact_dFdt:
                mode, t0 = "force", t
        elif not tripped:
            fref = F_ref * min(1.0, (t - t0) / ramp_s)
            e = fref - ff
            integ = min(max(integ + e * dt, -g.i_clamp), g.i_clamp)
            u = g.kp * e + g.ki * integ
        fprev = ff
        # disturbance = runaway coil current (e.g. DAC/driver fault); the trip removes it with the coil current
        dist = disturbance_N if (disturbance_t is not None and t >= disturbance_t and not tripped) else 0.0
        for _ in range(sub):
            Fc = max(0.0, kc * (x - surf) + cc * v) if x > surf else 0.0
            a = (u + dist + kf * (xs - x) - c * v - Fc) / m
            v += a * h
            x += v * h
        ts.append(t)
        Fs.append(Fc_true)
    t_arr, F_arr = np.array(ts), np.array(Fs)
    ct = t0 if t0 is not None else float("nan")
    after = F_arr[t_arr > ct] if t0 is not None else F_arr
    over = (after.max() - F_ref) / F_ref * 100 if len(after) else 0.0
    outside = t_arr[(t_arr > ct) & (np.abs(F_arr - F_ref) > 0.02 * F_ref)] if t0 is not None else []
    settle = float(outside.max() - ct) if len(outside) else 0.0
    tail = F_arr[t_arr > ct + 1.0] if t0 is not None else F_arr
    return ForceResult(t_arr - (ct if t0 is not None else 0), F_arr, ct, float(over), settle,
                       float(tail.std()) if len(tail) else float("nan"), tripped)


# ------------------------------------------------------------------ anneal temperature
@dataclass
class ThermalPlant:
    C: float = 5080.0          # J/K   v4 batch oven: stainless liner 8 kg + Al cassette + 5 wafers (hbedu_v4_calc.py)
    R: float = 2.066           # K/W   to ambient: 134 W at 300 C (walls, door, 5 L/min N2 purge)
    Ta: float = 23.0
    P_max: float = 1000.0
    tau_tc: float = 2.0        # thermocouple lag


@dataclass
class AnnealResult:
    t_min: np.ndarray
    T: np.ndarray
    ref: np.ndarray
    overshoot_C: float
    max_T: float
    cutoff: bool


def simulate_anneal(T_set=300.0, ramp_C_min=5.0, hold_min=120.0, plant: ThermalPlant | None = None, kp=190.0, ki=0.3,
                    dt=0.05, cutoff_C=320.0, fault_at_min=None, seed=3) -> AnnealResult:
    """PID with model feed-forward. fault_at_min forces the SSR stuck-on to demonstrate the over-temperature cut-off."""
    p = plant or ThermalPlant()
    rng = np.random.default_rng(seed)
    ramp = ramp_C_min / 60.0
    t_ramp = (T_set - p.Ta) / ramp
    t_tot = t_ramp + hold_min * 60 + (T_set - p.Ta) / (0.6 * ramp)
    T = Tm = p.Ta
    integ = 0.0
    out_t, out_T, out_r = [], [], []
    over, maxT, cut = 0.0, p.Ta, False
    for i in range(int(t_tot / dt)):
        t = i * dt
        if t < t_ramp:
            ref, dref = p.Ta + ramp * t, ramp
        elif t < t_ramp + hold_min * 60:
            ref, dref = T_set, 0.0
        else:
            ref = max(p.Ta, T_set - (t - t_ramp - hold_min * 60) * ramp * 0.6)
            dref = -0.6 * ramp if ref > p.Ta else 0.0
        Tm += (T - Tm) * dt / p.tau_tc
        meas = Tm + rng.normal(0, 0.2)
        e = ref - meas
        P = p.C * dref + (ref - p.Ta) / p.R + kp * e + ki * integ
        if 0 < P < p.P_max:
            integ += e * dt
        P = min(max(P, 0.0), p.P_max)
        if fault_at_min is not None and t >= fault_at_min * 60:
            P = p.P_max                       # SSR welded on
        if meas > cutoff_C:
            cut = True
        if cut:
            P = 0.0                           # main contactor opened by the supervisor
        T += (P - (T - p.Ta) / p.R) / p.C * dt
        maxT = max(maxT, T)
        if ref == T_set:
            over = max(over, T - T_set)
        if i % int(60 / dt) == 0:
            out_t.append(t / 60)
            out_T.append(T)
            out_r.append(ref)
        if cut and T < p.Ta + 5:
            break
    return AnnealResult(np.array(out_t), np.array(out_T), np.array(out_r), over, maxT, cut)


# ------------------------------------------------------------------ alignment
@dataclass
class Aligner:
    """Iterative dual-vision alignment. The gantry has a few-um repeatability; the piezo closes the rest.

    The systematic offset (probe retract shift, die slip at contact) is learned across bonds with an EWMA
    of the IR overlay result, and pre-compensated on the next die.
    """
    tol_um: float = 0.5
    max_iter: int = 5
    alpha: float = 0.3
    detect_sigma_um: float = 0.07
    piezo_sigma_um: float = 0.02
    piezo_gain: float = 0.8          # open-loop piezo hysteresis: a commanded move lands ~80 %
    systematic_um: float = 0.30
    learned_um: float = 0.0
    rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(11))

    def align(self, start_err_um=(3.2, -2.1), block_um=None):
        """Returns (converged, iterations, residual vector, history). block_um simulates a stuck piezo/dirty mark."""
        e = np.array(start_err_um, float)
        hist = [float(np.hypot(*e))]
        for k in range(1, self.max_iter + 1):
            meas = e + self.rng.normal(0, self.detect_sigma_um, 2)
            move = -meas
            if block_um is not None:
                move = np.clip(move, -block_um, block_um)
            e = e + self.piezo_gain * move + self.rng.normal(0, self.piezo_sigma_um, 2)
            hist.append(float(np.hypot(*e)))
            if hist[-1] <= self.tol_um * 0.2:        # internal target 0.1 um leaves margin for the systematic shift
                break
        ok = hist[-1] <= self.tol_um
        return ok, k, e, hist

    def bond_overlay(self, aligned_err):
        """Overlay seen by IR after bonding: residual + systematic shift - what we already pre-compensate."""
        ov = aligned_err[0] + self.systematic_um - self.learned_um + self.rng.normal(0, 0.12)
        return np.array([ov, aligned_err[1] + self.rng.normal(0, 0.12)])

    def learn(self, overlay_x):
        self.learned_um += self.alpha * overlay_x
        return self.learned_um
