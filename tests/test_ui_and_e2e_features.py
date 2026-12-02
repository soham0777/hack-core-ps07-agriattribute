"""End-to-end UI, functional parity, export, and bug-regression tests."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from services import (  # noqa: E402
    annam_mcii_service,
    biological_catalog_service,
    biological_match_engine,
    cost_of_cultivation_service,
    field_context,
    gemini_service,
    management_engine,
    openweather_service,
    pricing_and_soil_engine,
    soil_reference_resolver,
    supabase_client,
)


def test_soil_resolver_no_nested_parentheses_and_clean_olsen_p():
    p_med = soil_reference_resolver.evaluate_soil_status("Phosphorus (P)", 15.2, crop="Soybean")
    n_low = soil_reference_resolver.evaluate_soil_status("Nitrogen (N)", 132.0, crop="Soybean")
    ph_opt = soil_reference_resolver.evaluate_soil_status("Soil pH", 7.7, crop="Soybean")
    assert p_med["status"] == "Medium"
    assert n_low["status"] == "Deficient"
    assert ph_opt["status"] == "Optimal / Neutral"
    assert "(" not in p_med["status"]
    assert "(" not in n_low["status"]


def test_pricing_cockpit_ph_77_consistent_and_donut_grid_layout():
    html_cockpit = pricing_and_soil_engine.render_actionable_agronomy_cockpit(
        n_curr=138.0, p_curr=15.2, k_curr=345.0, zn_curr=0.45, b_curr=0.38, ph_curr=7.7, oc_curr=0.52, net_profit=3543.0
    )
    assert "Optimal / Neutral" in html_cockpit
    assert "+38% Bioavailability" not in html_cockpit

    cfg = pricing_and_soil_engine.get_shc_parameter_card_config(
        "Nitrogen (N)",
        {"val": 138, "unit": "kg/ha", "status": "Deficient", "benchmark": "280 - 560"},
        "Maharashtra & Vidarbha (Deccan)",
    )
    donut_html = pricing_and_soil_engine.render_shc_donut_html(cfg)
    assert "grid-template-columns:repeat(3, minmax(0, 1fr))" in donut_html


def test_gemini_context_uses_elemental_olsen_p_and_k_and_offline_fallback():
    prompt_ctx = gemini_service.build_context_block({
        "crop": "Soybean",
        "phosphorus": 15.2,
        "potassium": 180.0,
        "nitrogen": 138.0,
    })
    assert "MEDIUM ✅ (10-25 Olsen P)" in prompt_ctx
    assert "MEDIUM ✅ (110-280 K)" in prompt_ctx
    assert "<23 kg/ha" not in prompt_ctx

    fb = gemini_service.generate_domain_expert_fallback(
        "Should I spray Quantis today?",
        language="English",
        context_info={"crop": "Soybean", "product": "Quantis", "nitrogen": 138, "mandi_spot": 5708},
    )
    assert isinstance(fb, str) and len(fb) > 40


def test_management_engine_avoids_duplicate_brand_and_static_9000_claim():
    ctx = field_context.build_field_context(
        region="Maharashtra & Vidarbha (Deccan)",
        crop="Soybean",
        lat=18.52,
        lon=73.85,
        location_name="Pune",
        ow_live={"temp_c": 29.0},
        shc_data={},
        mandi_info={"realizable_price": 5708.0, "msp": 5708.0},
        bio_product="Syngenta Quantis",
    )
    prof = management_engine.ManagementProfile(
        field_id="TEST_01",
        crop="Soybean",
        season="Kharif",
        irrigation_method="Sprinkler",
        irrigation_source="Borewell",
        irrigation_frequency_days=7,
        last_irrigation_days_ago=2,
        irrigation_adequacy="Optimal (Adequate Moisture)",
        fertilizer_npk_ratio_pct=100,
        n_applied_kg_acre=24.0,
        p_applied_kg_acre=24.0,
        k_applied_kg_acre=16.0,
        fertilizer_timing="Split",
        organic_manure_t_acre=2.5,
        organic_manure_type="FYM",
        protection_practice="IPM",
        pesticide_applied=True,
        pesticide_product="Systemic",
        protection_timing="Prophylactic",
        target_pest_disease="Soybean Rust",
        sowing_date_str="2026-06-25",
        seed_variety_type="Certified",
        seed_rate_kg_acre=25.0,
        row_spacing_cm=45.0,
        plant_spacing_cm=5.0,
        establishment_method="Direct Sowing",
        tillage_type="Minimum",
        weed_management="Integrated",
        mechanization_level="Tractor",
        bio_product="Syngenta Quantis",
        bio_dosage_l_acre=0.8,
        bio_crop_stage=ctx.crop_stage,
        bio_applications_count=1,
        bio_application_date="2026-07-20",
        bio_application_timing="Optimal",
    )
    q = management_engine.calculate_management_quality_score(prof)
    inter = management_engine.evaluate_management_biological_interaction(prof, q)
    gaps = management_engine.get_management_improvement_advisory(prof)
    joined_txt = " ".join(inter["bullet_points"] + [g["model_derived_effect"] + " " + g["recommended_practice"] for g in gaps])
    assert "Syngenta Syngenta" not in joined_txt
    assert "9,000 to" not in joined_txt


def test_biological_catalog_count_and_indian_priority():
    prods = biological_catalog_service.get_all_products()
    assert len(prods) == 18
    ctx = field_context.build_field_context(
        region="Maharashtra & Vidarbha (Deccan)",
        crop="Soybean",
        lat=18.52,
        lon=73.85,
        location_name="Pune",
        ow_live={"temp_c": 34.0, "season_heat_stress_days": 5},
        shc_data={},
        mandi_info={"realizable_price": 5708.0, "msp": 5708.0},
    )
    top3 = biological_match_engine.get_top_field_matches(ctx, disease_risk_pct=25.0, top_n=3)
    assert len(top3) == 3
    top_names = [m.product.product_name for m in top3]
    assert any("Quantis" in n or "Isabion" in n for n in top_names)


def test_mcii_nearest_station_matches_pune_instead_of_up():
    stations = annam_mcii_service.get_mcii_stations()
    assert len(stations) > 0
    # Nearest station to Pune (18.5204, 73.8567) should not mis-default to Lalitpur Uttar Pradesh
    nearest_pune = min(
        stations,
        key=lambda s: ((s.get("latitude") or 0) - 18.5204) ** 2 + ((s.get("longitude") or 0) - 73.8567) ** 2
        if (s.get("latitude") or 0) > 0
        else 9999.0,
    )
    assert nearest_pune["state"] != "Uttar Pradesh"
    # Nearest station to Ludhiana (30.9010, 75.8573) should resolve to Punjab
    nearest_pb = min(
        stations,
        key=lambda s: ((s.get("latitude") or 0) - 30.9010) ** 2 + ((s.get("longitude") or 0) - 75.8573) ** 2
        if (s.get("latitude") or 0) > 0
        else 9999.0,
    )
    assert nearest_pb["state"] == "Punjab"


def test_exports_and_weather_end_to_end():
    xlsx = supabase_client.generate_farm_memory_excel_bytes()
    assert isinstance(xlsx, (bytes, bytearray)) and len(xlsx) > 500
    csv_j = supabase_client.generate_farm_memory_csv_bytes("journal")
    assert "Crop" in csv_j or "crop_type" in csv_j
    kcc = supabase_client.generate_kcc_certificate_text({
        "region": "Maharashtra & Vidarbha (Deccan)",
        "crop_type": "Soybean",
        "product_applied": "Syngenta Quantis",
        "dosage_l_acre": 0.8,
        "yield_actual_q_acre": 11.6,
        "bio_attributed_lift": 0.95,
        "net_profit_rs": 3543.0,
    })
    assert "Soybean" in kcc and "KCC" in kcc

    ow_cur = openweather_service.fetch_live_current_weather(18.5204, 73.8567)
    ow_fc = openweather_service.fetch_live_5day_forecast(18.5204, 73.8567)
    assert "temp_c" in ow_cur and len(ow_fc) == 5

    # CACP compute cost concepts must be internally consistent
    concepts = cost_of_cultivation_service.compute_cost_concepts({
        "casual_labour": 3000.0,
        "family_labour": 2000.0,
        "fertilisers": 1500.0,
        "rental_owned_land": 4000.0,
    })
    assert concepts["cost_a2"] == 4500.0
    assert concepts["cost_a2_fl"] == 6500.0
    assert concepts["cost_c2"] == 10500.0


def test_apptest_controls_switch_cleanly_without_copy_defects():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=90).run()
    assert len(at.exception) == 0
    # Verify all 9 tabs render cleanly and fit with updated nav labels
    assert len(at.tabs) >= 9
    rendered_text = "\n".join([m.value for m in at.markdown])
    for forbidden in ["Arrival::", "72h::", "Syngenta Syngenta", "9,000 to ₹18,000", "📚 📚", "19 Products", "🌾 🌱"]:
        assert forbidden not in rendered_text

    # Switch Belt selectbox (index 1) -> Punjab & Haryana (verifies zero rerun ping-pong with Hub selector)
    at.selectbox[1].set_value("Punjab & Haryana (Indo-Gangetic)").run()
    assert len(at.exception) == 0
    assert at.session_state["selected_region"] == "Punjab & Haryana (Indo-Gangetic)"
    assert at.session_state["farm_location_name"] == "Ludhiana"

    # Switch Agri Hub selectbox (index 2) -> Coimbatore (shifts Belt automatically without loop)
    at.selectbox[2].set_value("Coimbatore (TN)").run()
    assert len(at.exception) == 0
    assert at.session_state["farm_location_name"] == "Coimbatore"
    assert at.session_state["selected_region"] == "Karnataka & Tamil Nadu"

    # Switch Language selectbox (index 0) -> Marathi
    at.selectbox[0].set_value("Marathi (मराठी)").run()
    assert len(at.exception) == 0


def test_packshot_thumbnails_compact_and_pyarrow_mcii_localization_integrity():
    import pyarrow as pa
    from services import biological_catalog_service, localization

    # 1. Packshot thumbnail generator avoids multi-MB WebSocket bloat while preserving valid Data URIs
    products = biological_catalog_service.get_all_products()
    assert len(products) == 18
    total_bytes = 0
    for prod in products:
        path = biological_catalog_service.get_verified_image_path(prod)
        uri = biological_catalog_service.get_packshot_thumbnail_data_uri(path, max_px=240)
        assert uri.startswith("data:image/"), f"Missing image URI for {prod.product_name}"
        assert not uri.startswith("data:image/png;base64,data:"), "Double data URI prefix detected"
        assert len(uri) < 150_000, f"Thumbnail too large for {prod.product_name}: {len(uri)} bytes"
        total_bytes += len(uri)
    assert total_bytes < 1_200_000

    # 2. ManagementProfile DataFrame serializes cleanly to PyArrow without mixed-type ArrowTypeError
    prof = management_engine.ManagementProfile("F1", "Soybean", "Kharif")
    df = prof.to_dataframe()
    tbl = pa.Table.from_pandas(df)
    assert tbl.num_rows == len(df)

    # 3. MCII station IDs are globally unique across all 327 stations (no DeviceId #1 collision)
    stations = annam_mcii_service.get_mcii_stations()
    station_ids = [s["station_id"] for s in stations]
    assert len(station_ids) == len(set(station_ids))
    dev_ones = [s for s in stations if str(s.get("device_number")) == "1"]
    if len(dev_ones) >= 2:
        assert dev_ones[0]["station_id"] != dev_ones[1]["station_id"]
        map_pts = annam_mcii_service.get_station_map_data()
        assert all("dev_num" in pt for pt in map_pts)

    # 4. Sub-tab keys exist cleanly across all 9 languages
    sub_keys = ["sub_crops", "sub_mandi", "sub_mcii", "sub_cockpit", "sub_leafvision", "sub_memory"]
    for lang_name, code in localization.LANG_MAP.items():
        d = localization.TRANSLATIONS[code]
        for k in sub_keys:
            assert k in d and d[k].strip(), f"Missing {k} for {lang_name} ({code})"
        assert "{count}" in d["sub_mcii"]

    # 5. All GitHub README SVG visuals are valid well-formed XML
    import glob
    import xml.etree.ElementTree as ET

    svg_files = sorted(glob.glob(os.path.join(ROOT, "docs", "assets", "*.svg")))
    assert len(svg_files) >= 3
    for svg_path in svg_files:
        ET.parse(svg_path)

