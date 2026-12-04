"""Process models shared by the digital twin and the HMI page (same formulas as simulation/hb-edu-digital-twin.html).

They are teaching models: monotone, simple and tuned so the default recipe gives the reference numbers
(coupon contact angle 4.1 deg, IR void 0.3 %, overlay 0.08-0.14 um). They are NOT fitted to measured data;
section 8 of the report lists the experiments that would replace them.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .config import LIMITS, Recipe


def pressure_efficiency(pa: float) -> float:
    pa = 20.0 if pa > LIMITS.ignite_Pa_max else pa            # E14: the tool re-pumps to 20 Pa and re-strikes
    if pa < 10:
        return 0.5 + 0.05 * pa
    if pa <= 60:
        return 1.0
    return max(0.3, 1 - (pa - 60) / 120)


def dose(power_W: float, plasma_s: float, pa: float) -> float:
    """Activation dose, 1.0 = 100 W x 60 s at 10-60 Pa."""
    return power_W * plasma_s / 6000.0 * pressure_efficiency(pa)


def contact_angle_deg(power_W: float, plasma_s: float, pa: float, hydrate_s: float) -> float:
    return 2.5 + 60.0 * math.exp(-3.6 * dose(power_W, plasma_s, pa)) + 8.0 * max(0.0, 1 - hydrate_s / 60.0)


def particle_sites(preclean_s: float) -> list[int]:
    """1-based die sites that keep dicing residue when the SRD rinse is too short."""
    n = 0 if preclean_s >= 120 else 1 if preclean_s >= 90 else min(4, 1 + math.ceil((90 - preclean_s) / 25))
    return [3, 6, 8, 5][:n]


@dataclass(frozen=True)
class IR:
    void_pct: float
    overlay_um: float
    crack: bool

    @property
    def fail(self) -> bool:
        return self.void_pct > 1.0 or self.overlay_um > 0.5 or self.crack

    @property
    def why(self) -> str:
        w = []
        if self.void_pct > 1.0:
            w.append(f"void {self.void_pct:.1f} %")
        if self.overlay_um > 0.5:
            w.append(f"overlay {self.overlay_um:.2f} um")
        if self.crack:
            w.append("edge crack")
        return ", ".join(w)


def ir_result(site: int, force_N: float, hold_s: float, act_dose: float, align_tol_um: float) -> IR:
    d = site - 1
    v = 0.3 + (max(0.0, 1.2 - force_N) * 4) + (max(0.0, 3 - hold_s) * 0.6) + (max(0.0, act_dose - 2.2) * 1.5)
    o = align_tol_um * 0.6 + 0.02 * (d % 4) + 0.04
    crack = 4.0 < force_N <= LIMITS.force_trip_N and d % 3 == 1
    return IR(v, o, crack)


def weak_anneal(T_C: float, hold_min: float) -> bool:
    return T_C < 250 or hold_min < 60


def oven_profile_min(T_C: float, ramp: float, hold_min: float) -> float:
    """Load + N2 purge 20 min, ramp, hold, natural cool at 3 C/min."""
    return 20 + (T_C - 23) / ramp + hold_min + (T_C - 23) / 3


def predict(r: Recipe) -> dict:
    """What the controller expects before the lot starts (shown in the HMI 'expected' box)."""
    ca = contact_angle_deg(r.plasma_power_W, r.plasma_s, r.plasma_Pa, r.hydrate_s)
    parts = particle_sites(r.preclean_s)
    ds = dose(r.plasma_power_W, r.plasma_s, r.plasma_Pa)
    ir = {s: ir_result(s, r.bond_force_N, r.bond_hold_s, ds, r.align_tol_um) for s in range(1, 10) if s not in parts}
    return dict(contact_angle_deg=round(ca, 1), e09=ca > r.contact_angle_max_deg, particle_sites=parts,
                e04=r.bond_force_N > LIMITS.force_trip_N, ir_fail_sites=[s for s, x in ir.items() if x.fail],
                e06=r.anneal_T_C > LIMITS.anneal_T_max_C, e15=weak_anneal(min(r.anneal_T_C, 320), r.anneal_hold_min))
