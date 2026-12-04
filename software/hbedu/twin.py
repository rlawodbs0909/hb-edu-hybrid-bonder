"""Digital twin of the HB-EDU v3 cell: implements sequencer.Cell on a simulated clock.

Bonder motion times come from the gantry trapezoid profile (hbedu_v3_calc.py); robot moves from the track profile
(the same phase list as the HMI page: travel, door, pins, blade in, pins, blade out, door, ...); tool A and tool C
times come from the recipe. Process results (contact angle, particles, IR) come from hbedu.process, the same
teaching models as the HMI page, so a recipe typed into the page and run here gives the same events.
Hardware faults can be injected by name to exercise every recovery path.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from . import process
from .config import LIMITS, ROBOT_STATIONS, STATIONS, Recipe
from .control import Aligner, simulate_anneal, simulate_force

FAULTS = ("coupon", "particle", "qtime", "align", "force", "door", "overtemp", "estop", "void")
LOAD_S = 20.0             # indexer vacuum + flipper back over the first die (the robot already placed the carrier)
DOOR_S, PIN_S = 1.1, 0.9  # slit door open/close, lift pins up/down (s)


def robot_time(src: str, dst: str, speed_pct: float) -> float:
    """Track robot move: travel to src, open, pins, blade in/out, close, travel to dst, open, blade in/out, pins, close."""
    if src == dst:
        return 0.0
    a, b = ROBOT_STATIONS[src], ROBOT_STATIONS[dst]
    k = 50.0 / max(10.0, speed_pct)
    reach = lambda st: st[1] + 345.0
    t = 2 * (1.4 + 2 * DOOR_S + 2 * PIN_S) + 2 * (reach(a) + reach(b)) / 350.0 + abs(b[0] - a[0]) / 325.0
    return t * k


def move_time(d_mm: float, a=1.0, vmax=0.35) -> float:
    """Trapezoid/triangle profile time for distance d (mm), a in m/s^2, vmax in m/s."""
    d = abs(d_mm) / 1000
    if d == 0:
        return 0.0
    d_acc = vmax ** 2 / a
    if d < d_acc:
        return 2 * math.sqrt(d / a)
    return 2 * vmax / a + (d - d_acc) / vmax


@lru_cache(maxsize=8)
def _force(force_N, ramp_s, fault):
    if fault:
        return simulate_force(force_N, ramp_s, disturbance_N=8.0, disturbance_t=3.4,
                              trip_N=LIMITS.force_trip_factor * force_N)
    return simulate_force(force_N, ramp_s)


@lru_cache(maxsize=8)
def _anneal(T_C, ramp, hold_min, fault):
    return simulate_anneal(T_C, ramp, hold_min, fault_at_min=60.0 if fault else None)


@dataclass
class DigitalTwin:
    recipe: Recipe = field(default_factory=Recipe)
    inject: set = field(default_factory=set)
    seed: int = 5
    t: float = 0.0
    pos: list = field(default_factory=lambda: list(STATIONS["home"]))
    log: list = field(default_factory=list)          # (t, tool, x, y, z, label)
    traces: dict = field(default_factory=dict)
    where: str = "LP"                                 # where the carrier is

    def __post_init__(self):
        unknown = set(self.inject) - set(FAULTS)
        if unknown:
            raise ValueError(f"unknown fault(s) {sorted(unknown)}; choose from {FAULTS}")
        self.rng = np.random.default_rng(self.seed)
        self.aligner = Aligner(tol_um=self.recipe.align_tol_um, max_iter=self.recipe.align_max_iter,
                               alpha=self.recipe.ewma_alpha, rng=np.random.default_rng(self.seed + 1))
        self._die_t0: float | None = None          # door/estop injections are timed from the first die pick
        self._site = 0
        self._align_calls = 0
        self._transfers = 0
        self._srd_rpm = 2000.0
        self._act = dict(power=self.recipe.plasma_power_W, s=self.recipe.plasma_s, pa=self.recipe.plasma_Pa)
        self._hydrate_s = self.recipe.hydrate_s
        self._bond = (self.recipe.bond_force_N, self.recipe.bond_hold_s)
        self._tol = self.recipe.align_tol_um
        self._parts = set(process.particle_sites(self.recipe.preclean_s))
        self._realigned: set = set()

    # ---------------------------------------------------------------- helpers
    def now(self) -> float:
        return self.t

    def _wait(self, s: float, label="", tool="B"):
        self.t += s
        self.log.append((self.t, tool, *self.pos, label))

    def move_to(self, station: str, z: float | None = None) -> None:
        x, y, zz = STATIONS[station]
        if z is not None:
            zz = z
        up = max(0.0, 100.0 - self.pos[2]) if (x, y) != tuple(self.pos[:2]) else 0.0
        self.pos[2] += up
        tz1 = move_time(up)
        txy = max(move_time(x - self.pos[0], a=0.77), move_time(y - self.pos[1], a=0.86))
        tz2 = move_time(zz - self.pos[2])
        self.pos[0], self.pos[1] = x, y
        self._wait(tz1 + txy, f"move {station}")
        self.pos[2] = zz
        self._wait(tz2 + 0.13, f"settle {station}")     # gantry settle (struct analysis)

    # ---------------------------------------------------------------- tool A
    def srd(self, rinse_s, rpm, dry_s):
        self._srd_rpm = rpm
        if rinse_s > 0 and getattr(self, "_srd_calls", 0) >= 1:
            self._hydrate_s = rinse_s
        self._srd_calls = getattr(self, "_srd_calls", 0) + (1 if rinse_s > 0 else 0)
        self._wait(30 + rinse_s + dry_s, f"SRD lid closed: rinse {rinse_s:.0f} s, dry {rpm:.0f} rpm", "A")

    def surface_dry(self) -> bool:
        return self._srd_rpm >= 1500

    def plasma(self, power_W, pump_s, plasma_s, vent_s, pa=20.0) -> bool:
        self._wait(pump_s, f"valve closed, pump-down to {pa:.0f} Pa", "A")
        if pa > LIMITS.ignite_Pa_max:
            self._wait(10.0, "RF strike failed (reflected 100 %)", "A")
            return False
        self._act = dict(power=power_W, s=plasma_s, pa=pa)
        self._wait(plasma_s, f"RF plasma {power_W:.0f} W", "A")
        self._wait(vent_s, "vent", "A")
        return True

    def coupon_contact_angle(self) -> float:
        self._wait(90.0, "goniometer: 5 uL on the monitor coupon", "A")
        if "coupon" in self.inject:
            return 14.2
        ca = process.contact_angle_deg(self._act["power"], self._act["s"], self._act["pa"], self._hydrate_s)
        return float(ca + self.rng.normal(0, 0.15))

    # ---------------------------------------------------------------- robot (N2 tunnel, slit doors)
    def transfer(self, piece, src, dst, speed_pct, wait_min=0.0) -> bool:
        self._transfers += 1
        delay = wait_min * 60.0
        if "qtime" in self.inject and self._transfers == 4:          # first move to the bonder (LP->SRD->PL->SRD->GO->IND)
            delay += self.recipe.qtime_limit_s                        # the robot was busy with another lot
        slip = speed_pct > 80 and not getattr(self, "_slipped", False)
        if slip:
            self._slipped = True
            self._wait(8.0, "blade vacuum dropped: wafer slip, robot stopped, re-teach", "R")
        self._wait(robot_time(src, dst, 50.0 if slip else speed_pct) + delay, f"robot {piece} {src} -> {dst}", "R")
        if piece == "carrier":
            self.where = dst
        return not slip

    # ---------------------------------------------------------------- tool B
    def load_carrier(self):
        self._wait(LOAD_S, "carrier + target wafer load, wafer pre-align")
        self.pos = list(STATIONS["home"])

    def flip_pick(self, site: int) -> bool:
        self._site = site
        if self._die_t0 is None:
            self._die_t0 = self.t
        self._wait(2.0, "indexer + Bernoulli flip")
        self.move_to("handover")
        self._wait(0.8, "back-side vacuum")
        return True

    def count_particles(self) -> int:
        self._wait(3.0, "die-face darkfield")
        return 3 if (("particle" in self.inject and self._site == 3) or self._site in self._parts) else 0

    def reject_die(self):
        self.move_to("reject")
        self._wait(0.6, "drop in reject bin")
        self.move_to("home")

    def align(self, tol_um: float, max_iter: int):
        self._align_calls += 1
        block = 0.15 if ("align" in self.inject and self._align_calls == 1) else None
        self._tol = tol_um
        if tol_um < 0.15 and self._site not in self._realigned:      # at the piezo resolution: no convergence verdict
            self._realigned.add(self._site)
            self._wait(4.0, "align: residual judged above a too tight tolerance")
            self._last_res = np.array([tol_um + 0.03, 0.0])
            return False, max_iter, tol_um + 0.03
        self.aligner.tol_um = max(tol_um, 0.15)
        ok, it, res, hist = self.aligner.align(start_err_um=self.rng.normal(0, 2.5, 2), block_um=block)
        self.traces.setdefault("align", []).append(hist)
        self._wait(2.0 + 1.2 * it, "align")
        self._last_res = res
        return ok, it, float(np.hypot(*res))

    def bond(self, force_N: float, ramp_s: float, hold_s: float) -> float:
        self._bond = (force_N, hold_s)
        if force_N > LIMITS.force_trip_N:                             # the set-point itself is above the trip
            self._wait(3.0, "bond: force above 6 N, VCM cut")
            return float(force_N * 1.02)
        fr = _force(force_N, ramp_s, "force" in self.inject and self._site == 2)
        self.traces["force"] = (fr.t.tolist(), fr.F.tolist())
        self._wait(8.0 + hold_s, "bond")
        return float(fr.F.max())

    def ir_inspect(self):
        x0 = self.pos[0]
        self.pos[0] = x0 + 80.0                              # carriage moves the IR camera over the stack
        self._wait(move_time(80, a=0.77) + 5.0, "IR")
        ov = self.aligner.bond_overlay(getattr(self, "_last_res", np.zeros(2)))
        self.aligner.learn(ov[0])
        a = self._act
        m = process.ir_result(self._site, self._bond[0], self._bond[1], process.dose(a["power"], a["s"], a["pa"]), self._tol)
        void = float(m.void_pct + abs(self.rng.normal(0.0, 0.05)))
        overlay = float(max(m.overlay_um, abs(ov[0])))
        if "void" in self.inject and self._site == 4:
            void = 2.4
        self.move_to("home")
        return void, overlay, m.crack

    # ---------------------------------------------------------------- tool C
    def oven_purge(self, n2_lpm: float, minutes: float):
        self._wait(minutes * 60, f"O2 high: N2 {n2_lpm:.0f} L/min purge", "C")

    def anneal(self, T_C: float, ramp: float, hold_min: float) -> float:
        ar = _anneal(T_C, ramp, hold_min, "overtemp" in self.inject)
        self.traces["anneal"] = (ar.t_min.tolist(), ar.T.tolist(), ar.ref.tolist())
        self._wait(20 * 60, "oven door closed, N2 purge", "C")
        self._wait(ar.t_min[-1] * 60, "anneal", "C")
        return float(ar.max_T)

    # ---------------------------------------------------------------- safety inputs (bonder)
    def door_closed(self) -> bool:
        return not ("door" in self.inject and self._die_s() > 60)

    def estop_ok(self) -> bool:
        return not ("estop" in self.inject and self._die_s() > 150)

    def _die_s(self) -> float:
        return -1.0 if self._die_t0 is None else self.t - self._die_t0

    def safe_stop(self) -> None:
        self._wait(0.2, "safe stop")
