"""Tests for dataset provenance, agronomic safety, soil units, and 2026-27 MSP harmonization."""
import json
import os
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from services import (  # noqa: E402
    agmarknet_engine,
    biological_catalog_service,
    field_context,
    pricing_and_soil_engine,
    soil_reference_resolver,
)


def test_field_trials_explicit_synthetic_provenance_and_realism():
    df = pd.read_csv(os.path.join(ROOT, "data", "field_trials.csv"))
    assert len(df) >= 2000
    assert (df["is_synthetic"] == True).all()  # noqa: E712
    assert (df["source_id"] == "SYNTHETIC_AGRONOMIC_SIMULATION").all()
    assert not df["source"].str.contains("ICAR AICRP & Syngenta", case=False, na=False).any()
    assert not df["treatment"].str.contains("CropBio", case=False, na=False).any()

    # Non-positive paired lifts must remain uncensored
    treated = df[df["bio_applied"] == 1]
    assert (treated["yield_difference"] <= 0).sum() > 0

    # Sugarcane annual seasonal rainfall must be physically realistic (> 800 mm)
    sug_rain = df.loc[df["crop"] == "Sugarcane", "cumulative_rainfall_mm"].mean()
    assert sug_rain > 1000.0


def test_model_metrics_reports_within_crop_and_baselines():
    with open(os.path.join(ROOT, "models", "model_metrics.json"), "r", encoding="utf-8") as f:
        m = json.load(f)
    assert m["is_synthetic_training_data"] is True
    assert "mean_within_crop_r2" in m
    assert "Crop_Mean_Baseline" in m["benchmarking_summary"]
    assert "Log_Ridge" in m["benchmarking_summary"]
    assert len(m["per_crop_test"]) == 12
    assert m["mean_within_crop_r2"] > m["benchmarking_summary"]["Crop_Mean_Baseline"]["mean_within_crop_r2"]


def test_regulatory_safety_and_catalog_accuracy():
    with open(os.path.join(ROOT, "data", "tnau", "diseases.json"), "r", encoding="utf-8") as f:
        raw_dis = f.read()
    # Cotton Bacterial Blight advisory must exclude active Streptocycline recommendation
    diseases = json.loads(raw_dis)
    cotton_blight = next(d for d in diseases if d["disease_id"] == "D_COT_BLIGHT")
    assert "Streptocycline @" not in cotton_blight["chemical_control"]
    assert "phased-out" in cotton_blight["chemical_control"] or "phase-out" in cotton_blight["chemical_control"]

    prods = biological_catalog_service.get_all_products()
    names = {p.product_name for p in prods}
    assert "Syngenta CropBio+®" not in names
    taegro = next(p for p in prods if "Taegro" in p.product_name)
    assert "19204" in taegro.restrictions
    assert "NOT CIBRC-registered in India" in taegro.restrictions


def test_soil_units_harmonized_across_engines():
    # Elemental Olsen P cutoff is 10 / 25 kg/ha; Potassium cutoff is 110 / 280 kg/ha
    p_low = soil_reference_resolver.evaluate_soil_status("Phosphorus (P)", 8.5, crop="Soybean")
    p_med = soil_reference_resolver.evaluate_soil_status("Phosphorus (P)", 16.4, crop="Soybean")
    assert "Deficient" in p_low["status"]
    assert "Medium" in p_med["status"]

    k_low = soil_reference_resolver.evaluate_soil_status("Potassium (K)", 95.0, crop="Cotton")
    k_med = soil_reference_resolver.evaluate_soil_status("Potassium (K)", 180.0, crop="Cotton")
    assert "Deficient" in k_low["status"]
    assert "Medium" in k_med["status"]

    card_html = pricing_and_soil_engine.render_smart_npk_card(n_curr=140.0, p_curr=16.4, k_curr=345.0, crop="Soybean")
    assert "Optimal (16.4)" in card_html
    assert "Optimal (335)" not in card_html


def test_msp_2026_27_and_field_seasons_consistent():
    soy_pricing = pricing_and_soil_engine.calculate_algorithmic_market_pricing("Soybean")
    assert soy_pricing["base_msp"] == 5708.0
    sug_pricing = pricing_and_soil_engine.calculate_algorithmic_market_pricing("Sugarcane")
    assert sug_pricing["base_msp"] == 365.0

    ag_soy = agmarknet_engine.get_mandi_intelligence_for_crop("Soybean")
    assert ag_soy["msp"] == 5708.0
    assert "SNAPSHOT ARCHIVE" in ag_soy["status"]

    gnd_ctx = field_context.build_field_context(
        region="Gujarat & Saurashtra Plain",
        crop="Groundnut (Peanut)",
        lat=22.3,
        lon=70.8,
        location_name="Rajkot",
        ow_live={"temp_c": 30.0},
        shc_data={},
        mandi_info={"realizable_price": 7517.0, "msp": 7517.0},
    )
    assert gnd_ctx.season == "Kharif"

    sug_ctx = field_context.build_field_context(
        region="Maharashtra & Vidarbha (Deccan)",
        crop="Sugarcane",
        lat=18.52,
        lon=73.85,
        location_name="Pune",
        ow_live={"temp_c": 29.0},
        shc_data={},
        mandi_info={"realizable_price": 365.0, "msp": 365.0},
        bio_product="Syngenta Quantis (Biostimulant)",
        peak_ndvi=0.68,
        satellite_source="Synthetic Canopy Baseline (0.68 Nominal; No Live Sentinel-2 Token)",
    )
    assert sug_ctx.season == "Annual"
    assert sug_ctx.peak_ndvi == 0.68
    assert "Synthetic" in sug_ctx.satellite_source
