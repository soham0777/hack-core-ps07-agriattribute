"""Tests for Cross-Fitted AIPW + Log-Scale T-Learner Causal Inference Engine."""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from services import causal_engine, decision_simulator  # noqa: E402
from services.field_context import build_field_context  # noqa: E402


def test_causal_artifacts_load_and_diagnostics():
    art = causal_engine.load_causal_artifacts()
    gs = art["global_summary"]
    assert gs["n_experiments_clusters"] >= 800
    assert gs["aipw_ate_ci95"][0] < gs["aipw_ate_q_acre"] < gs["aipw_ate_ci95"][1]
    assert gs["overlap_fraction_01_09"] >= 0.90
    assert gs["overall_e_value"] > 1.0
    assert art["is_synthetic"] is True


def test_estimate_field_cate_confidence_interval_and_stress_response():
    low_stress_ctx = build_field_context(
        region="Maharashtra & Vidarbha (Deccan)",
        crop="Soybean",
        lat=21.15,
        lon=79.09,
        location_name="Nagpur",
        ow_live={"temp_c": 27.0, "season_heat_stress_days": 0},
        shc_data={},
        mandi_info={"realizable_price": 5708.0, "msp": 5708.0},
    )
    high_stress_ctx = build_field_context(
        region="Maharashtra & Vidarbha (Deccan)",
        crop="Soybean",
        lat=21.15,
        lon=79.09,
        location_name="Nagpur",
        ow_live={"temp_c": 37.5, "season_heat_stress_days": 9},
        shc_data={},
        mandi_info={"realizable_price": 5708.0, "msp": 5708.0},
    )

    low_res = causal_engine.estimate_field_cate(low_stress_ctx)
    high_res = causal_engine.estimate_field_cate(high_stress_ctx)

    assert low_res["cate_ci95_low_q_acre"] < low_res["cate_q_acre"] < low_res["cate_ci95_high_q_acre"]
    assert high_res["cate_ci95_low_q_acre"] < high_res["cate_q_acre"] < high_res["cate_ci95_high_q_acre"]
    assert high_res["cate_pct_lift"] > low_res["cate_pct_lift"]
    assert high_res["positivity_status"] == "STRONG_OVERLAP"
    assert high_res["is_synthetic_benchmark"] is True


def test_ood_warning_triggers_on_extreme_environment():
    extreme_ctx = build_field_context(
        region="Maharashtra & Vidarbha (Deccan)",
        crop="Soybean",
        lat=21.15,
        lon=79.09,
        location_name="Nagpur",
        ow_live={"temp_c": 46.0, "season_heat_stress_days": 22, "season_rainfall_mm": 12.0},
        shc_data={},
        mandi_info={"realizable_price": 5708.0, "msp": 5708.0},
    )
    warnings = causal_engine.check_field_ood(extreme_ctx)
    flagged = {w["feature"] for w in warnings}
    assert "avg_temperature_c" in flagged
    assert "cumulative_rainfall_mm" in flagged


def test_simulate_5_scenarios_exposes_causal_analysis():
    model = decision_simulator.load_production_yield_model(os.path.join(ROOT, "models", "model.pkl"))
    ctx = build_field_context(
        region="Maharashtra & Vidarbha (Deccan)",
        crop="Cotton",
        lat=21.15,
        lon=79.09,
        location_name="Nagpur",
        ow_live={"temp_c": 33.5},
        shc_data={},
        mandi_info={"realizable_price": 8267.0, "msp": 8267.0},
    )
    sim = decision_simulator.simulate_5_scenarios(ctx, model)
    assert "causal_analysis" in sim
    assert "cate_q_acre" in sim["causal_analysis"]
    assert isinstance(sim["ood_warnings"], list)


def test_yield_model_loader_recovers_from_incompatible_pickle(tmp_path):
    broken_pkl = tmp_path / "broken_model.pkl"
    broken_pkl.write_bytes(b"corrupt-or-incompatible-sklearn-pickle")
    model = decision_simulator.load_production_yield_model(
        model_path=str(broken_pkl),
        trials_csv=os.path.join(ROOT, "data", "field_trials.csv"),
    )
    assert hasattr(model, "predict")
    ctx = build_field_context(
        region="Maharashtra & Vidarbha (Deccan)",
        crop="Soybean",
        lat=21.15,
        lon=79.09,
        location_name="Nagpur",
        ow_live={"temp_c": 30.0},
        shc_data={},
        mandi_info={"realizable_price": 5708.0, "msp": 5708.0},
    )
    X_row = ctx.to_feature_dataframe()
    pred = float(model.predict(X_row)[0])
    assert 5.0 < pred < 45.0
