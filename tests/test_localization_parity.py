"""Tests for complete 9-language localization parity and placeholder integrity."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from services.localization import TRANSLATIONS, t  # noqa: E402


EXPECTED_LANGS = ("en", "hi", "mr", "pa", "te", "gu", "kn", "ta", "bn")


def test_all_9_languages_have_identical_key_set():
    en_keys = set(TRANSLATIONS["en"].keys())
    assert len(en_keys) >= 500
    for lang in EXPECTED_LANGS:
        assert lang in TRANSLATIONS
        lang_keys = set(TRANSLATIONS[lang].keys())
        assert lang_keys == en_keys, f"Key mismatch for {lang}: missing={en_keys - lang_keys}"


def test_format_placeholders_match_across_languages():
    en = TRANSLATIONS["en"]
    for lang in EXPECTED_LANGS:
        for key, en_val in en.items():
            p_en = set(re.findall(r"\{([^}:]+)", en_val))
            p_l = set(re.findall(r"\{([^}:]+)", TRANSLATIONS[lang][key]))
            assert p_en == p_l, f"Placeholder mismatch for ({lang}, {key}): {p_en} vs {p_l}"


def test_navigation_tab_keys_resolve_non_empty():
    nav_keys = ["nav_field", "nav_soil", "nav_weather", "nav_mgmt", "nav_bio", "nav_yield", "nav_cost", "nav_impact", "nav_ai"]
    for lang in EXPECTED_LANGS:
        for k in nav_keys:
            val = t(k, lang)
            assert val and val != k
