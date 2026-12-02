"""Tests for LeafVision OOD/CAM integrity and web security protections (XSS, XSRF, key isolation)."""
import configparser
import os
import sys

import numpy as np
import pytest
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from services import gemini_service, interactive_map_service, leafvision_engine  # noqa: E402


def test_leafvision_rejects_non_leaf_packshot_and_blank_images():
    lv = leafvision_engine.get_leafvision_engine()

    # Quantis bottle/card image must be rejected as OOD rather than misclassified as healthy Soybean
    packshot = os.path.join(ROOT, "assets", "biologicals", "syngenta", "quantis", "quantis_packshot_clean.png")
    res_pkg = lv.analyze_leaf_sample(packshot, active_field_crop="Soybean")
    assert res_pkg["status"] == "OOD_Rejected"

    # Pure white / text-like non-foliar image must be rejected cleanly
    white_img = Image.fromarray(np.full((224, 224, 3), 245, dtype=np.uint8))
    res_blank = lv.analyze_leaf_sample(white_img, active_field_crop="Soybean")
    assert res_blank["status"] == "OOD_Rejected"


def test_leafvision_accepts_leaf_sample_without_1_5x_inflation_or_filename_cheating():
    lv = leafvision_engine.get_leafvision_engine()
    sample = os.path.join(ROOT, "assets", "leaf_samples", "cotton_bacterial_blight.jpg")

    # Even when cotton filename is provided, active_field_crop='Soybean' must NOT read the filename
    res = lv.analyze_leaf_sample(sample, active_field_crop="Soybean")
    assert res["status"] == "Success"
    assert res["detected_crop"] == "Soybean"
    assert res["lesion_surface_area_pct"] == pytest.approx(
        min(100.0, res["necrotic_area_pct"] + res["chlorotic_area_pct"]),
        abs=0.11,
    )
    assert res["inference_time_ms"] > 0


def test_interactive_map_html_never_leaks_api_keys(monkeypatch):
    monkeypatch.setenv("OPENWEATHER_API_KEY", "SECRET_LEAK_TEST_TOKEN_1234567890AB")
    monkeypatch.setenv("OPENWEATHER_MAPS_KEY", "SECRET_LEAK_TEST_TOKEN_1234567890AB")
    html = interactive_map_service.generate_interactive_weather_map_html(lat=21.14, lon=79.08)
    assert "SECRET_LEAK_TEST_TOKEN_1234567890AB" not in html
    assert "appid=" not in html
    assert "api.open-meteo.com" in html


def test_streamlit_security_config_enabled():
    cfg = configparser.ConfigParser()
    cfg.read(os.path.join(ROOT, ".streamlit", "config.toml"), encoding="utf-8")
    assert cfg.getboolean("server", "enableXsrfProtection") is True
    assert cfg.getboolean("server", "enableCORS") is True


def test_gemini_voice_widget_escapes_script_breakout():
    html = gemini_service.generate_voice_speech_html('</script><script>alert("xss")</script>', lang_code="en-IN")
    assert "</script><script>alert" not in html
    assert "<\\/script>" in html


def test_app_contains_no_geoip_or_http_ip_api():
    with open(os.path.join(ROOT, "app.py"), "r", encoding="utf-8") as f:
        src = f.read()
    assert "ipwhois.app" not in src
    assert "http://ip-api.com" not in src


def test_streamlit_apptest_survives_language_switch_without_unbound_error():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=90).run()
    assert len(at.exception) == 0
    at.selectbox[0].set_value("Hindi (हिंदी)").run()
    assert len(at.exception) == 0
    assert any("खेत" in t.label for t in at.tabs)
