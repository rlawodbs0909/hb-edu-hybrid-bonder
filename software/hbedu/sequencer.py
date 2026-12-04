"""Cell controller for the HB-EDU v4 training cell, with error handling.

One lot = one carrier of activated dies = one target wafer. It runs through three tools:

  tool A  PRECLEAN -> PLASMA -> HYDRATE -> COUPON_CA            (whole carrier at once; Q-time starts at the end of PLASMA)
          TRANSFER (N2 pod) -> LOAD
  tool B  for every die:  PICK (indexer + Bernoulli flip + back-side hand-over) -> DIE_INSPECT -> ALIGN -> BOND -> IR_INSPECT
          UNLOAD (wafer into the N2 pod)
  tool C  ANNEAL (batch oven, 300 C) -> DONE

Why it is split (Issue #22): activation, hydration and a 3-4 h anneal are batch processes; doing them inside the
bonder, die by die, blocks the precise (and expensive) tool for hours and puts water, plasma and heat next to a
sub-micrometre stage. The contact angle is measured on a monitor coupon that went through the same plasma run;
no product die is ever wetted for a measurement.

Side states:
  REWORK : recoverable process deviation, handled by the controller on its own
  FAULT  : machine or safety problem; motion stops, energy is removed, an operator must acknowledge and reset
Every deviation has a code, a severity, an automatic reaction and a recovery rule (FAULT_TABLE). The same table is
shown by the digital-twin HMI (simulation/hb-edu-digital-twin.html).
"""
from __future__ import annotations

import enum
import json
from dataclasses import dataclass, field
from typing import Callable

from .config import LIMITS, Recipe


class State(enum.Enum):
    INIT = "INIT"
    PRECLEAN = "PRECLEAN"          # A
    PLASMA = "PLASMA"              # A
    HYDRATE = "HYDRATE"            # A
    COUPON_CA = "COUPON_CA"        # A  (carrier release gate)
    TRANSFER = "TRANSFER"          # A -> B, N2 pod
    LOAD = "LOAD"                  # B
    PICK = "PICK"                  # B  per die
    DIE_INSPECT = "DIE_INSPECT"    # B  per die
    ALIGN = "ALIGN"                # B  per die
    BOND = "BOND"                  # B  per die
    IR_INSPECT = "IR_INSPECT"      # B  per die
    UNLOAD = "UNLOAD"              # B -> C, N2 pod
    ANNEAL = "ANNEAL"              # C
    DONE = "DONE"
    REWORK = "REWORK"
    FAULT = "FAULT"


PREP = [State.PRECLEAN, State.PLASMA, State.HYDRATE, State.COUPON_CA]
DIE_CYCLE = [State.PICK, State.DIE_INSPECT, State.ALIGN, State.BOND, State.IR_INSPECT]      # 5 steps per die
TOOL = {**{s: "A" for s in PREP}, State.TRANSFER: "A→B", State.LOAD: "B", **{s: "B" for s in DIE_CYCLE},
        State.UNLOAD: "B→C", State.ANNEAL: "C"}


@dataclass(frozen=True)
class FaultInfo:
    code: str
    title: str
    severity: str            # "reject" (die only) | "rework" | "hold" | "fault"
    tool: str
    reaction: str
    recovery: str
    max_retries: int = 0


FAULT_TABLE = {
    "E01": FaultInfo("E01", "다이 면 파티클", "reject", "B",
                     "그 다이를 불량함에 버리고 다음 다이로 진행 (본더에는 물 세정이 없음)",
                     "자동 계속. 같은 캐리어에서 3개 이상이면 A의 사전 세정 조건 점검"),
    "E02": FaultInfo("E02", "캐리어 Q-time 초과", "rework", "A/B",
                     "남은 다이 본딩 중단, 캐리어를 N₂ 포드로 A에 반송",
                     "A에서 수화·재활성화 1회 후 남은 다이부터 계속, 재초과 시 남은 다이 폐기", max_retries=1),
    "E03": FaultInfo("E03", "정렬 미수렴", "rework", "B",
                     "피에조 원점 복귀, 마크 재탐색",
                     "ALIGN 재시도(2회), 실패 시 FAULT로 승격", max_retries=2),
    "E04": FaultInfo("E04", "접촉 하중 초과", "fault", "B",
                     "VCM 전류 0, Z축 2 mm 후퇴, 다이 진공 유지",
                     "로드셀 영점·헤드 평행도 점검 후 리셋"),
    "E05": FaultInfo("E05", "본더 도어 열림(인터록)", "hold", "B",
                     "갠트리 감속 정지, FFU 유지",
                     "도어를 닫고 재개를 누르면 같은 단계부터 계속"),
    "E06": FaultInfo("E06", "오븐 과열", "fault", "C",
                     "히터 SSR·메인 접촉기 차단, N₂ 퍼지 유지",
                     "300 °C 이하로 냉각 확인 후 리셋, 330 °C 열퓨즈는 하드웨어 백업"),
    "E07": FaultInfo("E07", "비상정지", "fault", "B",
                     "안전 릴레이가 모든 구동 전원 차단(하드와이어)",
                     "E-stop 해제 → 리셋 → 전 축 원점 복귀 후 현재 다이부터"),
    "E08": FaultInfo("E08", "IR 검사 불합격", "reject", "B",
                     "보이드·오버레이 결과를 기록하고 EWMA 보정값 갱신",
                     "그 다이만 불량 표시, 다음 다이부터 보정 적용"),
    "E09": FaultInfo("E09", "모니터 쿠폰 접촉각 불합격", "hold", "A",
                     "캐리어를 A에 보류, 본더로 내보내지 않음",
                     "플라즈마 파워·가스·DI 수질 점검 후 캐리어와 새 쿠폰을 다시 활성화"),
}


@dataclass
class Event:
    t: float
    state: str
    kind: str          # info | warn | fault
    msg: str
    data: dict = field(default_factory=dict)


class Cell:
    """Interface the controller drives. hbedu.twin.DigitalTwin implements it in simulation."""
    # tool A
    def preclean(self, s: float) -> None: ...
    def plasma(self, power_W: float, pump_s: float, plasma_s: float, vent_s: float) -> None: ...
    def hydrate(self, rinse_s: float, dry_s: float) -> None: ...
    def coupon_contact_angle(self) -> float: ...        # operator reads the benchtop goniometer
    def transfer_carrier(self, to: str) -> None: ...    # "B" or back to "A"
    # tool B
    def load_carrier(self) -> None: ...
    def move_to(self, station: str, z: float | None = None) -> None: ...
    def flip_pick(self, site: int) -> bool: ...
    def count_particles(self) -> int: ...
    def reject_die(self) -> None: ...
    def align(self, tol_um: float, max_iter: int) -> tuple[bool, int, float]: ...
    def bond(self, force_N: float, ramp_s: float, hold_s: float) -> float: ...
    def ir_inspect(self) -> tuple[float, float]: ...
    def unload_wafer(self) -> None: ...
    # tool C
    def anneal(self, T_C: float, ramp: float, hold_min: float) -> float: ...
    # safety
    def door_closed(self) -> bool: ...
    def estop_ok(self) -> bool: ...
    def safe_stop(self) -> None: ...
    def now(self) -> float: ...


Machine = Cell          # name kept for older notebooks


class SequenceAbort(Exception):
    def __init__(self, code: str, data: dict | None = None):
        super().__init__(code)
        self.code = code
        self.data = data or {}


class Sequencer:
    def __init__(self, cell: Cell, recipe: Recipe | None = None, on_event: Callable[[Event], None] | None = None):
        self.m = cell
        self.r = recipe or Recipe()
        self.r.validate()
        self.state = State.INIT
        self.events: list[Event] = []
        self.on_event = on_event
        self.retries: dict[str, int] = {}
        self.t_activate: float | None = None
        self.dies: list[dict] = []              # one record per die site
        self.result: dict = {}

    # ------------------------------------------------------------ logging
    def log(self, kind: str, msg: str, **data):
        ev = Event(round(self.m.now(), 2), self.state.value, kind, msg, data)
        self.events.append(ev)
        if self.on_event:
            self.on_event(ev)

    def enter(self, s: State, note: str = ""):
        self.state = s
        self.log("info", f"→ {s.value}" + (f" [{TOOL[s]}]" if s in TOOL else "") + (f" {note}" if note else ""))

    def report(self, ab: SequenceAbort):
        info = FAULT_TABLE[ab.code]
        self.log("fault" if info.severity == "fault" else "warn", f"{ab.code} {info.title}: {info.reaction}", **ab.data)

    def stop(self, status: str, code: str, **extra) -> dict:
        self.m.safe_stop()
        self.enter(State.FAULT)
        self.result.update(status=status, code=code, **extra)
        self.result["dies"] = self.dies
        return self.result

    # ------------------------------------------------------------ guards
    def guard(self):
        if not self.m.estop_ok():
            raise SequenceAbort("E07")
        if not self.m.door_closed():
            raise SequenceAbort("E05")

    def qtime(self) -> float:
        return 0.0 if self.t_activate is None else self.m.now() - self.t_activate

    # ------------------------------------------------------------ lot
    def run(self) -> dict:
        self.enter(State.INIT)
        self.log("info", "recipe", **json.loads(self.r.to_json()))
        self.dies = [dict(site=i + 1, status="WAIT") for i in range(self.r.dies_per_carrier)]
        try:
            self.prep_carrier()
        except SequenceAbort as ab:
            self.report(ab)
            return self.stop("HOLD", ab.code, resume_at=State.PLASMA.value, tool="A")
        self.enter(State.TRANSFER, "carrier → B")
        self.m.transfer_carrier("B")
        self.enter(State.LOAD)
        self.m.load_carrier()

        i = 0
        while i < len(self.dies):
            d = self.dies[i]
            try:
                self.die_cycle(d)
                i += 1
            except SequenceAbort as ab:
                self.report(ab)
                info = FAULT_TABLE[ab.code]
                if ab.code == "E02":
                    n = self.retries.get("E02", 0)
                    if n < self.r.reactivate_max:
                        self.retries["E02"] = n + 1
                        self.enter(State.REWORK, f"carrier → A, re-activate ({n + 1}/{self.r.reactivate_max})")
                        self.m.transfer_carrier("A")
                        self.prep_carrier(rework=True)
                        self.enter(State.TRANSFER, "carrier → B")
                        self.m.transfer_carrier("B")
                        self.enter(State.LOAD)
                        self.m.load_carrier()
                        continue                         # same die again
                    for rest in self.dies[i:]:
                        rest["status"] = "SCRAP_QTIME"
                    break
                if info.severity == "reject":
                    d["status"] = "REJECT_" + ab.code
                    i += 1
                    continue
                if info.severity == "hold":
                    return self.stop("HOLD", ab.code, resume_at=self.state.value, site=d["site"], tool="B")
                return self.stop("FAULT", ab.code, site=d["site"], tool=info.tool)

        self.enter(State.UNLOAD, "wafer → C")
        self.m.unload_wafer()
        self.enter(State.ANNEAL)
        Tmax = self.m.anneal(self.r.anneal_T_C, self.r.anneal_ramp_C_per_min, self.r.anneal_hold_min)
        self.log("info", f"anneal max {Tmax:.1f} C", Tmax=Tmax)
        if Tmax > LIMITS.anneal_T_max_C:
            ab = SequenceAbort("E06", {"Tmax": Tmax})
            self.report(ab)
            return self.stop("FAULT", "E06", tool="C")
        good = sum(d["status"] == "BONDED" for d in self.dies)
        self.enter(State.DONE)
        self.result.update(status="PASS" if good == len(self.dies) else ("PARTIAL" if good else "SCRAP"),
                           bonded=good, rejected=len(self.dies) - good, anneal_Tmax=Tmax, dies=self.dies)
        return self.result

    # ------------------------------------------------------------ tool A: one batch per carrier
    def prep_carrier(self, rework: bool = False):
        if not rework:
            self.enter(State.PRECLEAN)
            self.m.preclean(self.r.preclean_s)
        self.enter(State.PLASMA)
        self.m.plasma(self.r.plasma_power_W, self.r.pump_s, self.r.plasma_s, self.r.vent_s)
        self.t_activate = self.m.now() - self.r.vent_s          # activation ends before the vent
        self.log("info", "carrier Q-time start (end of plasma)")
        self.enter(State.HYDRATE)
        self.m.hydrate(self.r.hydrate_s, self.r.spin_dry_s)
        self.enter(State.COUPON_CA)
        deg = float(self.m.coupon_contact_angle())
        ok = deg <= self.r.contact_angle_max_deg
        self.log("info" if ok else "warn", f"monitor coupon contact angle {deg:.1f} deg", deg=deg)
        self.result["coupon_contact_angle_deg"] = deg
        if not ok:
            raise SequenceAbort("E09", {"deg": deg, "max": self.r.contact_angle_max_deg})

    # ------------------------------------------------------------ tool B: one die
    def die_cycle(self, d: dict):
        site = d["site"]
        for s in DIE_CYCLE:
            self.guard()
            self.enter(s, f"die {site}")
            if s == State.PICK:
                if self.qtime() > self.r.qtime_limit_s:
                    raise SequenceAbort("E02", {"qtime_s": round(self.qtime(), 1), "site": site})
                if not self.m.flip_pick(site):
                    raise SequenceAbort("E07", {"why": "hand-over vacuum not reached"})
            elif s == State.DIE_INSPECT:
                self.m.move_to("inspect")
                n = self.m.count_particles()
                self.log("info", f"die {site}: particles >=1um on the face: {n}", n=n)
                if n > self.r.particle_max:
                    self.m.reject_die()
                    raise SequenceAbort("E01", {"n": n, "site": site})
            elif s == State.ALIGN:
                self.m.move_to("stage", z=140.0)
                for attempt in range(FAULT_TABLE["E03"].max_retries + 1):
                    ok, it, res = self.m.align(self.r.align_tol_um, self.r.align_max_iter)
                    self.log("info", f"die {site}: align iter={it} residual={res:.3f} um", iter=it, residual_um=res)
                    if ok:
                        break
                    if attempt < FAULT_TABLE["E03"].max_retries:
                        self.report(SequenceAbort("E03", {"residual_um": res}))
                        self.enter(State.REWORK, f"re-align {attempt + 1}/{FAULT_TABLE['E03'].max_retries}")
                        self.enter(State.ALIGN, f"die {site}")
                else:
                    raise SequenceAbort("E03", {"residual_um": res, "escalated": True})
            elif s == State.BOND:
                if self.qtime() > self.r.qtime_limit_s:
                    raise SequenceAbort("E02", {"qtime_s": round(self.qtime(), 1), "site": site})
                Fmax = self.m.bond(self.r.bond_force_N, self.r.force_ramp_s, self.r.bond_hold_s)
                self.log("info", f"die {site}: bond peak force {Fmax:.3f} N, carrier Q-time {self.qtime():.0f} s",
                         F=Fmax, qtime_s=self.qtime())
                d.update(F=Fmax, qtime_s=round(self.qtime(), 1))
                if Fmax > min(LIMITS.force_max_N, LIMITS.force_trip_factor * self.r.bond_force_N):
                    raise SequenceAbort("E04", {"F": Fmax})
                if Fmax < 0.8 * self.r.bond_force_N:          # Issue #8: a bond that never reached its force is not a pass
                    raise SequenceAbort("E04", {"F": Fmax, "why": "contact force not reached"})
            elif s == State.IR_INSPECT:
                void, ov = self.m.ir_inspect()
                d.update(void_pct=void, overlay_um=ov)
                self.log("info", f"die {site}: IR void {void:.2f} %, overlay {ov:.3f} um", void=void, overlay=ov)
                if void > self.r.void_max_pct or abs(ov) > self.r.overlay_max_um:
                    raise SequenceAbort("E08", {"void": void, "overlay": ov, "site": site})
        d["status"] = "BONDED"
