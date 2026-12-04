"""Process state machine with error handling.

States follow the operating algorithm of the report:
INIT -> LOT_QUAL (once per lot) -> PICK -> PARTICLE -> PLASMA -> HYDRATE -> ALIGN -> BOND -> INSPECT -> ANNEAL -> DONE

LOT_QUAL (v3): the contact angle is destructive (a water drop on the bond face), so it is never measured on a
product die. At lot start the machine runs a witness coupon through the same plasma + wet module, drops it in the
out-box, and the operator measures it on the bench goniometer outside the enclosure and types the value into the
HMI. No die is picked until that value is <= recipe.contact_angle_max_deg (E09 holds the lot otherwise).

Side states:
  REWORK : recoverable process deviation; the sequencer sends the die back to an earlier station on its own
  FAULT  : machine or safety problem; motion stops, energy is removed, an operator must acknowledge and reset

Every deviation has a code, a severity, an automatic reaction and a recovery rule (FAULT_TABLE).
The same codes and reactions are shown by the digital-twin HMI (simulation/hb-edu-digital-twin.html).
"""
from __future__ import annotations

import enum
import json
from dataclasses import dataclass, field
from typing import Callable

from .config import LIMITS, Recipe


class State(enum.Enum):
    INIT = "INIT"
    LOT_QUAL = "LOT_QUAL"
    PICK = "PICK"
    PARTICLE = "PARTICLE"
    PLASMA = "PLASMA"
    HYDRATE = "HYDRATE"
    ALIGN = "ALIGN"
    BOND = "BOND"
    INSPECT = "INSPECT"
    ANNEAL = "ANNEAL"
    DONE = "DONE"
    REWORK = "REWORK"
    FAULT = "FAULT"


PROCESS = [State.PICK, State.PARTICLE, State.PLASMA, State.HYDRATE,
           State.ALIGN, State.BOND, State.INSPECT, State.ANNEAL]          # 8 steps per die


@dataclass(frozen=True)
class FaultInfo:
    code: str
    title: str
    severity: str            # "rework" | "hold" | "fault"
    reaction: str
    recovery: str
    max_retries: int = 0


FAULT_TABLE = {
    "E01": FaultInfo("E01", "파티클 검출", "rework",
                     "다이를 린스 컵으로 되돌려 N₂ 블로우·DI 재세정",
                     "PARTICLE 재검사, 2회 실패 시 다이를 트레이 불량 슬롯에 반납", max_retries=2),
    "E02": FaultInfo("E02", "Q-time 초과", "rework",
                     "접합 전 활성 표면 수명 초과, ALIGN 중단",
                     "PLASMA부터 재활성화(1회), 재초과 시 불량 처리", max_retries=1),
    "E03": FaultInfo("E03", "정렬 미수렴", "rework",
                     "피에조 원점 복귀, 마크 재탐색",
                     "ALIGN 재시도(2회), 실패 시 FAULT로 승격", max_retries=2),
    "E04": FaultInfo("E04", "접촉 하중 초과", "fault",
                     "VCM 전류 0, Z축 2 mm 후퇴, 다이 진공 유지",
                     "로드셀 영점·헤드 평행도 점검 후 리셋"),
    "E05": FaultInfo("E05", "도어 열림(인터록)", "hold",
                     "갠트리 감속 정지, 플라즈마·히터 출력 차단",
                     "도어를 닫고 재개를 누르면 같은 단계부터 계속"),
    "E06": FaultInfo("E06", "어닐 과열", "fault",
                     "히터 SSR·메인 접촉기 차단, N₂ 퍼지 유지",
                     "300 °C 이하로 냉각 확인 후 리셋, 330 °C 열퓨즈는 하드웨어 백업"),
    "E07": FaultInfo("E07", "비상정지", "fault",
                     "안전 릴레이가 모든 구동 전원 차단(하드와이어)",
                     "E-stop 해제 → 리셋 → 전 축 원점 복귀 후 PICK부터"),
    "E08": FaultInfo("E08", "IR 검사 불합격", "rework",
                     "보이드·오버레이 결과를 로그에 남기고 EWMA 보정값 갱신",
                     "다이는 불량 표시, 다음 다이부터 보정 적용"),
    "E09": FaultInfo("E09", "로트 표면 검증 불합격", "hold",
                     "위트니스 쿠폰 접촉각이 기준 초과 → 다이 투입 차단, 로트 보류",
                     "플라즈마 파워·가스·DI 수질 점검 후 새 쿠폰으로 LOT_QUAL 재실행"),
}


@dataclass
class Event:
    t: float
    state: str
    kind: str          # info | warn | fault
    msg: str
    data: dict = field(default_factory=dict)


class Machine:
    """Interface the sequencer drives. hbedu.twin.DigitalTwin implements it in simulation."""

    def move_to(self, station: str, z: float | None = None) -> None: ...
    def pick(self) -> bool: ...
    def count_particles(self) -> int: ...
    def plasma_scan(self, power_W: float, passes: int) -> None: ...
    def rinse_dry(self, rinse_s: float, dry_s: float) -> None: ...
    def release(self) -> None: ...
    def lot_contact_angle(self) -> float: ...      # operator entry from the bench goniometer
    def align(self, tol_um: float, max_iter: int) -> tuple[bool, int, float]: ...
    def bond(self, force_N: float, ramp_s: float, hold_s: float) -> float: ...
    def ir_inspect(self) -> tuple[float, float]: ...
    def anneal(self, T_C: float, ramp: float, hold_min: float) -> float: ...
    def door_closed(self) -> bool: ...
    def estop_ok(self) -> bool: ...
    def safe_stop(self) -> None: ...
    def now(self) -> float: ...


class SequenceAbort(Exception):
    def __init__(self, code: str, data: dict | None = None):
        super().__init__(code)
        self.code = code
        self.data = data or {}


class Sequencer:
    def __init__(self, machine: Machine, recipe: Recipe | None = None,
                 on_event: Callable[[Event], None] | None = None):
        self.m = machine
        self.r = recipe or Recipe()
        self.r.validate()
        self.state = State.INIT
        self.events: list[Event] = []
        self.on_event = on_event
        self.retries: dict[str, int] = {}
        self.t_activate: float | None = None
        self.result: dict = {}
        self._reclean = False
        self.lot: dict | None = None             # set by qualify_lot(); kept across dies of the same lot

    # ------------------------------------------------------------ logging
    def log(self, kind: str, msg: str, **data):
        ev = Event(round(self.m.now(), 2), self.state.value, kind, msg, data)
        self.events.append(ev)
        if self.on_event:
            self.on_event(ev)

    def enter(self, s: State):
        self.state = s
        self.log("info", f"→ {s.value}")

    # ------------------------------------------------------------ guards (checked before every motion)
    def guard(self):
        if not self.m.estop_ok():
            raise SequenceAbort("E07")
        if not self.m.door_closed():
            raise SequenceAbort("E05")

    def qtime(self) -> float:
        return 0.0 if self.t_activate is None else self.m.now() - self.t_activate

    # ------------------------------------------------------------ one die
    def run(self) -> dict:
        self.enter(State.INIT)
        self.log("info", "recipe", **json.loads(self.r.to_json()))
        if self.lot is None:
            try:
                self.qualify_lot()
            except SequenceAbort as ab:
                info = FAULT_TABLE[ab.code]
                self.log("fault" if info.severity == "fault" else "warn",
                         f"{ab.code} {info.title}: {info.reaction}", **ab.data)
                self.m.safe_stop()
                self.enter(State.FAULT)
                self.result = {"status": "HOLD" if info.severity == "hold" else "FAULT", "code": ab.code,
                               "resume_at": State.LOT_QUAL.value}
                return self.result
        i = 0
        while i < len(PROCESS):
            s = PROCESS[i]
            try:
                self.guard()
                self.enter(s)
                nxt = getattr(self, "do_" + s.value.lower())()
                i = PROCESS.index(nxt) if isinstance(nxt, State) else i + 1
            except SequenceAbort as ab:
                info = FAULT_TABLE[ab.code]
                n = self.retries.get(ab.code, 0)
                self.log("fault" if info.severity == "fault" else "warn",
                         f"{ab.code} {info.title}: {info.reaction}", **ab.data)
                if info.severity == "hold":
                    self.m.safe_stop()
                    self.enter(State.FAULT)
                    self.result = {"status": "HOLD", "code": ab.code, "resume_at": s.value}
                    return self.result
                if info.severity == "rework" and n < info.max_retries:
                    self.retries[ab.code] = n + 1
                    self.enter(State.REWORK)
                    back = {"E01": State.HYDRATE, "E02": State.PLASMA, "E03": State.ALIGN}.get(ab.code)
                    if back is None:
                        i += 1
                        continue
                    self.log("warn", f"rework {n + 1}/{info.max_retries} → {back.value}")
                    i = PROCESS.index(back)
                    continue
                if ab.code == "E08":
                    i += 1
                    continue
                self.m.safe_stop()
                self.enter(State.FAULT)
                # E03 out of retries is escalated to a machine FAULT; E01/E02 out of retries reject the die
                self.result = {"status": "FAULT" if info.severity == "fault" or ab.code == "E03" else "REJECT",
                               "code": ab.code}
                return self.result
        self.enter(State.DONE)
        self.result = {**self.result, "status": "REJECT" if self.result.get("reject") else "PASS"}
        return self.result

    # ------------------------------------------------------------ lot qualification (once per lot)
    def qualify_lot(self) -> dict:
        self.guard()
        self.enter(State.LOT_QUAL)
        self.m.move_to("witness")
        if not self.m.pick():
            raise SequenceAbort("E07", {"why": "witness pick vacuum not reached"})
        self.m.move_to("plasma")
        self.m.plasma_scan(self.r.plasma_power_W, self.r.plasma_passes)
        self.m.move_to("rinse")
        self.m.rinse_dry(self.r.rinse_s, self.r.dry_s)
        self.m.move_to("outbox")
        self.m.release()
        self.log("info", "witness coupon in out-box, waiting for the bench goniometer entry")
        deg = float(self.m.lot_contact_angle())
        ok = deg <= self.r.contact_angle_max_deg
        self.log("info" if ok else "warn", f"lot contact angle {deg:.1f} deg (witness coupon)", deg=deg)
        if not ok:
            raise SequenceAbort("E09", {"deg": deg, "max": self.r.contact_angle_max_deg})
        self.lot = {"contact_angle_deg": deg, "t": self.m.now()}
        self.result["lot_contact_angle_deg"] = deg
        return self.lot

    # ------------------------------------------------------------ state handlers
    def do_pick(self):
        self.m.move_to("tray")
        if not self.m.pick():
            raise SequenceAbort("E07", {"why": "pick vacuum not reached"})
        self.m.move_to("tray", z=180.0)

    def do_particle(self):
        self.m.move_to("particle")
        n = self.m.count_particles()
        self.log("info", f"particles >=1um: {n}", n=n)
        if n > self.r.particle_max:
            self._reclean = True
            raise SequenceAbort("E01", {"n": n})

    def do_plasma(self):
        self.m.move_to("plasma")
        self.m.plasma_scan(self.r.plasma_power_W, self.r.plasma_passes)
        self.t_activate = self.m.now()
        self.log("info", "Q-time start")

    def do_hydrate(self):
        self.m.move_to("rinse")
        self.m.rinse_dry(self.r.rinse_s, self.r.dry_s)
        if self._reclean:              # E01 rework: re-inspect after the extra rinse, then activate as usual
            self._reclean = False
            return State.PARTICLE

    def do_align(self):
        if self.qtime() > self.r.qtime_limit_s:
            raise SequenceAbort("E02", {"qtime_s": round(self.qtime(), 1)})
        self.m.move_to("stage", z=140.0)
        ok, it, res = self.m.align(self.r.align_tol_um, self.r.align_max_iter)
        self.log("info", f"align iter={it} residual={res:.3f} um", iter=it, residual_um=res)
        if not ok:
            raise SequenceAbort("E03", {"residual_um": res})

    def do_bond(self):
        self.guard()
        if self.qtime() > self.r.qtime_limit_s:
            raise SequenceAbort("E02", {"qtime_s": round(self.qtime(), 1)})
        Fmax = self.m.bond(self.r.bond_force_N, self.r.force_ramp_s, self.r.bond_hold_s)
        self.log("info", f"bond peak force {Fmax:.3f} N, Q-time {self.qtime():.1f} s", F=Fmax, qtime_s=self.qtime())
        if Fmax > min(LIMITS.force_max_N, LIMITS.force_trip_factor * self.r.bond_force_N):
            raise SequenceAbort("E04", {"F": Fmax})
        if Fmax < 0.8 * self.r.bond_force_N:          # Issue #8: a bond that never reached its force is not a pass
            raise SequenceAbort("E04", {"F": Fmax, "why": "contact force not reached"})

    def do_inspect(self):
        void, ov = self.m.ir_inspect()
        self.result.update(void_pct=void, overlay_um=ov)
        self.log("info", f"IR void {void:.2f} %, overlay {ov:.3f} um", void=void, overlay=ov)
        if void > self.r.void_max_pct or abs(ov) > self.r.overlay_max_um:
            self.result["reject"] = True
            raise SequenceAbort("E08", {"void": void, "overlay": ov})

    def do_anneal(self):
        Tmax = self.m.anneal(self.r.anneal_T_C, self.r.anneal_ramp_C_per_min, self.r.anneal_hold_min)
        self.log("info", f"anneal max {Tmax:.1f} C", Tmax=Tmax)
        if Tmax > LIMITS.anneal_T_max_C:
            raise SequenceAbort("E06", {"Tmax": Tmax})
