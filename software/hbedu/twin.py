"""Digital twin of the HB-EDU v4 cell: implements sequencer.Cell on a simulated clock.

Bonder motion times come from the gantry trapezoid profile (Y 0.86 m/s^2, X 0.77 m/s^2 class, hbedu_v4_calc.py);
tool A and tool C times come from the recipe. Faults can be injected by name to exercise every recovery path.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from .config import LIMITS, STATIONS, Recipe
from .control import Aligner, simulate_anneal, simulate_force

FAULTS = ("coupon", "particle", "qtime", "align", "force", "door", "overtemp", "estop", "void")
TRANSFER_S = 120.0        # operator carries the N2 pod between tools
LOAD_S = 60.0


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
    where: str = "A"                                  # where the carrier is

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
    def preclean(self, s):
        self._wait(s, "SRD pre-clean", "A")

    def plasma(self, power_W, pump_s, plasma_s, vent_s):
        self._wait(pump_s, "pump-down", "A")
        self._wait(plasma_s, f"RF plasma {power_W:.0f} W", "A")
        self._wait(vent_s, "vent", "A")

    def hydrate(self, rinse_s, dry_s):
        self._wait(rinse_s + dry_s, "SRD hydrate + spin dry", "A")

    def coupon_contact_angle(self) -> float:
        self._wait(120.0, "goniometer (monitor coupon)", "A")
        if "coupon" in self.inject:
            return 14.2
        return float(4.0 + self.rng.normal(0, 0.5))

    def transfer_carrier(self, to: str):
        self._transfers += 1
        delay = 0.0
        if "qtime" in self.inject and self._transfers == 1:
            delay = self.recipe.qtime_limit_s      # the pod waited at the bonder while it ran another lot
        self._wait(TRANSFER_S + delay, f"N2 pod -> {to}", "pod")
        self.where = to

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
        return 3 if ("particle" in self.inject and self._site == 3) else 0

    def reject_die(self):
        self.move_to("reject")
        self._wait(0.6, "drop in reject bin")
        self.move_to("home")

    def align(self, tol_um: float, max_iter: int):
        self._align_calls += 1
        block = 0.15 if ("align" in self.inject and self._align_calls == 1) else None
        ok, it, res, hist = self.aligner.align(start_err_um=self.rng.normal(0, 2.5, 2), block_um=block)
        self.traces.setdefault("align", []).append(hist)
        self._wait(2.0 + 1.2 * it, "align")
        self._last_res = res
        return ok, it, float(np.hypot(*res))

    def bond(self, force_N: float, ramp_s: float, hold_s: float) -> float:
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
        void = float(abs(self.rng.normal(0.35, 0.1)))
        if "void" in self.inject and self._site == 4:
            void = 2.4
        self.move_to("home")
        return void, float(ov[0])

    def unload_wafer(self):
        self._wait(LOAD_S, "wafer unload into N2 pod")
        self._wait(TRANSFER_S, "N2 pod -> C", "pod")

    # ---------------------------------------------------------------- tool C
    def anneal(self, T_C: float, ramp: float, hold_min: float) -> float:
        ar = _anneal(T_C, ramp, hold_min, "overtemp" in self.inject)
        self.traces["anneal"] = (ar.t_min.tolist(), ar.T.tolist(), ar.ref.tolist())
        self._wait(20 * 60, "oven load + N2 purge", "C")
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
