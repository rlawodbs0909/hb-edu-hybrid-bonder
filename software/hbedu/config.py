"""Recipe and machine limits for HB-EDU v2.

All lengths in mm unless the name says otherwise (um = micrometre).
The station coordinates match hardware/cad/hbedu_v2_cad.py (the CAD source of truth).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

# station centres (x, y, z of the die bottom when the head is parked over the station), from the CAD layout
STATIONS = {
    "home": (0.0, 70.0, 180.0),
    "tray": (-183.0, -162.0, 14.0),
    "particle": (-115.0, -150.0, 60.0),
    "plasma": (-35.0, -150.0, 66.0),
    "rinse": (45.0, -150.0, 58.0),
    "gonio": (130.0, -150.0, 37.0),
    "stage": (0.0, 70.0, 56.525),     # top of the 100 mm target wafer
    "anneal": (175.0, 60.0, 44.0),
}
IR_OFFSET_X = -80.0       # IR camera on the X carriage, left of the head
GRIPPER_OFFSET_X = 80.0   # wafer edge gripper on the X carriage, right of the head
SAFE_Z = 180.0
ALIGN_Z = 140.0


@dataclass
class Recipe:
    name: str = "default_cu_sio2_d2w"
    # surface preparation
    particle_max: int = 0               # particles >= 1 um allowed on the bond face
    plasma_power_W: float = 150.0
    plasma_passes: int = 3
    plasma_gap_mm: float = 4.0
    rinse_s: float = 20.0
    dry_s: float = 20.0
    contact_angle_max_deg: float = 10.0
    qtime_limit_s: float = 120.0        # activation -> bond contact
    # alignment
    align_tol_um: float = 0.5
    align_max_iter: int = 5
    ewma_alpha: float = 0.3
    # bonding
    bond_force_N: float = 2.0
    force_ramp_s: float = 0.3
    bond_hold_s: float = 1.0
    bow_um: float = 15.0
    # inspection
    void_max_pct: float = 1.0
    overlay_max_um: float = 0.5
    # anneal
    anneal_T_C: float = 300.0
    anneal_ramp_C_per_min: float = 5.0
    anneal_hold_min: float = 45.0
    dies_per_wafer: int = 1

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
    anneal_T_max_C: float = 320.0       # software cut-off; hardware thermal fuse opens at 330 C
    fuse_T_C: float = 330.0
    vcm_I_max_A: float = 2.5
    piezo_range_um: float = 30.0
    gantry_following_err_um: float = 50.0


LIMITS = Limits()
