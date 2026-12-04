"""Cell controller for the HB-EDU v3 automated training cell, with error handling and recipe self-correction.

One lot = one carrier of activated dies = one target wafer. v3 joins the three separate tools of the process-split stage into one cell; the
transfer robot (N2 tunnel, slit doors) moves the carrier and the wafer, nobody carries a pod:

  LP -> A  PRECLEAN (SRD, lid closed) -> PLASMA (valve closed, vacuum) -> HYDRATE -> COUPON_CA
       R   TRANSFER (robot, A -> B) -> LOAD
       B   for every die: PICK -> DIE_INSPECT -> ALIGN -> BOND -> IR_INSPECT
       R   UNLOAD (robot, stage -> oven slot)
       C   ANNEAL (batch oven) -> DONE

Every recipe variable has a hardware limit (Recipe.validate refuses the recipe) and a process window
(config.PARAMS). Outside the window the lot still runs and the controller reacts with a coded event:
  auto   the tool fixes it on its own and logs it (E10, E12, E14, E16, E17, E18)
  error  a deviation the controller must handle (E01, E02, E03, E04, E06, E08, E09, E15, E19); where the cause is
         the recipe, the controller restores the default for the variables that caused it and logs the change
Side states: REWORK (recoverable), FAULT (motion stops, energy removed, operator reset).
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
    TRANSFER = "TRANSFER"          # R  A -> B
    LOAD = "LOAD"                  # B
    PICK = "PICK"                  # B  per die
    DIE_INSPECT = "DIE_INSPECT"    # B  per die
    ALIGN = "ALIGN"                # B  per die
    BOND = "BOND"                  # B  per die
    IR_INSPECT = "IR_INSPECT"      # B  per die
    UNLOAD = "UNLOAD"              # R  B -> C
    ANNEAL = "ANNEAL"              # C
    DONE = "DONE"
    REWORK = "REWORK"
    FAULT = "FAULT"


PREP = [State.PRECLEAN, State.PLASMA, State.HYDRATE, State.COUPON_CA]
DIE_CYCLE = [State.PICK, State.DIE_INSPECT, State.ALIGN, State.BOND, State.IR_INSPECT]      # 5 steps per die
TOOL = {**{s: "A" for s in PREP}, State.TRANSFER: "R", State.LOAD: "B", **{s: "B" for s in DIE_CYCLE},
        State.UNLOAD: "R", State.ANNEAL: "C"}


@dataclass(frozen=True)
class FaultInfo:
    code: str
    title: str
    severity: str            # "reject" (die only) | "auto" | "rework" | "hold" | "fault"
    tool: str
    reaction: str
    recovery: str
    max_retries: int = 0


FAULT_TABLE = {
    "E01": FaultInfo("E01", "다이 면 파티클", "reject", "B", "그 다이를 불량함에 버리고 다음 다이로 (본더에는 물 세정이 없음)",
                     "자동 계속. 헹굼 시간이 범위 밖이면 다음 로트부터 기본값"),
    "E02": FaultInfo("E02", "캐리어 Q-time 초과", "rework", "A/B", "남은 다이 본딩 중단, 로봇이 캐리어를 A로 반송",
                     "A에서 재활성화 1회, 재작업 캐리어는 로봇 우선 배정(대기 0). 재초과 시 남은 다이 폐기", max_retries=1),
    "E03": FaultInfo("E03", "정렬 미수렴", "rework", "B", "피에조 원점 복귀, 마크 재탐색",
                     "ALIGN 재시도(2회), 실패 시 FAULT로 승격", max_retries=2),
    "E04": FaultInfo("E04", "접촉 하중 초과", "fault", "B", "VCM 전류 0, Z축 2 mm 후퇴, 다이 진공 유지",
                     "하드웨어 원인이면 로드셀·평행도 점검 후 리셋. 레시피 하중이 6 N을 넘었으면 그 다이 폐기, 2.0 N 복원 후 계속"),
    "E05": FaultInfo("E05", "본더 도어 열림(인터록)", "hold", "B", "갠트리·로봇 감속 정지, FFU 유지",
                     "도어를 닫고 재개를 누르면 같은 단계부터 계속"),
    "E06": FaultInfo("E06", "오븐 과열", "fault", "C", "히터 SSR·메인 접촉기 차단, N₂ 퍼지 유지",
                     "하드웨어 원인이면 냉각 후 리셋. 레시피 온도가 320 °C를 넘었으면 300 °C로 고쳐 다시"),
    "E07": FaultInfo("E07", "비상정지", "fault", "셀", "안전 릴레이가 로봇·모든 구동 전원 차단(하드와이어)",
                     "E-stop 해제 → 리셋 → 전 축 원점 복귀 후 현재 단계부터"),
    "E08": FaultInfo("E08", "IR 검사 불합격", "reject", "B", "보이드·오버레이·크랙을 기록하고 EWMA 보정값 갱신",
                     "그 다이만 불량 표시, 연속되면 E19"),
    "E09": FaultInfo("E09", "모니터 쿠폰 접촉각 불합격", "hold", "A", "캐리어를 측정대에 보류, 로봇 출하 금지",
                     "레시피 플라즈마·수화 조건이 범위 밖이면 기본값으로 되돌려 재활성화 1회, 아니면 운영자 점검"),
    "E10": FaultInfo("E10", "SRD 건조 부족(물자국)", "auto", "A", "표면 수분 감지 → N₂ 건조 30 s 연장(2000 rpm)", "자동 계속"),
    "E12": FaultInfo("E12", "SRD 과속 설정", "auto", "A", "2500 rpm으로 제한", "자동 계속"),
    "E14": FaultInfo("E14", "플라즈마 점화 실패", "auto", "A", "반사 전력 100 % → 20 Pa로 재배기 후 재점화", "자동 계속"),
    "E15": FaultInfo("E15", "열처리 부족", "rework", "C", "예상 접합 에너지 부족", "기본 조건(300 °C, 120 min)으로 재열처리 1회 추가"),
    "E16": FaultInfo("E16", "승온 속도 과다", "auto", "C", "열충격 방지 → 10 °C/min으로 제한", "자동 계속"),
    "E17": FaultInfo("E17", "오븐 산소 농도 높음", "auto", "C", "승온 보류, N₂ 20 L/min으로 15 min 퍼지", "자동 계속"),
    "E18": FaultInfo("E18", "블레이드 위 미끄럼", "auto", "R", "로봇 정지, 위치 재확인", "이후 이송 50 %로 감속"),
    "E19": FaultInfo("E19", "연속 IR 불합격 (SPC)", "hold", "B", "본딩 중지, 남은 다이 대기",
                     "범위 밖 접합·정렬 조건을 기본값으로 되돌리고 계속. 범위 안이면 운영자 점검"),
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
    def srd(self, rinse_s: float, rpm: float, dry_s: float) -> None: ...
    def surface_dry(self) -> bool: ...
    def plasma(self, power_W: float, pump_s: float, plasma_s: float, vent_s: float, pa: float) -> bool: ...   # False: no strike
    def coupon_contact_angle(self) -> float: ...
    # robot
    def transfer(self, piece: str, src: str, dst: str, speed_pct: float, wait_min: float = 0.0) -> bool: ...  # False: slip
    # tool B
    def load_carrier(self) -> None: ...
    def move_to(self, station: str, z: float | None = None) -> None: ...
    def flip_pick(self, site: int) -> bool: ...
    def count_particles(self) -> int: ...
    def reject_die(self) -> None: ...
    def align(self, tol_um: float, max_iter: int) -> tuple[bool, int, float]: ...
    def bond(self, force_N: float, ramp_s: float, hold_s: float) -> float: ...
    def ir_inspect(self) -> tuple[float, float, bool]: ...
    # tool C
    def oven_purge(self, n2_lpm: float, minutes: float) -> None: ...
    def anneal(self, T_C: float, ramp: float, hold_min: float) -> float: ...
    # safety
    def door_closed(self) -> bool: ...
    def estop_ok(self) -> bool: ...
    def safe_stop(self) -> None: ...
    def now(self) -> float: ...


Machine = Cell


class SequenceAbort(Exception):
    def __init__(self, code: str, data: dict | None = None):
        super().__init__(code)
        self.code = code
        self.data = data or {}


class Sequencer:
    def __init__(self, cell: Cell, recipe: Recipe | None = None, on_event: Callable[[Event], None] | None = None):
        self.m = cell
        self.r0 = recipe or Recipe()
        self.r0.validate()                     # hardware limits: refused before anything moves
        self.r = self.r0.copy()                # working copy: the controller may correct it during the lot
        self.state = State.INIT
        self.events: list[Event] = []
        self.on_event = on_event
        self.retries: dict[str, int] = {}
        self.t_activate: float | None = None
        self.dies: list[dict] = []
        self.corrections: list[dict] = []
        self.result: dict = {}
        self.where = "LP"
        self._e08_run = 0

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

    def note(self, code: str, **data):
        self.report(SequenceAbort(code, data))

    def correct(self, code: str, keys, why: str):
        """Restore recipe variables to their defaults and record the change (recipe change log)."""
        new = self.r.defaults_for(keys)
        old = {k: getattr(self.r, k) for k in keys}
        for k, v in new.items():
            setattr(self.r, k, v)
        self.corrections.append(dict(code=code, old=old, new=new, why=why, t=round(self.m.now(), 1)))
        self.log("warn", f"{code} 컨트롤러 보정: " + ", ".join(f"{k} {old[k]} → {new[k]}" for k in keys) + f" ({why})")

    def stop(self, status: str, code: str, **extra) -> dict:
        self.m.safe_stop()
        self.enter(State.FAULT)
        self.result.update(status=status, code=code, corrections=self.corrections, **extra)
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

    def move(self, piece: str, dst: str, wait_min: float = 0.0):
        ok = self.m.transfer(piece, self.where if piece == "carrier" else "STG", dst, self.r.robot_speed_pct, wait_min)
        if not ok:
            self.note("E18", speed_pct=self.r.robot_speed_pct)
            self.r.robot_speed_pct = LIMITS.robot_safe_pct
        if piece == "carrier":
            self.where = dst

    # ------------------------------------------------------------ lot
    def run(self) -> dict:
        self.enter(State.INIT)
        self.log("info", "recipe", **json.loads(self.r.to_json()))
        for dv in self.r.check():
            self.log("warn", f"레시피 범위 밖: {dv.key}={dv.value} ({dv.side}) → {dv.code or '—'} {dv.effect}",
                     key=dv.key, code=dv.code, severity=dv.severity)
        self.dies = [dict(site=i + 1, status="WAIT") for i in range(self.r.dies_per_carrier)]
        try:
            self.prep_carrier()
        except SequenceAbort as ab:
            self.report(ab)
            return self.stop("HOLD", ab.code, resume_at=State.PLASMA.value, tool="A")
        self.enter(State.TRANSFER, "robot: coupon stage → bonder indexer")
        self.move("carrier", "IND", wait_min=self.r.bonder_wait_min)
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
                        self.enter(State.REWORK, f"robot: carrier → A, re-activate ({n + 1}/{self.r.reactivate_max})")
                        if self.r.bonder_wait_min > 0:
                            self.log("warn", "디스패처: 재작업 캐리어는 로봇 우선 배정 → 대기 0 min")
                            self.r.bonder_wait_min = 0.0
                        self.move("carrier", "PL")
                        self.prep_carrier(rework=True)
                        self.enter(State.TRANSFER, "robot: → bonder")
                        self.move("carrier", "IND")
                        self.enter(State.LOAD)
                        self.m.load_carrier()
                        continue                         # same die again
                    for rest in self.dies[i:]:
                        rest["status"] = "SCRAP_QTIME"
                    break
                if ab.code == "E04" and ab.data.get("recipe"):
                    d["status"] = "SCRAP_E04"            # operator reset; the controller fixes the setpoint
                    self.correct("E04", ["bond_force_N"], "하중 설정이 6 N 한계를 넘음")
                    i += 1
                    continue
                if ab.code == "E19":
                    keys = self.r.out_of_window(["bond_force_N", "bond_hold_s", "align_tol_um"])
                    if not keys:
                        return self.stop("HOLD", "E19", site=d["site"], tool="B")
                    self.correct("E19", keys, "연속 IR 불합격의 원인 변수")
                    self._e08_run = 0
                    i += 1
                    continue
                if info.severity == "reject":
                    d["status"] = "REJECT_" + ab.code
                    i += 1
                    continue
                if info.severity == "hold":
                    return self.stop("HOLD", ab.code, resume_at=self.state.value, site=d["site"], tool="B")
                return self.stop("FAULT", ab.code, site=d["site"], tool=info.tool)

        self.enter(State.UNLOAD, "robot: stage → oven slot 5")
        self.move("wafer", "OVN")
        try:
            Tmax = self.anneal()
        except SequenceAbort as ab:
            self.report(ab)
            return self.stop("FAULT", ab.code, tool="C")
        good = sum(d["status"] == "BONDED" for d in self.dies)
        self.enter(State.DONE)
        self.result.update(status="PASS" if good == len(self.dies) else ("PARTIAL" if good else "SCRAP"),
                           bonded=good, rejected=len(self.dies) - good, anneal_Tmax=Tmax, dies=self.dies,
                           corrections=self.corrections, recipe_used=json.loads(self.r.to_json()))
        return self.result

    # ------------------------------------------------------------ tool A: one batch per carrier
    def srd(self, rinse_s: float):
        rpm = self.r.spin_dry_rpm
        if rpm > LIMITS.dry_rpm_max:
            self.note("E12", rpm=rpm)
            rpm = LIMITS.dry_rpm_max
        self.m.srd(rinse_s, rpm, self.r.spin_dry_s)
        if not self.m.surface_dry():
            self.note("E10", rpm=rpm)
            self.m.srd(0.0, 2000.0, 30.0)

    def prep_carrier(self, rework: bool = False):
        if not rework:
            self.enter(State.PRECLEAN, "robot: LP → SRD, lid closed")
            self.move("carrier", "SRD")
            self.srd(self.r.preclean_s)
        for attempt in range(2):
            self.enter(State.PLASMA, "valve closed")
            self.move("carrier", "PL")
            if not self.m.plasma(self.r.plasma_power_W, self.r.pump_s, self.r.plasma_s, self.r.vent_s, self.r.plasma_Pa):
                self.note("E14", pa=self.r.plasma_Pa)
                self.r.plasma_Pa = 20.0
                self.m.plasma(self.r.plasma_power_W, self.r.pump_s, self.r.plasma_s, self.r.vent_s, self.r.plasma_Pa)
            self.t_activate = self.m.now() - self.r.vent_s          # activation ends before the vent
            self.log("info", "carrier Q-time start (RF off)")
            self.enter(State.HYDRATE)
            self.move("carrier", "SRD")
            self.srd(self.r.hydrate_s)
            self.enter(State.COUPON_CA)
            self.move("carrier", "GO")
            deg = float(self.m.coupon_contact_angle())
            ok = deg <= self.r.contact_angle_max_deg
            self.log("info" if ok else "warn", f"monitor coupon contact angle {deg:.1f} deg", deg=deg)
            self.result["coupon_contact_angle_deg"] = deg
            if ok:
                return
            keys = self.r.out_of_window(["plasma_power_W", "plasma_s", "plasma_Pa", "hydrate_s"])
            if attempt == 0 and keys:
                self.note("E09", deg=deg, max=self.r.contact_angle_max_deg)
                self.correct("E09", keys, "쿠폰 접촉각 불합격의 원인 변수")
                self.enter(State.REWORK, "re-activate with corrected recipe")
                continue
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
                trip = min(LIMITS.force_max_N, LIMITS.force_trip_factor * self.r.bond_force_N, LIMITS.force_trip_N)
                if Fmax > trip:
                    raise SequenceAbort("E04", {"F": Fmax, "recipe": self.r.bond_force_N > LIMITS.force_trip_N})
                if Fmax < 0.8 * self.r.bond_force_N:          # Issue #8: a bond that never reached its force is not a pass
                    raise SequenceAbort("E04", {"F": Fmax, "why": "contact force not reached"})
            elif s == State.IR_INSPECT:
                void, ov, crack = self.m.ir_inspect()
                d.update(void_pct=round(void, 3), overlay_um=round(ov, 3), crack=crack)
                self.log("info", f"die {site}: IR void {void:.2f} %, overlay {ov:.3f} um" + (", crack" if crack else ""),
                         void=void, overlay=ov, crack=crack)
                if void > self.r.void_max_pct or abs(ov) > self.r.overlay_max_um or crack:
                    cause = self.r.out_of_window(["bond_force_N", "bond_hold_s", "align_tol_um", "plasma_power_W", "plasma_s"])
                    self._e08_run = self._e08_run + 1 if cause else 0
                    if self._e08_run >= self.r.spc_consecutive:
                        d["status"] = "REJECT_E08"
                        self.report(SequenceAbort("E08", {"void": void, "overlay": ov, "site": site}))
                        raise SequenceAbort("E19", {"run": self._e08_run, "site": site})
                    raise SequenceAbort("E08", {"void": void, "overlay": ov, "crack": crack, "site": site})
                self._e08_run = 0
        d["status"] = "BONDED"

    # ------------------------------------------------------------ tool C
    def anneal(self) -> float:
        self.enter(State.ANNEAL)
        ramp = self.r.anneal_ramp_C_per_min
        if ramp > LIMITS.anneal_ramp_max:
            self.note("E16", ramp=ramp)
            ramp = self.r.anneal_ramp_C_per_min = LIMITS.anneal_ramp_max
        if self.r.oven_n2_lpm < 10:
            self.note("E17", n2=self.r.oven_n2_lpm)
            self.r.oven_n2_lpm = 20.0
            self.m.oven_purge(20.0, 15.0)
        Tmax = self.m.anneal(self.r.anneal_T_C, ramp, self.r.anneal_hold_min)
        self.log("info", f"anneal max {Tmax:.1f} C", Tmax=Tmax)
        over_set = self.r.anneal_T_C > LIMITS.anneal_T_max_C and Tmax >= LIMITS.anneal_T_max_C - 1.0   # cut-off reached on the ramp
        if Tmax > LIMITS.anneal_T_max_C or over_set:
            if self.r.anneal_T_C <= LIMITS.anneal_T_max_C:
                raise SequenceAbort("E06", {"Tmax": Tmax})          # hardware: SSR stuck on -> operator
            self.note("E06", Tmax=Tmax, setpoint=self.r.anneal_T_C)
            self.correct("E06", ["anneal_T_C"], "설정 온도가 320 °C 차단값을 넘음")
            self.enter(State.ANNEAL, "re-run after cool-down")
            Tmax = self.m.anneal(self.r.anneal_T_C, ramp, self.r.anneal_hold_min)
        if self.r.anneal_T_C < 250 or self.r.anneal_hold_min < 60:
            self.note("E15", T=self.r.anneal_T_C, hold=self.r.anneal_hold_min)
            self.correct("E15", self.r.out_of_window(["anneal_T_C", "anneal_hold_min"]), "열처리 부족")
            self.enter(State.ANNEAL, "re-anneal")
            Tmax = max(Tmax, self.m.anneal(self.r.anneal_T_C, ramp, self.r.anneal_hold_min))
        return Tmax
