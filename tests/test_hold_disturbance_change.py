import runpy
from pathlib import Path

import pytest

from onepiece.cube_scoring import evaluate_cube_records, hold_case_measurements, hold_window
from onepiece.model import canonical_bytes, ref
from onepiece.store import Store

PROJECT = Path(__file__).resolve().parents[1] / "projects/balancing-cube"


@pytest.fixture(scope="module")
def draft():
    import sys
    sys.path.insert(0, str(PROJECT))
    try:
        module = runpy.run_path(str(PROJECT / "propose_hold_disturbance.py"))
    finally:
        sys.path.pop(0)
    history = module["load_records"](PROJECT / "store")
    change = next(r for r in history if (r["id"], r["revision"]) == (module["CHANGE"], module["REVISION"]))
    source = next(r for r in history if ref(r) == change["data"]["source_snapshot_ref"])
    assert module["build_request"](source) == change
    assert change["data"]["approval_state"] == "pending_human_review"
    assert not any(ref(r) == change["data"]["preview_snapshot_ref"] for r in history)
    before = canonical_bytes(source)
    rows = module["build_preview"](history)
    Store._check_references(history + rows)
    assert canonical_bytes(source) == before
    snapshot = next(r for r in rows if r["kind"] == "simulation_snapshot")
    assert snapshot["data"]["model"] == source["data"]["model"]
    assert snapshot["data"]["controller"] == source["data"]["controller"]
    assert len(snapshot["data"]["context_refs"]["requirements"]) == len(source["data"]["context_refs"]["requirements"])
    assert source["data"]["contract"]["screening"]["required_duration_s"] == 10
    assert all(r["kind"] != "baseline" for r in rows)
    prior = {c["id"]: c["disturbances"][0] for c in source["data"]["plan"]["validation"]["conditions"]}
    assert change["data"]["disturbance_profiles"] == {key: {**pulse, "start_s": 3.} for key, pulse in prior.items()}
    return snapshot["data"]


def trace(pulses, *, end, period, status="completed", angle=1., before_onset=None):
    rows = [{"time_s": step * period,
             "tilt_total_deg": 9. if before_onset is not None and step * period < before_onset - 1e-8 else angle,
             "pivot_displacement_mm": 1.} for step in range(round(end / period) + 1)]
    return {"disturbances": pulses, "rows": rows,
            "summary": {"status": status, "simulated_duration_s": rows[-1]["time_s"]}}


def test_uses_release_and_both_disturbance_onsets(draft):
    contract = draft["contract"]
    profiles = contract["screening"]["hold_window"]["profiles"]
    period = .015
    for pulses, expected in [([], (0., 3.)), ([profiles["confirm-a"]], (3., 6.)),
                             ([profiles["confirm-b"]], (3., 6.))]:
        start, end = hold_window(contract, pulses, control_period_s=period)
        assert (start, end) == expected
        record = trace(pulses, end=end, period=period, before_onset=start)
        measures = hold_case_measurements(record, contract, control_period_s=period)
        assert measures["interval_complete"]
        assert measures["unsupported_vertex_hold_duration"] == 3
        assert measures["peak_tilt_deg"] == pytest.approx(1)
        assert measures["hold_interval_tilt_rms_deg"] == pytest.approx(1)
        assert evaluate_cube_records([record], draft)["search_status"] == "pass"
    with pytest.raises(ValueError, match="frozen"):
        hold_window(contract, [{**profiles["confirm-a"], "start_s": 2.7}], control_period_s=period)
    with pytest.raises(ValueError, match="exact control ticks"):
        hold_window(contract, [profiles["confirm-b"]], control_period_s=.017)


def test_disturbed_hold_fails_if_support_is_lost_before_or_during_pulse_window(draft):
    contract = draft["contract"]
    period = .015
    pulse = [contract["screening"]["hold_window"]["profiles"]["confirm-a"]]
    for end, expected in [(2., 0.), (3.9, .9), (6., 2.985)]:
        interrupted = trace(pulse, end=end, period=period, status="target_support_interrupted")
        measured = hold_case_measurements(interrupted, contract, control_period_s=period)
        assert not measured["interval_complete"]
        assert measured["unsupported_vertex_hold_duration"] == pytest.approx(expected)
        assert evaluate_cube_records([interrupted], draft)["search_status"] == "fail"


def test_missing_or_incomplete_traces_cannot_establish_hold(draft):
    contract = draft["contract"]
    period = .015
    pulse = [contract["screening"]["hold_window"]["profiles"]["confirm-b"]]
    truncated = trace(pulse, end=5.7, period=period)
    gapped = trace(pulse, end=6., period=period)
    del gapped["rows"][20:25]
    for record in (truncated, gapped):
        assert hold_case_measurements(record, contract, control_period_s=period)["unsupported_vertex_hold_duration"] is None
        assert evaluate_cube_records([record], draft)["search_status"] == "unjudged"
