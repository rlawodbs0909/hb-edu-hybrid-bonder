"""Recipe and machine limits for the HB-EDU v4 training cell.

v4 splits the process over three tools, as production D2W hybrid bonding does:
  A  die-prep station   : carrier pre-clean (spin-rinse-dry), RF plasma activation, hydration, monitor-coupon contact angle
  B  flip-chip bonder   : carrier indexer + Bernoulli flipper, die-face inspection, dual-vision align, bond, IR overlay
  C  batch anneal oven  : N2, 300 C, five wafers per batch
All lengths in mm unless the name says otherwise (um = micrometre).
The bonder station coordinates match hardware/cad/hbedu_v4_cad.py (the CAD source of truth).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

# bonder stations: (x, y, z of the die bottom = "tip") when the head is parked there, from the CAD layout
STATIONS = {
    "home": (0.0, 60.0, 180.0),
    "carrier": (-150.0, -130.0, 35.275),     # pick point of the carrier indexer (die face-up, activated)
    "handover": (-30.0, -130.0, 56.725),     # flipper hand-over: die face-down, head takes it by the back side
    "inspect": (40.0, -130.0, 60.0),         # up-looking dark-field camera: particles on the die face
    "stage": (0.0, 60.0, 56.525),            # top of the 100 mm target wafer
    "reject": (140.0, -130.0, 40.0),         # reject bin
}
IR_OFFSET_X = -80.0       # IR camera on the X carriage, left of the head
SAFE_Z = 180.0
ALIGN_Z = 140.0
DIE_SITES = 9             # 3 x 3 dies of 20 mm on a 100 mm carrier / target wafer (pitch 24 mm)


@dataclass
class Recipe:
    name: str = "default_cu_sio2_d2w_v4"
    # ---- tool A: die-prep station (one carrier of dies + one monitor coupon per run)
    preclean_s: float = 180.0           # spin-rinse-dry: DI rinse + N2 spin dry, removes dicing residue
    pump_s: float = 180.0               # RF plasma chamber pump-down
    plasma_power_W: float = 100.0       # 13.56 MHz, N2/O2
    plasma_s: float = 60.0
    vent_s: float = 60.0
    hydrate_s: float = 120.0            # DI rinse after activation (Si-OH termination)
    spin_dry_s: float = 60.0
    contact_angle_max_deg: float = 10.0   # carrier release gate: monitor coupon on the benchtop goniometer
    qtime_limit_s: float = 3600.0       # carrier Q-time: end of activation -> bond of its LAST die
    reactivate_max: int = 1             # E02: a carrier may go back to tool A once
    # ---- tool B: flip-chip bonder
    particle_max: int = 0               # particles >= 1 um allowed on the die face (die-face camera)
    align_tol_um: float = 0.5
    align_max_iter: int = 5
    ewma_alpha: float = 0.3
    bond_force_N: float = 2.0
    force_ramp_s: float = 0.3
    bond_hold_s: float = 1.0
    bow_um: float = 15.0
    void_max_pct: float = 1.0
    overlay_max_um: float = 0.5
    dies_per_carrier: int = DIE_SITES
    # ---- tool C: batch anneal oven
    anneal_T_C: float = 300.0
    anneal_ramp_C_per_min: float = 5.0
    anneal_hold_min: float = 120.0
    oven_batch: int = 5

    @classmethod
    def load(cls, path: str | Path) -> "Recipe":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        unknown = set(data) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"unknown recipe keys: {sorted(unknown)}")
        r = cls(**data)
        r.validate()
        return r

    def validate(self) -> None:
        lim = LIMITS
        checks = [
            (0 < self.bond_force_N <= lim.force_max_N, "bond_force_N out of range (0, 20]"),
            (0 < self.anneal_T_C <= lim.anneal_T_max_C, "anneal_T_C above software limit"),
            (0 < self.anneal_ramp_C_per_min <= 10, "anneal ramp must be <= 10 C/min"),
            (0 < self.align_tol_um <= 5, "align_tol_um out of range"),
            (1 <= self.align_max_iter <= 20, "align_max_iter out of range"),
            (0 < self.ewma_alpha <= 1, "ewma_alpha must be in (0, 1]"),
            (self.qtime_limit_s > 0, "qtime_limit_s must be positive"),
            (0 < self.plasma_power_W <= lim.plasma_power_max_W, "plasma_power_W out of range (0, 300]"),
            (1 <= self.dies_per_carrier <= DIE_SITES, "dies_per_carrier must be 1..9"),
            (1 <= self.oven_batch <= lim.oven_slots, "oven_batch must be 1..5"),
        ]
        bad = [msg for ok, msg in checks if not ok]
        if bad:
            raise ValueError("; ".join(bad))

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)


@dataclass(frozen=True)
class Limits:
    force_max_N: float = 20.0           # load cell range; FAULT above this
    force_trip_factor: float = 3.0      # FAULT if contact force > factor * recipe force (e.g. 6 N for a 2 N recipe)
    anneal_T_max_C: float = 320.0       # oven software cut-off; hardware thermal fuse opens at 330 C
    fuse_T_C: float = 330.0
    vcm_I_max_A: float = 2.5
    piezo_range_um: float = 30.0
    gantry_following_err_um: float = 50.0
    plasma_power_max_W: float = 300.0
    oven_slots: int = 5


LIMITS = Limits()
