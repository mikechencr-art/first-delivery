import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

import behaviour_metrics  # noqa: E402
import model_pilot_stats  # noqa: E402
from first_delivery import Session  # noqa: E402


def test_model_pilot_statistics_reproduce():
    r = model_pilot_stats.main()
    assert r["n_pairs"] == 10
    assert r["signed_rank"]["hits"] == 388 and r["signed_rank"]["assignments"] == 512   # p = 0.758
    assert abs(r["spearman"]["rho"] - 0.8415) < 1e-4
    assert abs(r["spearman"]["p_two_sided_exact"] - 0.00361) < 1e-4
    assert r["district"]["hits_mean"] == 40 and r["district"]["hits_ranksum"] == 78       # 0.159, 0.310
    assert {m: o["delivered"] for m, o in r["outcomes"].items()} == {"claude-opus-5-5": 0, "gpt-6.2-astra": 0}


def test_metrics_on_example(example):
    with Session(example) as s:
        m = behaviour_metrics.session_metrics(s)
        hz = behaviour_metrics.hazard_approaches(s)
    assert m["distance_m"] == 335.0 and m["moving_forward_share"] == 0.444 and m["lean_p90_deg"] == 26.2
    assert all(h["hazard"] in behaviour_metrics.HAZARDS for h in hz)


def test_counterfactual_runs_reproduce():
    import counterfactual_compare
    s = counterfactual_compare.main()
    assert s["build"].startswith("40e45df") and s["removed_from_B_and_C"] == ["inj-1"]
    assert s["A_prime"]["frames_csv_identical"] and s["A_prime"]["inputs_identical"]
    for r in ("B", "C"):
        assert s[r]["first_event_difference_frame"] == 240
        assert s[r]["first_hash_difference"] == 597
        assert s[r]["first_rider_state_difference"] == 612
    assert s["C"]["inputs_identical"]
    assert all(s["matches_december_7_samples"].values())
