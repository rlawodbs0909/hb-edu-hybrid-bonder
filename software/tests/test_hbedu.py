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


# ------------------------------------------------------------ sequencer + error handling
def run(*faults):
    tw = DigitalTwin(Recipe(), set(faults))
    s = Sequencer(tw, tw.recipe)
    return s.run(), s


def states(seq):
    return [e.msg[2:] for e in seq.events if e.msg.startswith("→ ")]


def test_normal_cycle_passes():
    res, s = run()
    assert res["status"] == "PASS"
    assert states(s)[-1] == "DONE"
    assert "REWORK" not in states(s)


@pytest.mark.parametrize("fault,status,code", [
    ("force", "FAULT", "E04"), ("overtemp", "FAULT", "E06"), ("estop", "FAULT", "E07"), ("door", "HOLD", "E05"),
])
def test_machine_faults_stop_the_sequence(fault, status, code):
    res, s = run(fault)
    assert res["status"] == status and res["code"] == code
    assert states(s)[-1] == "FAULT"


@pytest.mark.parametrize("fault,back", [("particle", "PARTICLE"), ("qtime", "PLASMA"), ("align", "ALIGN")])
def test_process_deviations_are_reworked(fault, back):
    res, s = run(fault)
    st = states(s)
    assert res["status"] == "PASS"
    i = st.index("REWORK")
    assert back in st[i + 1:]


def test_bond_without_contact_is_a_fault(monkeypatch):
    tw = DigitalTwin(Recipe(), set())
    monkeypatch.setattr(tw, "bond", lambda *a: 0.0)          # regression for issue #8 (0 N logged as a pass)
    res = Sequencer(tw, tw.recipe).run()
    assert res["status"] == "FAULT" and res["code"] == "E04"


def test_ir_reject_still_anneals_wafer():
    res, s = run("void")
    assert res["status"] == "REJECT"
    assert "ANNEAL" in states(s)


def test_recipe_validation():
    with pytest.raises(ValueError):
        Recipe(bond_force_N=30).validate()
    with pytest.raises(ValueError):
        Recipe(anneal_T_C=350).validate()


def test_fault_table_complete():
    assert sorted(FAULT_TABLE) == [f"E0{i}" for i in range(1, 10)]


# ------------------------------------------------------------ v3 lot qualification
def test_lot_is_qualified_once_before_the_first_die():
    res, s = run()
    st = states(s)
    assert st[:3] == ["INIT", "LOT_QUAL", "PICK"]
    assert res["lot_contact_angle_deg"] <= 10.0
    assert "CONTACT_ANGLE" not in st                      # no destructive measurement on product dies
    s.retries.clear(); res2 = s.run()                        # second die of the same lot: no new QUAL
    assert res2["status"] == "PASS" and states(s).count("LOT_QUAL") == 1


def test_bad_witness_holds_the_lot_before_any_die_is_picked():
    res, s = run("lotca")
    assert res["status"] == "HOLD" and res["code"] == "E09" and res["resume_at"] == "LOT_QUAL"
    assert "PICK" not in states(s)


def test_stations_match_cad():
    import importlib.util, pathlib
    p = pathlib.Path(__file__).resolve().parents[2] / "hardware/cad/hbedu_v3_cad.py"
    spec = importlib.util.spec_from_file_location("cad", p); cad = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cad)
    from hbedu.config import STATIONS
    for k, v in cad.STATIONS.items():
        assert np.allclose(STATIONS[k], v), k
    assert "gonio" not in STATIONS
