"""Recipe, process windows and machine limits for the HB-EDU v3 automated training cell.

v3 joins the three separate tools of the process-split stage into one cell. Every tool keeps its own enclosure; an N2-purged tunnel with a
linear-track robot moves the carrier (A -> B) and the bonded wafer (B -> C) through slit doors:
  LP load port -> A die-prep module (SRD with lid, RF plasma chamber, goniometer) -> B flip-chip bonder -> C batch oven
All lengths in mm unless the name says otherwise (um = micrometre).

Every operator-editable recipe variable has
  * a HARDWARE LIMIT  (min..max)  : the HMI / Recipe.validate() refuses values outside it
  * a PROCESS WINDOW  (lo..hi)    : outside it the lot still runs, and the controller reacts with a coded event
                                    (PARAMS[...].low / .high say which code and what the tool does)
The same table drives the digital twin (simulation/hb-edu-digital-twin.html, recipe panel).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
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
# robot stations: x, y (work-piece centre), z of the work-piece bottom when it rests there, how it is lifted off the blade
ROBOT_STATIONS = {
    "LP": (-1005.0, -150.0, 20.0, "ledge"), "SRD": (-815.0, -90.0, 15.0, "pins"), "PL": (-620.0, -60.0, -10.0, "pins"),
    "GO": (-430.0, -60.0, -10.0, "pins"), "IND": (-150.0, -130.0, 34.0, "pins"), "STG": (0.0, 60.0, 56.0, "pins"),
    "OVN": (540.0, 0.0, 70.0, "ledge"),
}
IR_OFFSET_X = -80.0       # IR camera on the X carriage, left of the head
SAFE_Z = 180.0
ALIGN_Z = 140.0
DIE_SITES = 9             # 3 x 3 dies of 20 mm on a 100 mm carrier / target wafer (pitch 24 mm)


@dataclass(frozen=True)
class Param:
    key: str
    tool: str
    ko: str
    unit: str
    hw_min: float
    hw_max: float
    lo: float
    hi: float
    low: tuple          # (severity "auto"|"error", code, what happens below lo)
    high: tuple         # (severity, code, what happens above hi)


PARAMS = [
    Param("preclean_s", "A", "SRD 헹굼 시간", "s", 10, 600, 120, 300,
          ("error", "E01", "다이싱 찌꺼기가 남음 → 다이 면 파티클, 그 다이만 폐기"), ("auto", "", "시간만 늘어남")),
    Param("spin_dry_rpm", "A", "SRD 건조 회전수", "rpm", 300, 3500, 1500, 2500,
          ("auto", "E10", "물자국 → 수분 센서가 감지, N2 건조 30 s 자동 연장"), ("auto", "E12", "진동 위험 → 2500 rpm으로 제한")),
    Param("plasma_power_W", "A", "플라즈마 RF 전력", "W", 0, 300, 60, 150,
          ("error", "E09", "활성화 부족 → 쿠폰 접촉각 > 10°"), ("error", "E08", "과활성 → 표면 거칠기, 보이드")),
    Param("plasma_s", "A", "플라즈마 시간", "s", 0, 300, 40, 120,
          ("error", "E09", "활성화 부족"), ("error", "E08", "과활성 → 보이드")),
    Param("plasma_Pa", "A", "챔버 압력", "Pa", 1, 200, 10, 60,
          ("auto", "", "이온이 덜 생겨 활성화 약화"), ("auto", "E14", "100 Pa 위는 점화 실패 → 20 Pa로 재배기 후 재점화")),
    Param("hydrate_s", "A", "수화(순수) 시간", "s", 0, 600, 60, 300,
          ("error", "E09", "Si-OH 부족 → 접촉각 상승"), ("auto", "", "시간만 늘어남")),
    Param("robot_speed_pct", "R", "로봇 속도", "%", 10, 100, 20, 80,
          ("auto", "", "이송이 느려 Q-time 소모"), ("auto", "E18", "블레이드 위 미끄럼 → 정지, 위치 재확인, 50 %로 감속")),
    Param("bonder_wait_min", "R", "본더 앞 대기 시간", "min", 0, 120, 0, 30,
          ("auto", "", ""), ("error", "E02", "Q-time > 60 min → 캐리어를 A로 반송해 재활성화(재작업은 우선 배정)")),
    Param("bond_force_N", "B", "접합 하중", "N", 0, 10, 1.0, 4.0,
          ("error", "E08", "보이드"), ("error", "E04", "4–6 N 모서리 크랙(E08), 6 N 초과 정지(E04) → 다이 폐기, 2.0 N 복원")),
    Param("bond_hold_s", "B", "접합 유지 시간", "s", 0, 60, 3, 15,
          ("error", "E08", "본딩 파면이 덜 퍼져 보이드"), ("auto", "", "다이마다 Q-time 소모")),
    Param("align_tol_um", "B", "정렬 허용 잔차", "um", 0.05, 1.5, 0.15, 0.5,
          ("auto", "E03", "수렴 판정 실패 → 다이마다 재정렬"), ("error", "E08", "오버레이 > 0.5 um")),
    Param("anneal_T_C", "C", "열처리 온도", "C", 100, 400, 250, 320,
          ("error", "E15", "접합 강도 부족 → 기본 조건으로 재열처리 추가"), ("error", "E06", "320 C 과열 차단 → 300 C로 다시")),
    Param("anneal_ramp_C_per_min", "C", "승온 속도", "C/min", 1, 30, 2, 10,
          ("auto", "", "시간만 늘어남"), ("auto", "E16", "열충격 위험 → 10 C/min으로 제한")),
    Param("anneal_hold_min", "C", "열처리 유지 시간", "min", 0, 600, 60, 240,
          ("error", "E15", "접합 강도 부족 → 재열처리 추가"), ("auto", "", "시간만 늘어남")),
    Param("oven_n2_lpm", "C", "오븐 N2 유량", "L/min", 0, 50, 10, 40,
          ("auto", "E17", "O2 상승 → 승온 보류, N2 20 L/min으로 15 min 퍼지"), ("auto", "", "N2 낭비")),
]
PARAM = {p.key: p for p in PARAMS}


@dataclass(frozen=True)
class Deviation:
    key: str
    value: float
    side: str          # "low" | "high"
    severity: str      # "auto" (the tool corrects itself or only loses time) | "error"
    code: str
    effect: str


@dataclass
class Recipe:
    name: str = "default_cu_sio2_d2w_v3"
    # ---- tool A: die-prep module (one carrier of 9 dies + its monitor coupon per run)
    preclean_s: float = 180.0           # SRD DI rinse (dicing residue)
    spin_dry_rpm: float = 2000.0
    spin_dry_s: float = 60.0
    pump_s: float = 120.0               # plasma chamber pump-down to the set pressure
    plasma_power_W: float = 100.0       # 13.56 MHz, N2/O2 16/4 sccm
    plasma_s: float = 60.0
    plasma_Pa: float = 20.0
    vent_s: float = 60.0
    hydrate_s: float = 120.0            # DI rinse after activation (Si-OH termination)
    contact_angle_max_deg: float = 10.0   # carrier release gate: monitor coupon on the integrated goniometer
    qtime_limit_s: float = 3600.0       # carrier Q-time: end of activation -> bond of its LAST die
    reactivate_max: int = 1             # E02: a carrier may go back to tool A once
    # ---- transfer robot
    robot_speed_pct: float = 50.0
    bonder_wait_min: float = 0.0        # time the activated carrier waits in front of the bonder (dispatch)
    # ---- tool B: flip-chip bonder
    particle_max: int = 0
    align_tol_um: float = 0.3
    align_max_iter: int = 5
    ewma_alpha: float = 0.3
    bond_force_N: float = 2.0
    force_ramp_s: float = 0.3
    bond_hold_s: float = 5.0
    bow_um: float = 15.0
    void_max_pct: float = 1.0
    overlay_max_um: float = 0.5
    dies_per_carrier: int = DIE_SITES
    spc_consecutive: int = 2            # E19 after this many consecutive recipe-caused IR rejects
    # ---- tool C: batch anneal oven
    anneal_T_C: float = 300.0
    anneal_ramp_C_per_min: float = 5.0
    anneal_hold_min: float = 120.0
    oven_n2_lpm: float = 20.0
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

    def copy(self, **changes) -> "Recipe":
        return Recipe(**{**asdict(self), **changes})

    def validate(self) -> None:
        """Hardware limits: a recipe outside these is refused (the HMI input stops at the limit)."""
        bad = [f"{p.key}={getattr(self, p.key)} outside hardware limit {p.hw_min}..{p.hw_max} {p.unit}"
               for p in PARAMS if not (p.hw_min <= getattr(self, p.key) <= p.hw_max)]
        checks = [
            (1 <= self.align_max_iter <= 20, "align_max_iter out of range"),
            (0 < self.ewma_alpha <= 1, "ewma_alpha must be in (0, 1]"),
            (self.qtime_limit_s > 0, "qtime_limit_s must be positive"),
            (1 <= self.dies_per_carrier <= DIE_SITES, "dies_per_carrier must be 1..9"),
            (1 <= self.oven_batch <= LIMITS.oven_slots, "oven_batch must be 1..5"),
        ]
        bad += [msg for ok, msg in checks if not ok]
        if bad:
            raise ValueError("; ".join(bad))

    def check(self) -> list[Deviation]:
        """Process windows: every variable outside its window, with the code and the reaction it will cause."""
        out = []
        for p in PARAMS:
            v = getattr(self, p.key)
            if v < p.lo:
                out.append(Deviation(p.key, v, "low", *p.low))
            elif v > p.hi:
                out.append(Deviation(p.key, v, "high", *p.high))
        return out

    def defaults_for(self, keys) -> dict:
        d = Recipe()
        return {k: getattr(d, k) for k in keys}

    def out_of_window(self, keys) -> list[str]:
        return [k for k in keys if not (PARAM[k].lo <= getattr(self, k) <= PARAM[k].hi)]

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)


@dataclass(frozen=True)
class Limits:
    force_max_N: float = 20.0           # load cell range
    force_trip_factor: float = 3.0      # FAULT if contact force > factor * recipe force
    force_trip_N: float = 6.0           # ... and never above 6 N (die / Cu pad damage), whatever the recipe says
    anneal_T_max_C: float = 320.0       # oven software cut-off; hardware thermal fuse opens at 330 C
    fuse_T_C: float = 330.0
    anneal_ramp_max: float = 10.0       # controller clamps faster ramps (E16)
    dry_rpm_max: float = 2500.0         # SRD controller clamps faster spins (E12)
    ignite_Pa_max: float = 100.0        # RF does not strike above this (E14)
    robot_safe_pct: float = 50.0        # speed after a slip (E18)
    vcm_I_max_A: float = 2.5
    piezo_range_um: float = 30.0
    gantry_following_err_um: float = 50.0
    oven_slots: int = 5


LIMITS = Limits()
RECIPE_FIELDS = [f.name for f in fields(Recipe)]
