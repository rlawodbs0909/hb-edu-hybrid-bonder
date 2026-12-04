import numpy as np
import pytest

from hbedu.config import Recipe
from hbedu.control import Aligner, simulate_anneal, simulate_force
from hbedu.sequencer import FAULT_TABLE, Sequencer, State
from hbedu.twin import DigitalTwin

cv2 = pytest.importorskip("cv2")
from hbedu import vision  # noqa: E402


# ------------------------------------------------------------ vision
def test_subpixel_mark_accuracy():
    rng = np.random.default_rng(0)
    t = vision.make_cross_mark()
    errs = []
    for _ in range(40):
        c = rng.uniform(80, 240), rng.uniform(80, 160)
        img = vision.render_mark((240, 320), c, t, rng=rng)
        m = vision.find_mark(img, t)
        errs.append(np.hypot(m.u - c[0], m.v - c[1]))
    assert np.mean(errs) < 0.1, f"mean sub-pixel error {np.mean(errs):.3f} px"


def test_mark_not_found_raises():
    t = vision.make_cross_mark()
    img = np.random.default_rng(1).normal(0, .05, (240, 320)).astype(np.float32)
    with pytest.raises(vision.MarkNotFound):
        vision.find_mark(img, t)


def test_affine_calibration_recovers_scale_and_rotation():
    th = np.deg2rad(0.8)
    A = 0.5 * np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])   # 0.5 um/px, 0.8 deg
    tvec = np.array([-80.0, -60.0])
    cal = vision.calibrate_camera(A, tvec, vision.make_cross_mark())
    assert np.allclose(cal.A, A, atol=2e-3)
    assert cal.rms_um < 0.05


# ------------------------------------------------------------ control
def test_force_loop_meets_kpi():
    r = simulate_force()
    assert r.overshoot_pct < 1.0
    assert r.settle_s < 0.5
    assert r.std_N < 0.01


def test_force_trip_limits_peak():
    r = simulate_force(disturbance_N=8.0, disturbance_t=3.4, trip_N=6.0)
    assert r.tripped
    assert r.F.max() < 20.0                     # never beyond the load-cell range
    assert r.F[-1] < 0.5                        # unloaded after the retract


def test_anneal_overshoot_and_cutoff():
    ok = simulate_anneal()
    assert ok.overshoot_C < 1.0 and not ok.cutoff
    bad = simulate_anneal(fault_at_min=60.0)
    assert bad.cutoff and bad.max_T < 330.0        # software cut-off acts before the 330 C thermal fuse


def test_ewma_learning_reduces_systematic_offset():
    a = Aligner(rng=np.random.default_rng(3))
    first, last = [], []
    for n in range(30):
        ok, it, res, _ = a.align()
        ov = a.bond_overlay(res)
        a.learn(ov[0])
        (first if n < 5 else last if n >= 25 else []).append(ov[0])
    assert abs(np.mean(last)) < abs(np.mean(first))


# ------------------------------------------------------------ cell controller + error handling (behaviour of the process-split stage kept)
def run(*faults):
    tw = DigitalTwin(Recipe(), set(faults))
    s = Sequencer(tw, tw.recipe)
    return s.run(), s


def states(seq):
    return [e.msg[2:].split(" ")[0] for e in seq.events if e.msg.startswith("→ ")]


def test_normal_lot_bonds_every_die_and_anneals_once():
    res, s = run()
    st = states(s)
    assert res["status"] == "PASS" and res["bonded"] == 9
    assert st[-1] == "DONE" and "REWORK" not in st
    assert st.count("PLASMA") == 1 and st.count("ANNEAL") == 1          # batch steps run once per carrier
    assert st.count("BOND") == 9 and st.count("PICK") == 9


def test_tools_run_in_order_a_then_b_then_c():
    res, s = run()
    st = states(s)
    assert st.index("COUPON_CA") < st.index("TRANSFER") < st.index("PICK") < st.index("UNLOAD") < st.index("ANNEAL")


def test_no_wet_plasma_or_heat_step_inside_the_die_cycle():
    from hbedu.sequencer import DIE_CYCLE
    assert [x.value for x in DIE_CYCLE] == ["PICK", "DIE_INSPECT", "ALIGN", "BOND", "IR_INSPECT"]


def test_carrier_qtime_covers_the_last_die():
    res, s = run()
    q = [d["qtime_s"] for d in res["dies"]]
    assert q == sorted(q) and q[-1] < s.r.qtime_limit_s


@pytest.mark.parametrize("fault,status,code", [
    ("force", "FAULT", "E04"), ("overtemp", "FAULT", "E06"), ("estop", "FAULT", "E07"), ("door", "HOLD", "E05"),
])
def test_machine_faults_stop_the_sequence(fault, status, code):
    res, s = run(fault)
    assert res["status"] == status and res["code"] == code
    assert states(s)[-1] == "FAULT"


def test_bad_coupon_holds_the_carrier_at_the_prep_station():
    res, s = run("coupon")
    assert res["status"] == "HOLD" and res["code"] == "E09" and res["tool"] == "A"
    assert "TRANSFER" not in states(s) and "PICK" not in states(s)


def test_particle_on_a_die_face_rejects_only_that_die():
    res, s = run("particle")
    assert res["status"] == "PARTIAL" and res["bonded"] == 8
    assert res["dies"][2]["status"] == "REJECT_E01"
    assert states(s).count("PRECLEAN") == 1                  # the bonder does not wash: no trip back to tool A


def test_qtime_overrun_sends_the_carrier_back_for_reactivation():
    res, s = run("qtime")
    st = states(s)
    assert res["status"] == "PASS" and res["bonded"] == 9
    assert st.count("PLASMA") == 2 and "REWORK" in st
    assert st.index("REWORK") < len(st) - 1 - st[::-1].index("PLASMA")


def test_alignment_retry_then_continue():
    res, s = run("align")
    st = states(s)
    assert res["status"] == "PASS" and "REWORK" in st


def test_bond_without_contact_is_a_fault(monkeypatch):
    tw = DigitalTwin(Recipe(), set())
    monkeypatch.setattr(tw, "bond", lambda *a: 0.0)          # regression for issue #8 (0 N logged as a pass)
    res = Sequencer(tw, tw.recipe).run()
    assert res["status"] == "FAULT" and res["code"] == "E04"


def test_ir_reject_marks_one_die_and_still_anneals_the_wafer():
    res, s = run("void")
    assert res["status"] == "PARTIAL" and res["dies"][3]["status"] == "REJECT_E08"
    assert "ANNEAL" in states(s)


def test_recipe_validation_refuses_values_outside_the_hardware_limit():
    for bad in (dict(bond_force_N=30), dict(anneal_T_C=450), dict(oven_batch=8), dict(plasma_power_W=-5), dict(robot_speed_pct=120)):
        with pytest.raises(ValueError):
            Recipe(**bad).validate()
    Recipe(anneal_T_C=350).validate()          # inside the hardware limit: accepted, handled at run time (E06)


def test_fault_table_complete():
    assert sorted(FAULT_TABLE) == [f"E0{i}" for i in range(1, 10)] + ["E10", "E12", "E14", "E15", "E16", "E17", "E18", "E19"]


def test_stations_match_cad():
    import importlib.util, pathlib, sys
    cad_dir = pathlib.Path(__file__).resolve().parents[2] / "hardware/cad"
    sys.path.insert(0, str(cad_dir))
    spec = importlib.util.spec_from_file_location("cad", cad_dir / "hbedu_v3_cad.py"); cad = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cad)
    from hbedu.config import STATIONS
    for k, v in cad.STATIONS.items():
        assert np.allclose(STATIONS[k], v), k
    assert np.allclose(STATIONS["home"], cad.HOME)
    from hbedu.config import ROBOT_STATIONS
    for k, v in cad.RS.items():
        assert np.allclose(ROBOT_STATIONS[k][:3], v[:3]) and ROBOT_STATIONS[k][3] == v[3], k


# ------------------------------------------------------------ v3: recipe variables, process windows, self-correction
from hbedu import process  # noqa: E402
from hbedu.config import PARAMS  # noqa: E402


def run_recipe(**kw):
    r = Recipe(**kw)
    tw = DigitalTwin(r, set())
    s = Sequencer(tw, r)
    res = s.run()
    codes = [e.msg.split()[0] for e in s.events if e.kind != "info" and e.msg[:1] == "E"]
    return res, s, codes, tw


def test_every_parameter_has_window_inside_its_hardware_limit_and_default_inside_window():
    d = Recipe()
    for p in PARAMS:
        assert p.hw_min <= p.lo <= p.hi <= p.hw_max, p.key
        assert p.lo <= getattr(d, p.key) <= p.hi, p.key
    assert Recipe().check() == []


def test_check_lists_each_out_of_window_variable_with_its_code():
    dv = {d.key: d for d in Recipe(plasma_power_W=40, bond_force_N=7, anneal_ramp_C_per_min=20).check()}
    assert dv["plasma_power_W"].code == "E09" and dv["plasma_power_W"].side == "low"
    assert dv["bond_force_N"].code == "E04" and dv["anneal_ramp_C_per_min"].code == "E16"


def test_default_models_reproduce_the_reference_numbers():
    assert abs(process.contact_angle_deg(100, 60, 20, 120) - 4.1) < 0.05
    assert not process.ir_result(1, 2.0, 5, 1.0, 0.3).fail and process.particle_sites(180) == []


def test_weak_plasma_holds_then_controller_restores_defaults_and_reactivates():
    res, s, codes, _ = run_recipe(plasma_power_W=40)
    assert codes.count("E09") >= 1 and res["status"] == "PASS"
    assert res["corrections"][0]["new"] == {"plasma_power_W": 100.0}
    assert [e.msg.split()[1] for e in s.events if e.msg.startswith("→ ")].count("PLASMA") == 2


def test_short_rinse_leaves_particles_and_rejects_those_dies_only():
    res, s, codes, _ = run_recipe(preclean_s=60)
    assert [d["site"] for d in res["dies"] if d["status"] == "REJECT_E01"] == [3, 6, 8]


def test_slow_dry_is_extended_and_fast_dry_is_clamped():
    assert "E10" in run_recipe(spin_dry_rpm=1000)[2]
    res, s, codes, _ = run_recipe(spin_dry_rpm=3200)
    assert "E12" in codes and res["status"] == "PASS"


def test_high_pressure_fails_to_strike_then_repumps():
    res, s, codes, _ = run_recipe(plasma_Pa=150)
    assert "E14" in codes and res["status"] == "PASS" and res["recipe_used"]["plasma_Pa"] == 20.0


def test_fast_robot_slips_once_then_runs_at_half_speed():
    res, s, codes, _ = run_recipe(robot_speed_pct=95)
    assert codes.count("E18") == 1 and res["recipe_used"]["robot_speed_pct"] == 50.0


def test_long_wait_breaks_qtime_and_rework_gets_priority():
    res, s, codes, _ = run_recipe(bonder_wait_min=50)
    assert "E02" in codes and res["status"] == "PASS" and res["recipe_used"]["bonder_wait_min"] == 0.0


def test_force_above_6N_scraps_one_die_and_restores_2N():
    res, s, codes, _ = run_recipe(bond_force_N=7)
    assert res["dies"][0]["status"] == "SCRAP_E04" and res["bonded"] == 8
    assert res["recipe_used"]["bond_force_N"] == 2.0


def test_force_between_4_and_6N_cracks_some_dies():
    res, s, codes, _ = run_recipe(bond_force_N=5)
    assert any(d.get("crack") for d in res["dies"])


@pytest.mark.parametrize("kw,key", [(dict(bond_force_N=0.8), "bond_force_N"), (dict(align_tol_um=0.9), "align_tol_um"),
                                    (dict(bond_hold_s=0), "bond_hold_s")])
def test_two_recipe_caused_ir_rejects_stop_the_bonder_and_fix_the_cause(kw, key):
    res, s, codes, _ = run_recipe(**kw)
    assert "E19" in codes and res["bonded"] == 7
    assert res["corrections"][-1]["code"] == "E19" and key in res["corrections"][-1]["new"]


def test_too_tight_alignment_tolerance_realigns_every_die():
    res, s, codes, _ = run_recipe(align_tol_um=0.1)
    assert codes.count("E03") == 9 and res["status"] == "PASS"


def test_oven_setpoint_above_cutoff_trips_then_reruns_at_300():
    res, s, codes, _ = run_recipe(anneal_T_C=360)
    assert "E06" in codes and res["status"] == "PASS" and res["recipe_used"]["anneal_T_C"] == 300.0


def test_weak_anneal_adds_a_second_anneal():
    res, s, codes, _ = run_recipe(anneal_T_C=220)
    st = [e.msg.split()[1] for e in s.events if e.msg.startswith("→ ")]
    assert "E15" in codes and st.count("ANNEAL") == 2


def test_fast_ramp_and_low_n2_are_corrected_by_the_oven_controller():
    res, s, codes, tw = run_recipe(anneal_ramp_C_per_min=20, oven_n2_lpm=5)
    assert "E16" in codes and "E17" in codes and res["status"] == "PASS"


def test_robot_paths_are_collision_free():
    """Every robot transfer of a lot (doors, pins, SRD lid, parked flipper as the controller sets them): no clash."""
    import importlib, pathlib, sys
    cad_dir = pathlib.Path(__file__).resolve().parents[2] / "hardware/cad"
    sys.path.insert(0, str(cad_dir))
    rc = importlib.import_module("hbedu_robot_check")
    assert rc.run("hbedu_v3_cad", verbose=False, dt=0.25) == {}
