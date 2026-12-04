"""Digital twin of HB-EDU v3: implements sequencer.Machine on a simulated clock.

Motion times come from the gantry trapezoid profile (Y 1.04 m/s^2, X 0.82 m/s^2, Z 1 m/s^2 class);
process times come from the recipe. Faults can be injected by name to exercise every recovery path.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .config import LIMITS, STATIONS, Recipe
from .control import Aligner, simulate_anneal, simulate_force

FAULTS = ("lotca", "particle", "qtime", "align", "force", "door", "overtemp", "estop", "void")


def move_time(d_mm: float, a=1.0, vmax=0.35) -> float:
    """Trapezoid/triangle profile time for distance d (mm), a in m/s^2, vmax in m/s."""
    d = abs(d_mm) / 1000
    if d == 0:
        return 0.0
    d_acc = vmax ** 2 / a
    if d < d_acc:
        return 2 * math.sqrt(d / a)
    return 2 * vmax / a + (d - d_acc) / vmax


@dataclass
class DigitalTwin:
    recipe: Recipe = field(default_factory=Recipe)
    inject: set = field(default_factory=set)
    seed: int = 5
    t: float = 0.0
    pos: list = field(default_factory=lambda: list(STATIONS["home"]))
    log: list = field(default_factory=list)          # (t, x, y, z, label) trajectory for plotting
    traces: dict = field(default_factory=dict)

    def __post_init__(self):
        unknown = set(self.inject) - set(FAULTS)
        if unknown:
            raise ValueError(f"unknown fault(s) {sorted(unknown)}; choose from {FAULTS}")
        self.rng = np.random.default_rng(self.seed)
        self.aligner = Aligner(tol_um=self.recipe.align_tol_um, max_iter=self.recipe.align_max_iter,
                               alpha=self.recipe.ewma_alpha, rng=np.random.default_rng(self.seed + 1))
        self._particle_checks = 0
        self._die_t0: float | None = None          # door/estop injections are timed from the first die pick
        self._align_calls = 0

    # ---------------------------------------------------------------- helpers
    def now(self) -> float:
        return self.t

    def _wait(self, s: float, label=""):
        self.t += s
        self.log.append((self.t, *self.pos, label))

    def move_to(self, station: str, z: float | None = None) -> None:
        x, y, zz = STATIONS[station]
        if z is not None:
            zz = z
        # lift to safe Z, travel XY, descend (the planner never moves XY below Z 100 mm)
        up = max(0.0, 100.0 - self.pos[2]) if (x, y) != tuple(self.pos[:2]) else 0.0
        self.pos[2] += up
        tz1 = move_time(up)
        txy = max(move_time(x - self.pos[0], a=0.82), move_time(y - self.pos[1], a=1.04))
        tz2 = move_time(zz - self.pos[2])
        self.pos[0], self.pos[1] = x, y
        self._wait(tz1 + txy, f"move {station}")
        self.pos[2] = zz
        self._wait(tz2 + 0.13, f"settle {station}")     # 0.13 s gantry settle (struct analysis)

    # ---------------------------------------------------------------- process
    def pick(self) -> bool:
        if self._die_t0 is None and tuple(self.pos[:2]) == STATIONS["tray"][:2]:
            self._die_t0 = self.t
        self._wait(1.5, "vacuum")
        return True

    def release(self) -> None:
        self._wait(0.8, "vacuum off")

    def lot_contact_angle(self) -> float:
        """Operator takes the coupon from the out-box, measures it on the bench goniometer and types it in."""
        self._wait(45.0, "bench goniometer")
        if "lotca" in self.inject:
            return 14.2
        return float(4.0 + self.rng.normal(0, 0.5))

    def count_particles(self) -> int:
        self._particle_checks += 1
        self._wait(3.0, "darkfield")
        if "particle" in self.inject and self._particle_checks == 1:
            return 3
        return 0

    def plasma_scan(self, power_W: float, passes: int) -> None:
        self._wait(10.0 * passes, "plasma")

    def rinse_dry(self, rinse_s: float, dry_s: float) -> None:
        self._wait(rinse_s + dry_s, "rinse+dry")

    def align(self, tol_um: float, max_iter: int):
        self._align_calls += 1
        if "qtime" in self.inject and self._align_calls == 1:
            self._wait(self.recipe.qtime_limit_s, "operator pause")   # e.g. the operator paused at the probe
        block = 0.15 if ("align" in self.inject and self._align_calls <= 1) else None
        ok, it, res, hist = self.aligner.align(start_err_um=self.rng.normal(0, 2.5, 2), block_um=block)
        self.traces.setdefault("align", []).append(hist)
        self._wait(2.0 + 1.2 * it, "align")
        self._last_res = res
        return ok, it, float(np.hypot(*res))

    def bond(self, force_N: float, ramp_s: float, hold_s: float) -> float:
        if "force" in self.inject:
            fr = simulate_force(force_N, ramp_s, disturbance_N=8.0, disturbance_t=3.4,
                                trip_N=LIMITS.force_trip_factor * force_N)
        else:
            fr = simulate_force(force_N, ramp_s)
        self.traces["force"] = (fr.t.tolist(), fr.F.tolist())
        self._wait(8.0 + hold_s, "bond")
        return float(fr.F.max())

    def ir_inspect(self):
        x0 = self.pos[0]
        self.pos[0] = x0 + 80.0                              # carriage moves the IR camera over the stack
        self._wait(move_time(80, a=0.82) + 5.0, "IR")
        ov = self.aligner.bond_overlay(getattr(self, "_last_res", np.zeros(2)))
        self.aligner.learn(ov[0])
        void = float(abs(self.rng.normal(0.35, 0.1)))
        if "void" in self.inject:
            void = 2.4
        return void, float(ov[0])

    def anneal(self, T_C: float, ramp: float, hold_min: float) -> float:
        self.pos[0] = STATIONS["anneal"][0] - 80.0
        self._wait(25.0, "wafer transfer")
        ar = simulate_anneal(T_C, ramp, hold_min, fault_at_min=60.0 if "overtemp" in self.inject else None)
        self.traces["anneal"] = (ar.t_min.tolist(), ar.T.tolist(), ar.ref.tolist())
        self._wait(ar.t_min[-1] * 60, "anneal")
        return float(ar.max_T)

    # ---------------------------------------------------------------- safety inputs
    def door_closed(self) -> bool:
        return not ("door" in self.inject and self._die_s() > 60)

    def estop_ok(self) -> bool:
        return not ("estop" in self.inject and self._die_s() > 90)

    def _die_s(self) -> float:
        return -1.0 if self._die_t0 is None else self.t - self._die_t0

    def safe_stop(self) -> None:
        self._wait(0.2, "safe stop")
