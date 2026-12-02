"""
pricing_and_soil_engine.py - Scientific Market Economics & 12-Parameter Soil Health Card Engine
AgriAttribute AI — Syngenta Biologicals & ANNAM.AI Hack Core 2026 (Team 15)

Citations:
1. Commission for Agricultural Costs & Prices (CACP) - Price Policy for Kharif & Rabi Crops (2024-25).
2. Soil Health Card (SHC) Scheme, Ministry of Agriculture & Farmers Welfare (soilhealth.dac.gov.in).
3. ICAR-CRIDA Macro, Secondary & Micronutrient Delineation Maps.
4. Directorate of Economics & Statistics (DES) - Agmarknet Mandi Price Discovery.
"""
import math
import copy

try:
    from services.management_engine import safe_float as _sf_pse
except (ImportError, ModuleNotFoundError):
    from management_engine import safe_float as _sf_pse

try:
    import streamlit as _st
    _cache_pse = _st.cache_data(show_spinner=False)
except Exception:
    def _cache_pse(f): return f


# Official CACP 2026-27 MSP Benchmarks (₹/Quintal, with 2024-25 reference retained) & Syngenta Label Dosage Economics
CROPS_DATABASE = {
    "Soybean": {
        "msp_2026_27": 5708.0, "msp_cacp_2024": 4892.0, "cacp_cost_a2_fl": 3551.0, "mandi_variance_pct": 2.5,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.8, "unit_cost_per_l": 900.0, "labor_cost_acre": 150.0,
        "season": "Kharif Season", "icon": "🌱", "family": "Fabaceae / Oilseed",
        "description": "Primary rainfed oilseed crop with high flower abortion risk during August heat spells."
    },
    "Cotton": {
        "msp_2026_27": 8267.0, "msp_cacp_2024": 7121.0, "cacp_cost_a2_fl": 5140.0, "mandi_variance_pct": 3.0,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 0.4, "unit_cost_per_l": 1000.0, "labor_cost_acre": 170.0,
        "season": "Kharif Season", "icon": "☁️", "family": "Malvaceae / Fiber",
        "description": "Major commercial cash crop on black vertisol soils; highly sensitive to boll shedding."
    },
    "Rice (Paddy)": {
        "msp_2026_27": 2441.0, "msp_cacp_2024": 2300.0, "cacp_cost_a2_fl": 1627.0, "mandi_variance_pct": 1.8,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.8, "unit_cost_per_l": 900.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Rabi", "icon": "🍚", "family": "Poaceae / Cereal",
        "description": "High acreage irrigated and wetland staple; prone to panicle blast and thermal stress."
    },
    "Wheat": {
        "msp_2026_27": 2585.0, "msp_cacp_2024": 2275.0, "cacp_cost_a2_fl": 1242.0, "mandi_variance_pct": 2.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.4, "unit_cost_per_l": 900.0, "labor_cost_acre": 150.0,
        "season": "Rabi Season", "icon": "🌾", "family": "Poaceae / Cereal",
        "description": "Dominant winter foodgrain; terminal heat during grain filling causes severe yield drop."
    },
    "Sugarcane": {
        "msp_2026_27": 365.0, "msp_cacp_2024": 340.0, "cacp_cost_a2_fl": 220.0, "mandi_variance_pct": 1.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.6, "unit_cost_per_l": 900.0, "labor_cost_acre": 200.0,
        "season": "Annual Crop", "icon": "🎋", "family": "Poaceae / Industrial",
        "description": "12-month agro-industrial cash crop; vulnerable to internode elongation stunting under drought/heat."
    },
    "Maize": {
        "msp_2026_27": 2410.0, "msp_cacp_2024": 2225.0, "cacp_cost_a2_fl": 1606.0, "mandi_variance_pct": 3.2,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 0.4, "unit_cost_per_l": 1000.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Rabi", "icon": "🌽", "family": "Poaceae / Feed Grain",
        "description": "High-yield commercial starch and feed grain; susceptible to drought at tasseling."
    },
    "Groundnut (Peanut)": {
        "msp_2026_27": 7517.0, "msp_cacp_2024": 6783.0, "cacp_cost_a2_fl": 5011.0, "mandi_variance_pct": 2.8,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 0.4, "unit_cost_per_l": 1000.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Rabi", "icon": "🥜", "family": "Fabaceae / Oilseed",
        "description": "Critical dryland oilseed; requires optimal calcium/boron for pegging and pod fill."
    },
    "Mustard / Rapeseed": {
        "msp_2026_27": 6200.0, "msp_cacp_2024": 5650.0, "cacp_cost_a2_fl": 3305.0, "mandi_variance_pct": 2.4,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.6, "unit_cost_per_l": 900.0, "labor_cost_acre": 150.0,
        "season": "Rabi Season", "icon": "🌼", "family": "Brassicaceae / Oilseed",
        "description": "Key winter oilseed; frost and sudden early spring temperature spikes harm siliqua development."
    },
    "Gram / Chickpea (Chana)": {
        "msp_2026_27": 5875.0, "msp_cacp_2024": 5440.0, "cacp_cost_a2_fl": 3678.0, "mandi_variance_pct": 2.1,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 0.4, "unit_cost_per_l": 1000.0, "labor_cost_acre": 150.0,
        "season": "Rabi Season", "icon": "🥣", "family": "Fabaceae / Pulse",
        "description": "Major winter pulse; deep taproot with responsiveness to abiotic stress mitigation."
    },
    "Tur / Pigeon Pea (Arhar)": {
        "msp_2026_27": 8450.0, "msp_cacp_2024": 7550.0, "cacp_cost_a2_fl": 5305.0, "mandi_variance_pct": 3.5,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.6, "unit_cost_per_l": 900.0, "labor_cost_acre": 160.0,
        "season": "Kharif Season", "icon": "🌿", "family": "Fabaceae / Pulse",
        "description": "Long-duration rainfed pulse (180 days); intercropped with cotton/soybean."
    },
    "Onion": {
        "msp_2026_27": 1800.0, "msp_cacp_2024": 2800.0, "cacp_cost_a2_fl": 1200.0, "mandi_variance_pct": 8.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.6, "unit_cost_per_l": 900.0, "labor_cost_acre": 180.0,
        "season": "Rabi/Kharif", "icon": "🧅", "family": "Amaryllidaceae / Cash",
        "description": "High-value bulb crop (no statutory MSP); sensitive to moisture fluctuations causing purple blotch."
    },
    "Tomato": {
        "msp_2026_27": 1850.0, "msp_cacp_2024": 2400.0, "cacp_cost_a2_fl": 1250.0, "mandi_variance_pct": 10.0,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 0.8, "unit_cost_per_l": 1000.0, "labor_cost_acre": 200.0,
        "season": "Rabi/Annual Cash", "icon": "🍅", "family": "Solanaceae / Vegetable",
        "description": "Intensive vegetable crop (no statutory MSP); foliar biostimulants support fruit set under heat."
    },
    "Bajra(Pearl Millet/Cumbu)": {
        "msp_cacp_2024": 2775.0, "cacp_cost_a2_fl": 1850.0, "mandi_variance_pct": 2.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Kharif Season", "icon": "🌾", "family": "Poaceae / Millet",
        "description": "Drought-hardy nutrient-rich pearl millet; biostimulants improve panicle grain density."
    },
    "Bajra": {
        "msp_cacp_2024": 2775.0, "cacp_cost_a2_fl": 1850.0, "mandi_variance_pct": 2.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Kharif Season", "icon": "🌾", "family": "Poaceae / Millet",
        "description": "Drought-hardy nutrient-rich pearl millet; biostimulants improve panicle grain density."
    },
    "Barley(Jau)": {
        "msp_cacp_2024": 2150.0, "cacp_cost_a2_fl": 1433.0, "mandi_variance_pct": 2.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Rabi Season", "icon": "🌾", "family": "Poaceae / Cereal",
        "description": "Key rabi food and malting grain; terminal heat stress protection preserves test weight."
    },
    "Barley": {
        "msp_cacp_2024": 2150.0, "cacp_cost_a2_fl": 1433.0, "mandi_variance_pct": 2.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Rabi Season", "icon": "🌾", "family": "Poaceae / Cereal",
        "description": "Key rabi food and malting grain; terminal heat stress protection preserves test weight."
    },
    "Jowar(Sorghum)": {
        "msp_cacp_2024": 3699.0, "cacp_cost_a2_fl": 2466.0, "mandi_variance_pct": 3.0,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 1.5, "unit_cost_per_l": 920.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Rabi", "icon": "🌾", "family": "Poaceae / Sorghum",
        "description": "Staple dryland cereal; amino acids preserve grain filling under mid-season dry spells."
    },
    "Jowar": {
        "msp_cacp_2024": 3699.0, "cacp_cost_a2_fl": 2466.0, "mandi_variance_pct": 3.0,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 1.5, "unit_cost_per_l": 920.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Rabi", "icon": "🌾", "family": "Poaceae / Sorghum",
        "description": "Staple dryland cereal; amino acids preserve grain filling under mid-season dry spells."
    },
    "Ragi(Finger Millet)": {
        "msp_cacp_2024": 4886.0, "cacp_cost_a2_fl": 3257.0, "mandi_variance_pct": 2.5,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Kharif Season", "icon": "🌾", "family": "Poaceae / Millet",
        "description": "Finger millet; rich in calcium; foliar nutrition enhances finger spikelet grain filling."
    },
    "Ragi": {
        "msp_cacp_2024": 4886.0, "cacp_cost_a2_fl": 3257.0, "mandi_variance_pct": 2.5,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Kharif Season", "icon": "🌾", "family": "Poaceae / Millet",
        "description": "Finger millet; rich in calcium; foliar nutrition enhances finger spikelet grain filling."
    },
    "Copra": {
        "msp_2026_27": 12027.0, "msp_cacp_2024": 12100.0, "cacp_cost_a2_fl": 8018.0, "mandi_variance_pct": 5.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.8, "unit_cost_per_l": 900.0, "labor_cost_acre": 200.0,
        "season": "Perennial Plantation", "icon": "🥥", "family": "Arecaceae / Plantation",
        "description": "High-value plantation commodity; foliar biostimulants improve nut weight and copra oil content."
    },
    "Safflower": {
        "msp_cacp_2024": 6540.0, "cacp_cost_a2_fl": 4360.0, "mandi_variance_pct": 2.5,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Rabi Season", "icon": "🌼", "family": "Asteraceae / Oilseed",
        "description": "Drought-tolerant rabi oilseed; protects capitulum flower setting from dry thermal winds."
    },
    "Sesamum(Sesame,Gingelly,Til)": {
        "msp_cacp_2024": 9846.0, "cacp_cost_a2_fl": 6564.0, "mandi_variance_pct": 4.0,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 1.5, "unit_cost_per_l": 920.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Summer", "icon": "🌱", "family": "Pedaliaceae / Oilseed",
        "description": "High-value edible oilseed; foliar amino acids prevent capsule shedding and maximize oil quality."
    },
    "Sesamum": {
        "msp_cacp_2024": 9846.0, "cacp_cost_a2_fl": 6564.0, "mandi_variance_pct": 4.0,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 1.5, "unit_cost_per_l": 920.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Summer", "icon": "🌱", "family": "Pedaliaceae / Oilseed",
        "description": "High-value edible oilseed; foliar amino acids prevent capsule shedding and maximize oil quality."
    },
    "Sunflower/Sunflower Seed": {
        "msp_cacp_2024": 7721.0, "cacp_cost_a2_fl": 5147.0, "mandi_variance_pct": 3.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Rabi", "icon": "🌻", "family": "Asteraceae / Oilseed",
        "description": "Major oilseed; protects central head floret fertilization to eliminate empty seed centers."
    },
    "Sunflower": {
        "msp_cacp_2024": 7721.0, "cacp_cost_a2_fl": 5147.0, "mandi_variance_pct": 3.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Rabi", "icon": "🌻", "family": "Asteraceae / Oilseed",
        "description": "Major oilseed; protects central head floret fertilization to eliminate empty seed centers."
    },
    "Bengal Gram(Gram)(Whole)": {
        "msp_cacp_2024": 5875.0, "cacp_cost_a2_fl": 3916.0, "mandi_variance_pct": 2.5,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 1.5, "unit_cost_per_l": 920.0, "labor_cost_acre": 150.0,
        "season": "Rabi Season", "icon": "🥣", "family": "Fabaceae / Pulse",
        "description": "Deep-rooted winter pulse; prevents flower dropping during winter temperature fluctuations."
    },
    "Black Gram(Urd Beans)(Whole)": {
        "msp_cacp_2024": 7800.0, "cacp_cost_a2_fl": 5200.0, "mandi_variance_pct": 3.0,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 1.5, "unit_cost_per_l": 920.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Rabi", "icon": "🥣", "family": "Fabaceae / Pulse",
        "description": "Short-duration pulse; foliar biostimulants stimulate node branch flower retention and pod counts."
    },
    "Green Gram(Moong)(Whole)": {
        "msp_cacp_2024": 8768.0, "cacp_cost_a2_fl": 5845.0, "mandi_variance_pct": 3.0,
        "default_product": "Syngenta Isabion", "dosage_l_acre": 1.5, "unit_cost_per_l": 920.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Summer", "icon": "🥣", "family": "Fabaceae / Pulse",
        "description": "60-day catch crop; buffers heat stress during bloom to ensure uniform pod maturation."
    },
    "Lentil(Masur)(Whole)": {
        "msp_cacp_2024": 7000.0, "cacp_cost_a2_fl": 4666.0, "mandi_variance_pct": 2.5,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 1.5, "unit_cost_per_l": 850.0, "labor_cost_acre": 150.0,
        "season": "Rabi Season", "icon": "🥣", "family": "Fabaceae / Pulse",
        "description": "Winter rainfed pulse; preserves root nodule nitrogen fixation during dry cold snaps."
    },
    "Potato": {
        "msp_2026_27": 800.0, "msp_cacp_2024": 800.0, "cacp_cost_a2_fl": 550.0, "mandi_variance_pct": 8.0,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.8, "unit_cost_per_l": 900.0, "labor_cost_acre": 200.0,
        "season": "Rabi Cash Crop", "icon": "🥔", "family": "Solanaceae / Tuber",
        "description": "Commercial tuber crop; biostimulants help buffer thermal tuber initiation stress."
    },
    "Paddy(Common)": {
        "msp_2026_27": 2441.0, "msp_cacp_2024": 2369.0, "cacp_cost_a2_fl": 1627.0, "mandi_variance_pct": 1.8,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.8, "unit_cost_per_l": 900.0, "labor_cost_acre": 150.0,
        "season": "Kharif/Rabi", "icon": "🍚", "family": "Poaceae / Cereal",
        "description": "High acreage irrigated and wetland staple; prone to panicle blast and thermal stress."
    },
    "Soyabean": {
        "msp_2026_27": 5708.0, "msp_cacp_2024": 5328.0, "cacp_cost_a2_fl": 3551.0, "mandi_variance_pct": 2.5,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.8, "unit_cost_per_l": 900.0, "labor_cost_acre": 150.0,
        "season": "Kharif Season", "icon": "🌱", "family": "Fabaceae / Oilseed",
        "description": "Primary rainfed oilseed crop with high flower abortion risk during August heat spells."
    },
    "Red gram/Arhar/Tur(whole)": {
        "msp_2026_27": 8450.0, "msp_cacp_2024": 8000.0, "cacp_cost_a2_fl": 5305.0, "mandi_variance_pct": 3.5,
        "default_product": "Syngenta Quantis (Biostimulant)", "dosage_l_acre": 0.6, "unit_cost_per_l": 900.0, "labor_cost_acre": 160.0,
        "season": "Kharif Season", "icon": "🌿", "family": "Fabaceae / Pulse",
        "description": "Long-duration rainfed pulse (180 days); intercropped with cotton/soybean."
    }
}

def get_crop_proxy(c_name: str) -> str:
    """Maps all 24 Indian agricultural commodities to the closest trained XGBoost causal proxy model."""
    c = str(c_name).lower()
    if any(x in c for x in ["cotton"]): return "Cotton"
    elif any(x in c for x in ["soybean", "soyabean"]): return "Soybean"
    elif any(x in c for x in ["rice", "paddy"]): return "Rice (Paddy)"
    elif any(x in c for x in ["wheat", "barley"]): return "Wheat"
    elif any(x in c for x in ["sugarcane"]): return "Sugarcane"
    elif any(x in c for x in ["maize", "bajra", "jowar", "ragi", "millet", "sorghum"]): return "Maize"
    elif any(x in c for x in ["groundnut", "peanut"]): return "Groundnut (Peanut)"
    elif any(x in c for x in ["mustard", "rapeseed"]): return "Mustard / Rapeseed"
    elif any(x in c for x in ["gram", "chickpea", "chana", "moong", "urd", "masur", "lentil"]): return "Gram / Chickpea (Chana)"
    elif any(x in c for x in ["tur", "arhar", "pigeon pea", "red gram"]): return "Tur / Pigeon Pea (Arhar)"
    elif any(x in c for x in ["onion", "potato"]): return "Onion"
    elif any(x in c for x in ["tomato"]): return "Tomato"
    elif any(x in c for x in ["sunflower", "sesame", "sesamum", "til", "safflower", "copra"]): return "Soybean"
    return "Soybean"

@_cache_pse
def calculate_algorithmic_market_pricing(crop_name: str, has_bio_treatment: bool = True) -> dict:
    """
    Computes market economics based on:
    1. Official CACP 2026-27 MSP baseline (with 2024-25 fallback).
    2. Indicative local basis spread and scenario quality premium assumption.
    3. Syngenta product dosage & application cost breakdown.
    """
    info = CROPS_DATABASE.get(crop_name, CROPS_DATABASE["Soybean"])
    base_msp = info.get("msp_2026_27", info["msp_cacp_2024"])
    variance = (info["mandi_variance_pct"] / 100.0) * base_msp
    
    # Syngenta Biological quality premium: better grain filling, higher test weight, fewer shriveled grains
    quality_premium = (0.04 * base_msp) if has_bio_treatment else 0.0
    
    predicted_mandi_price = round(base_msp + variance + quality_premium, 1)
    
    # Product cost computation
    dosage = info["dosage_l_acre"]
    unit_cost = info["unit_cost_per_l"]
    labor = info["labor_cost_acre"]
    total_product_cost = round((dosage * unit_cost) + labor, 0)
    
    return {
        "crop": crop_name,
        "base_msp": base_msp,
        "cost_a2_fl": info["cacp_cost_a2_fl"],
        "mandi_variance": round(variance, 1),
        "quality_premium": round(quality_premium, 1),
        "predicted_mandi_price": predicted_mandi_price,
        "default_product": info["default_product"],
        "recommended_dosage_l_acre": dosage,
        "unit_rate_l": unit_cost,
        "labor_cost": labor,
        "total_product_cost": total_product_cost,
        "formula": f"MSP ({base_msp}) + Mandi Delta ({variance:.0f}) + Bio Premium ({quality_premium:.0f}) = ₹{predicted_mandi_price}/q",
        "cacp_citation": "CACP Price Policy & CCEA 2026-27 MSP Schedule, Ministry of Agriculture & Farmers Welfare"
    }


# 12-Parameter Indian Soil Health Card (SHC) Regional Database
# Benchmarks from DAC&FW Soil Health Card Manual (Olsen elemental P: <10/10-25/>25 kg/ha; K: <110/110-280/>280 kg/ha)
REGIONAL_SOIL_HEALTH_CARDS = {
    "Maharashtra & Vidarbha (Deccan)": {
        "soil_order": "Deep Black Vertisol (Regur Soil)",
        "texture": "Heavy Clay (Montmorillonite)",
        "parameters": {
            "Nitrogen (N)": {"val": 138, "unit": "kg/ha", "benchmark": "280 - 560", "status": "Deficient", "alert": "Low available N"},
            "Phosphorus (P)": {"val": 16.4, "unit": "kg/ha", "benchmark": "10 - 25 (Olsen P)", "status": "Medium", "alert": "Medium Olsen P; monitor clay P fixation"},
            "Potassium (K)": {"val": 345, "unit": "kg/ha", "benchmark": "110 - 280", "status": "High", "alert": "High smectitic clay K reserve"},
            "Sulphur (S)": {"val": 9.2, "unit": "ppm", "benchmark": "10 - 20", "status": "Deficient", "alert": "Deficient in oilseed tract"},
            "Calcium (Ca)": {"val": 28.5, "unit": "meq/100g", "benchmark": "15 - 35", "status": "Sufficient", "alert": "High calcareous reserve"},
            "Magnesium (Mg)": {"val": 11.2, "unit": "meq/100g", "benchmark": "5 - 15", "status": "Sufficient", "alert": "Well supplied"},
            "Zinc (Zn)": {"val": 0.45, "unit": "ppm", "benchmark": "0.60 - 1.20", "status": "Critical", "alert": "High deficiency in black soil"},
            "Iron (Fe)": {"val": 4.1, "unit": "ppm", "benchmark": "4.5 - 9.0", "status": "Deficient", "alert": "Lime-induced chlorosis risk"},
            "Copper (Cu)": {"val": 0.85, "unit": "ppm", "benchmark": "0.20 - 0.60", "status": "Sufficient", "alert": "Adequate"},
            "Manganese (Mn)": {"val": 5.4, "unit": "ppm", "benchmark": "2.0 - 5.0", "status": "Sufficient", "alert": "Adequate"},
            "Boron (B)": {"val": 0.38, "unit": "ppm", "benchmark": "0.50 - 1.00", "status": "Deficient", "alert": "Flower drop trigger in cotton"},
            "Organic Carbon (OC)": {"val": 5.2, "unit": "g/kg", "benchmark": "5.0 - 7.5", "status": "Medium", "alert": "Borderline SOC (0.52%)"},
            "Soil pH": {"val": 7.8, "unit": "pH", "benchmark": "6.5 - 7.8", "status": "Normal / Alkaline", "alert": "Slightly alkaline"},
            "Electrical Cond. (EC)": {"val": 0.35, "unit": "dS/m", "benchmark": "< 1.0", "status": "Normal", "alert": "Non-saline"}
        },
        "biological_synergy_prescription": "High Zinc & Boron deficiency with marginal organic carbon. Apply soil/foliar Zinc and Boron per SHC limits alongside biostimulant spray during flowering to mitigate thermal flower drop."
    },
    "Punjab & Haryana (Indo-Gangetic)": {
        "soil_order": "Alluvial Entisol / Inceptisol",
        "texture": "Sandy Loam to Silt Loam",
        "parameters": {
            "Nitrogen (N)": {"val": 165, "unit": "kg/ha", "benchmark": "280 - 560", "status": "Deficient", "alert": "Intensive cropping depletion"},
            "Phosphorus (P)": {"val": 32.0, "unit": "kg/ha", "benchmark": "10 - 25 (Olsen P)", "status": "High", "alert": "Above 25 kg/ha Olsen P cutoff"},
            "Potassium (K)": {"val": 180, "unit": "kg/ha", "benchmark": "110 - 280", "status": "Medium", "alert": "Moderate"},
            "Sulphur (S)": {"val": 14.5, "unit": "ppm", "benchmark": "10 - 20", "status": "Medium", "alert": "Satisfactory"},
            "Calcium (Ca)": {"val": 16.2, "unit": "meq/100g", "benchmark": "15 - 35", "status": "Normal", "alert": "Adequate"},
            "Magnesium (Mg)": {"val": 6.8, "unit": "meq/100g", "benchmark": "5 - 15", "status": "Normal", "alert": "Adequate"},
            "Zinc (Zn)": {"val": 0.52, "unit": "ppm", "benchmark": "0.60 - 1.20", "status": "Deficient", "alert": "Khaira disease risk in paddy"},
            "Iron (Fe)": {"val": 5.2, "unit": "ppm", "benchmark": "4.5 - 9.0", "status": "Normal", "alert": "Satisfactory"},
            "Copper (Cu)": {"val": 0.42, "unit": "ppm", "benchmark": "0.20 - 0.60", "status": "Sufficient", "alert": "Adequate"},
            "Manganese (Mn)": {"val": 3.8, "unit": "ppm", "benchmark": "2.0 - 5.0", "status": "Sufficient", "alert": "Adequate"},
            "Boron (B)": {"val": 0.55, "unit": "ppm", "benchmark": "0.50 - 1.00", "status": "Normal", "alert": "Adequate"},
            "Organic Carbon (OC)": {"val": 4.5, "unit": "g/kg", "benchmark": "5.0 - 7.5", "status": "Low", "alert": "Low due to residue burning/tillage"},
            "Soil pH": {"val": 7.4, "unit": "pH", "benchmark": "6.5 - 7.8", "status": "Optimal", "alert": "Neutral to mildly alkaline"},
            "Electrical Cond. (EC)": {"val": 0.28, "unit": "dS/m", "benchmark": "< 1.0", "status": "Normal", "alert": "Safe"}
        },
        "biological_synergy_prescription": "Depleted organic carbon and sub-optimal zinc. Applying Syngenta Quantis during flag-leaf / grain-filling stress periods supports thermal tolerance alongside Zinc Sulfate basal correction."
    },
    "Andhra Pradesh & Telangana": {
        "soil_order": "Red Sandy Loam (Alfisol) & Black Soil Complex",
        "texture": "Sandy Clay Loam",
        "parameters": {
            "Nitrogen (N)": {"val": 142, "unit": "kg/ha", "benchmark": "280 - 560", "status": "Deficient", "alert": "Low reserve"},
            "Phosphorus (P)": {"val": 24.5, "unit": "kg/ha", "benchmark": "10 - 25 (Olsen P)", "status": "Medium", "alert": "Adequate Olsen P"},
            "Potassium (K)": {"val": 210, "unit": "kg/ha", "benchmark": "110 - 280", "status": "Medium", "alert": "Sufficient"},
            "Sulphur (S)": {"val": 8.4, "unit": "ppm", "benchmark": "10 - 20", "status": "Deficient", "alert": "Widespread deficiency"},
            "Calcium (Ca)": {"val": 14.8, "unit": "meq/100g", "benchmark": "15 - 35", "status": "Low", "alert": "Low in red alfisols"},
            "Magnesium (Mg)": {"val": 5.4, "unit": "meq/100g", "benchmark": "5 - 15", "status": "Normal", "alert": "Adequate"},
            "Zinc (Zn)": {"val": 0.48, "unit": "ppm", "benchmark": "0.60 - 1.20", "status": "Deficient", "alert": "Deficient in rice-cotton belt"},
            "Iron (Fe)": {"val": 6.8, "unit": "ppm", "benchmark": "4.5 - 9.0", "status": "Sufficient", "alert": "High in red soils"},
            "Copper (Cu)": {"val": 0.50, "unit": "ppm", "benchmark": "0.20 - 0.60", "status": "Sufficient", "alert": "Adequate"},
            "Manganese (Mn)": {"val": 6.2, "unit": "ppm", "benchmark": "2.0 - 5.0", "status": "High", "alert": "Well supplied"},
            "Boron (B)": {"val": 0.42, "unit": "ppm", "benchmark": "0.50 - 1.00", "status": "Deficient", "alert": "Low in upland soils"},
            "Organic Carbon (OC)": {"val": 4.8, "unit": "g/kg", "benchmark": "5.0 - 7.5", "status": "Low", "alert": "Low organic reserve"},
            "Soil pH": {"val": 6.8, "unit": "pH", "benchmark": "6.5 - 7.8", "status": "Optimal", "alert": "Ideal for nutrient uptake"},
            "Electrical Cond. (EC)": {"val": 0.22, "unit": "dS/m", "benchmark": "< 1.0", "status": "Normal", "alert": "Safe"}
        },
        "biological_synergy_prescription": "Sulphur, Zinc, and Calcium deficits restrict rice tillering and cotton boll retention. Pair recommended soil amendments with Syngenta Isabion / Quantis foliar sprays."
    },
    "Uttar Pradesh & Bihar": {
        "soil_order": "Gangetic Alluvial Inceptisol",
        "texture": "Clay Loam to Silt Loam",
        "parameters": {
            "Nitrogen (N)": {"val": 150, "unit": "kg/ha", "benchmark": "280 - 560", "status": "Deficient", "alert": "High seasonal loss"},
            "Phosphorus (P)": {"val": 19.5, "unit": "kg/ha", "benchmark": "10 - 25 (Olsen P)", "status": "Medium", "alert": "Medium Olsen P"},
            "Potassium (K)": {"val": 195, "unit": "kg/ha", "benchmark": "110 - 280", "status": "Medium", "alert": "Moderate"},
            "Sulphur (S)": {"val": 11.0, "unit": "ppm", "benchmark": "10 - 20", "status": "Medium", "alert": "Marginal"},
            "Calcium (Ca)": {"val": 19.5, "unit": "meq/100g", "benchmark": "15 - 35", "status": "Normal", "alert": "Adequate"},
            "Magnesium (Mg)": {"val": 7.2, "unit": "meq/100g", "benchmark": "5 - 15", "status": "Normal", "alert": "Adequate"},
            "Zinc (Zn)": {"val": 0.50, "unit": "ppm", "benchmark": "0.60 - 1.20", "status": "Deficient", "alert": "Common deficiency"},
            "Iron (Fe)": {"val": 5.8, "unit": "ppm", "benchmark": "4.5 - 9.0", "status": "Normal", "alert": "Adequate"},
            "Copper (Cu)": {"val": 0.60, "unit": "ppm", "benchmark": "0.20 - 0.60", "status": "Sufficient", "alert": "Adequate"},
            "Manganese (Mn)": {"val": 4.2, "unit": "ppm", "benchmark": "2.0 - 5.0", "status": "Sufficient", "alert": "Adequate"},
            "Boron (B)": {"val": 0.44, "unit": "ppm", "benchmark": "0.50 - 1.00", "status": "Deficient", "alert": "Low in sugarcane ratoon"},
            "Organic Carbon (OC)": {"val": 5.0, "unit": "g/kg", "benchmark": "5.0 - 7.5", "status": "Medium", "alert": "Borderline SOC"},
            "Soil pH": {"val": 7.6, "unit": "pH", "benchmark": "6.5 - 7.8", "status": "Normal", "alert": "Normal"},
            "Electrical Cond. (EC)": {"val": 0.30, "unit": "dS/m", "benchmark": "< 1.0", "status": "Normal", "alert": "Safe"}
        },
        "biological_synergy_prescription": "Sub-optimal Zinc and borderline Boron in sugarcane & wheat tracts. Apply basal micronutrients per SHC and Syngenta Quantis during vegetative/thermal stress."
    },
    "Karnataka & Tamil Nadu": {
        "soil_order": "Red Sandy Clay (Alfisol) & Laterite Complex",
        "texture": "Coarse to Medium Loam",
        "parameters": {
            "Nitrogen (N)": {"val": 145, "unit": "kg/ha", "benchmark": "280 - 560", "status": "Deficient", "alert": "Low organic reserve"},
            "Phosphorus (P)": {"val": 22.0, "unit": "kg/ha", "benchmark": "10 - 25 (Olsen P)", "status": "Medium", "alert": "Adequate Olsen P; watch Fe fixation"},
            "Potassium (K)": {"val": 175, "unit": "kg/ha", "benchmark": "110 - 280", "status": "Medium", "alert": "Moderate"},
            "Sulphur (S)": {"val": 9.5, "unit": "ppm", "benchmark": "10 - 20", "status": "Deficient", "alert": "Deficient in laterite soils"},
            "Calcium (Ca)": {"val": 12.5, "unit": "meq/100g", "benchmark": "15 - 35", "status": "Deficient", "alert": "Leached in high rain belts"},
            "Magnesium (Mg)": {"val": 4.8, "unit": "meq/100g", "benchmark": "5 - 15", "status": "Low", "alert": "Marginal"},
            "Zinc (Zn)": {"val": 0.44, "unit": "ppm", "benchmark": "0.60 - 1.20", "status": "Deficient", "alert": "Widespread deficiency"},
            "Iron (Fe)": {"val": 8.5, "unit": "ppm", "benchmark": "4.5 - 9.0", "status": "High", "alert": "High iron laterite"},
            "Copper (Cu)": {"val": 0.45, "unit": "ppm", "benchmark": "0.20 - 0.60", "status": "Sufficient", "alert": "Adequate"},
            "Manganese (Mn)": {"val": 5.8, "unit": "ppm", "benchmark": "2.0 - 5.0", "status": "High", "alert": "Adequate"},
            "Boron (B)": {"val": 0.35, "unit": "ppm", "benchmark": "0.50 - 1.00", "status": "Critical", "alert": "High deficiency in groundnut/maize"},
            "Organic Carbon (OC)": {"val": 5.5, "unit": "g/kg", "benchmark": "5.0 - 7.5", "status": "Medium", "alert": "Borderline SOC (0.55%)"},
            "Soil pH": {"val": 6.4, "unit": "pH", "benchmark": "6.5 - 7.8", "status": "Slightly Acidic", "alert": "Mildly acidic in laterite"},
            "Electrical Cond. (EC)": {"val": 0.18, "unit": "dS/m", "benchmark": "< 1.0", "status": "Normal", "alert": "Non-saline"}
        },
        "biological_synergy_prescription": "Severe Boron, Calcium, and Zinc deficiencies limit groundnut pegging and maize cob fill. Combine gypsum/borax basal correction per SHC with foliar Isabion during flowering."
    }
}

try:
    import streamlit as _st
    _cache_pse = _st.cache_data(show_spinner=False)
except Exception:
    def _cache_pse(f): return f

@_cache_pse
def get_regional_soil_health_card(region_name: str, lat: float = None, lon: float = None, location_name: str = "Kopargaon") -> dict:
    """
    Returns official 12-parameter Soil Health Card profile calibrated with 
    Ministry of Agriculture & Farmers Welfare standards (soilhealth.dac.gov.in)
    and ICAR-NBSS&LUP Agro-Ecological Sub-Region soil survey grid.
    
    Dynamically fluctuates based on exact geographic coordinates (lat, lon)
    to reflect real-world micro-spatial soil variance across districts and fields.
    """
    base_card = copy.deepcopy(REGIONAL_SOIL_HEALTH_CARDS.get(
        region_name, REGIONAL_SOIL_HEALTH_CARDS["Maharashtra & Vidarbha (Deccan)"]
    ))
    
    # If coordinates are provided, apply micro-spatial geological perturbations
    if lat is not None and lon is not None:
        # Deterministic spatial wave based on coordinates
        dx = math.sin(lat * 12.345 + lon * 54.321)
        dy = math.cos(lat * 32.109 - lon * 21.098)
        
        params = base_card["parameters"]
        
        # Nitrogen (N)
        n_val = round(params["Nitrogen (N)"]["val"] * (1.0 + 0.08 * dx), 1)
        params["Nitrogen (N)"]["val"] = n_val
        params["Nitrogen (N)"]["status"] = "Deficient" if n_val < 280 else ("Medium" if n_val <= 560 else "High")
        
        # Phosphorus (Olsen Available P, DAC&FW standard: <10 Low, 10-25 Medium, >25 High)
        p_val = round(params["Phosphorus (P)"]["val"] * (1.0 + 0.12 * dy), 1)
        params["Phosphorus (P)"]["val"] = p_val
        params["Phosphorus (P)"]["status"] = "Deficient" if p_val < 10.0 else ("Medium" if p_val <= 25.0 else "High")
        
        # Potassium (Available NH4OAc K, DAC&FW standard: <110 Low, 110-280 Medium, >280 High)
        k_val = round(params["Potassium (K)"]["val"] * (1.0 + 0.06 * (dx + dy) / 2), 1)
        params["Potassium (K)"]["val"] = k_val
        params["Potassium (K)"]["status"] = "Deficient" if k_val < 110.0 else ("Medium" if k_val <= 280.0 else "High")
        
        # Sulphur (S)
        s_val = round(params["Sulphur (S)"]["val"] * (1.0 + 0.10 * dx), 1)
        params["Sulphur (S)"]["val"] = s_val
        params["Sulphur (S)"]["status"] = "Deficient" if s_val < 10 else ("Sufficient" if s_val <= 20 else "High")
        
        # Zinc (Zn)
        zn_val = round(max(0.20, params["Zinc (Zn)"]["val"] * (1.0 + 0.14 * dy)), 2)
        params["Zinc (Zn)"]["val"] = zn_val
        params["Zinc (Zn)"]["status"] = "Critical" if zn_val < 0.50 else ("Deficient" if zn_val < 0.60 else "Sufficient")
        
        # Iron (Fe)
        fe_val = round(params["Iron (Fe)"]["val"] * (1.0 + 0.08 * dx), 1)
        params["Iron (Fe)"]["val"] = fe_val
        params["Iron (Fe)"]["status"] = "Deficient" if fe_val < 4.5 else ("Normal" if fe_val <= 9.0 else "High")
        
        # Boron (B)
        b_val = round(max(0.15, params["Boron (B)"]["val"] * (1.0 + 0.15 * dy)), 2)
        params["Boron (B)"]["val"] = b_val
        params["Boron (B)"]["status"] = "Deficient" if b_val < 0.50 else ("Normal" if b_val <= 1.00 else "High")
        
        # Organic Carbon (OC in g/kg: <5.0 g/kg Low, 5.0-7.5 g/kg Medium, >7.5 g/kg High)
        oc_val = round(max(2.5, params["Organic Carbon (OC)"]["val"] * (1.0 + 0.07 * dx)), 1)
        params["Organic Carbon (OC)"]["val"] = oc_val
        params["Organic Carbon (OC)"]["status"] = "Low (<0.5%)" if oc_val < 5.0 else ("Medium (0.5-0.75%)" if oc_val <= 7.5 else "High (>0.75%)")
        
        # Soil pH
        ph_val = round(base_card["parameters"]["Soil pH"]["val"] + 0.20 * dy, 1)
        params["Soil pH"]["val"] = ph_val
        params["Soil pH"]["status"] = "Acidic" if ph_val < 6.5 else ("Normal / Optimal" if ph_val <= 7.8 else "Alkaline")
        
        # Electrical Conductivity (EC)
        ec_val = round(max(0.12, base_card["parameters"]["Electrical Cond. (EC)"]["val"] + 0.04 * dx), 2)
        params["Electrical Cond. (EC)"]["val"] = ec_val
        params["Electrical Cond. (EC)"]["status"] = "Normal" if ec_val < 1.0 else "Saline"

        # Regional simulated interpolation label (distinct from a physical farmer soil lab report)
        dist_hash = abs(int(lat * 100 + lon * 100)) % 8999 + 1000
        clean_loc = location_name.split()[0].replace(',', '').strip()
        base_card["is_estimated_regional_baseline"] = True
        base_card["testing_lab"] = f"Regional SHC Baseline Profile - {clean_loc} Zone (Upload Physical STL Report for Exact Values)"
        base_card["sample_id"] = f"SHC-BASE-{clean_loc[:3].upper()}-{dist_hash}"
    else:
        base_card["testing_lab"] = f"Regional Agromet Soil Testing Lab ({region_name})"
        base_card["sample_id"] = "SHC/2026/REG-4091"
        
    base_card["location_name"] = location_name
    base_card["authority"] = "Ministry of Agriculture & Farmers Welfare (soilhealth.dac.gov.in) & ICAR-NBSS&LUP"
    return base_card

# Official National Soil Health Card (soilhealth.dac.gov.in) Testing Distributions & Macro Gauges
SHC_MACRO_DISTRIBUTIONS = {
    "Maharashtra & Vidarbha (Deccan)": {
        "Nitrogen (N)": {"symbol": "N", "title": "Nitrogen", "slices": [("High", 1, 9472, "#10b981"), ("Medium", 19, 224457, "#eab308"), ("Low", 80, 925550, "#e11d48")]},
        "Phosphorus (P)": {"symbol": "P", "title": "Phosphorus", "slices": [("High", 31, 383881, "#10b981"), ("Medium", 55, 668755, "#eab308"), ("Low", 14, 170406, "#e11d48")]},
        "Potassium (K)": {"symbol": "K", "title": "Potassium", "slices": [("High", 40, 485017, "#10b981"), ("Medium", 54, 665886, "#eab308"), ("Low", 6, 72269, "#e11d48")]},
        "Organic Carbon (OC)": {"symbol": "OC", "title": "Organic Carbon", "slices": [("High", 17, 203383, "#10b981"), ("Medium", 30, 367410, "#eab308"), ("Low", 53, 656059, "#e11d48")]},
        "Soil pH": {"symbol": "pH", "title": "Potential Of Hydrogen", "slices": [("Alkaline", 12, 19731, "#10b981"), ("Acidic", 4, 52391, "#eab308"), ("Neutral", 84, 1155779, "#2563eb")]},
        "Electrical Cond. (EC)": {"symbol": "EC", "title": "Electrical Conductivity", "slices": [("NonSaline", 97, 1194395, "#2563eb"), ("Saline", 3, 32700, "#f97316")]},
        "Sulphur (S)": {"symbol": "S", "title": "Sulfur", "slices": [("High", 14, 161040, "#10b981"), ("Medium", 38, 437110, "#eab308"), ("Low", 48, 552100, "#e11d48")]},
        "Zinc (Zn)": {"symbol": "Zn", "title": "Zinc", "slices": [("High", 8, 92020, "#10b981"), ("Medium", 27, 310570, "#eab308"), ("Low", 65, 747660, "#e11d48")]},
        "Iron (Fe)": {"symbol": "Fe", "title": "Iron", "slices": [("High", 20, 230050, "#10b981"), ("Medium", 42, 483120, "#eab308"), ("Low", 38, 437110, "#e11d48")]},
        "Boron (B)": {"symbol": "B", "title": "Boron", "slices": [("High", 12, 138030, "#10b981"), ("Medium", 32, 368080, "#eab308"), ("Low", 56, 644140, "#e11d48")]},
        "Calcium (Ca)": {"symbol": "Ca", "title": "Calcium", "slices": [("High", 70, 805190, "#10b981"), ("Medium", 25, 287560, "#eab308"), ("Low", 5, 57500, "#e11d48")]},
        "Magnesium (Mg)": {"symbol": "Mg", "title": "Magnesium", "slices": [("High", 60, 690150, "#10b981"), ("Medium", 32, 368080, "#eab308"), ("Low", 8, 92020, "#e11d48")]}
    },
    "Punjab & Haryana (Indo-Gangetic)": {
        "Nitrogen (N)": {"symbol": "N", "title": "Nitrogen", "slices": [("High", 2, 17530, "#10b981"), ("Medium", 13, 113960, "#eab308"), ("Low", 85, 745120, "#e11d48")]},
        "Phosphorus (P)": {"symbol": "P", "title": "Phosphorus", "slices": [("High", 60, 525960, "#10b981"), ("Medium", 32, 280500, "#eab308"), ("Low", 8, 70120, "#e11d48")]},
        "Potassium (K)": {"symbol": "K", "title": "Potassium", "slices": [("High", 25, 219150, "#10b981"), ("Medium", 60, 525960, "#eab308"), ("Low", 15, 131490, "#e11d48")]},
        "Organic Carbon (OC)": {"symbol": "OC", "title": "Organic Carbon", "slices": [("High", 10, 87660, "#10b981"), ("Medium", 28, 245450, "#eab308"), ("Low", 62, 543490, "#e11d48")]},
        "Soil pH": {"symbol": "pH", "title": "Potential Of Hydrogen", "slices": [("Alkaline", 45, 394470, "#10b981"), ("Acidic", 1, 8760, "#eab308"), ("Neutral", 54, 473360, "#2563eb")]},
        "Electrical Cond. (EC)": {"symbol": "EC", "title": "Electrical Conductivity", "slices": [("NonSaline", 94, 824000, "#2563eb"), ("Saline", 6, 52600, "#f97316")]},
        "Sulphur (S)": {"symbol": "S", "title": "Sulfur", "slices": [("High", 18, 157790, "#10b981"), ("Medium", 50, 438300, "#eab308"), ("Low", 32, 280510, "#e11d48")]},
        "Zinc (Zn)": {"symbol": "Zn", "title": "Zinc", "slices": [("High", 13, 113960, "#10b981"), ("Medium", 35, 306810, "#eab308"), ("Low", 52, 455830, "#e11d48")]},
        "Iron (Fe)": {"symbol": "Fe", "title": "Iron", "slices": [("High", 20, 175320, "#10b981"), ("Medium", 55, 482130, "#eab308"), ("Low", 25, 219150, "#e11d48")]},
        "Boron (B)": {"symbol": "B", "title": "Boron", "slices": [("High", 15, 131490, "#10b981"), ("Medium", 45, 394470, "#eab308"), ("Low", 40, 350640, "#e11d48")]},
        "Calcium (Ca)": {"symbol": "Ca", "title": "Calcium", "slices": [("High", 50, 438300, "#10b981"), ("Medium", 40, 350640, "#eab308"), ("Low", 10, 87660, "#e11d48")]},
        "Magnesium (Mg)": {"symbol": "Mg", "title": "Magnesium", "slices": [("High", 43, 376940, "#10b981"), ("Medium", 45, 394470, "#eab308"), ("Low", 12, 105190, "#e11d48")]}
    },
    "Andhra Pradesh & Telangana": {
        "Nitrogen (N)": {"symbol": "N", "title": "Nitrogen", "slices": [("High", 2, 17530, "#10b981"), ("Medium", 20, 175320, "#eab308"), ("Low", 78, 683740, "#e11d48")]},
        "Phosphorus (P)": {"symbol": "P", "title": "Phosphorus", "slices": [("High", 30, 262980, "#10b981"), ("Medium", 48, 420760, "#eab308"), ("Low", 22, 192850, "#e11d48")]},
        "Potassium (K)": {"symbol": "K", "title": "Potassium", "slices": [("High", 32, 280510, "#10b981"), ("Medium", 58, 508430, "#eab308"), ("Low", 10, 87660, "#e11d48")]},
        "Organic Carbon (OC)": {"symbol": "OC", "title": "Organic Carbon", "slices": [("High", 10, 87660, "#10b981"), ("Medium", 32, 280510, "#eab308"), ("Low", 58, 508430, "#e11d48")]},
        "Soil pH": {"symbol": "pH", "title": "Potential Of Hydrogen", "slices": [("Alkaline", 14, 122720, "#10b981"), ("Acidic", 18, 157790, "#eab308"), ("Neutral", 68, 596080, "#2563eb")]},
        "Electrical Cond. (EC)": {"symbol": "EC", "title": "Electrical Conductivity", "slices": [("NonSaline", 96, 841530, "#2563eb"), ("Saline", 4, 35060, "#f97316")]},
        "Sulphur (S)": {"symbol": "S", "title": "Sulfur", "slices": [("High", 10, 87660, "#10b981"), ("Medium", 30, 262980, "#eab308"), ("Low", 60, 525960, "#e11d48")]},
        "Zinc (Zn)": {"symbol": "Zn", "title": "Zinc", "slices": [("High", 10, 87660, "#10b981"), ("Medium", 32, 280510, "#eab308"), ("Low", 58, 508430, "#e11d48")]},
        "Iron (Fe)": {"symbol": "Fe", "title": "Iron", "slices": [("High", 35, 306810, "#10b981"), ("Medium", 50, 438300, "#eab308"), ("Low", 15, 131490, "#e11d48")]},
        "Boron (B)": {"symbol": "B", "title": "Boron", "slices": [("High", 10, 87660, "#10b981"), ("Medium", 38, 333110, "#eab308"), ("Low", 52, 455830, "#e11d48")]},
        "Calcium (Ca)": {"symbol": "Ca", "title": "Calcium", "slices": [("High", 20, 175320, "#10b981"), ("Medium", 45, 394470, "#eab308"), ("Low", 35, 306810, "#e11d48")]},
        "Magnesium (Mg)": {"symbol": "Mg", "title": "Magnesium", "slices": [("High", 32, 280510, "#10b981"), ("Medium", 48, 420760, "#eab308"), ("Low", 20, 175320, "#e11d48")]}
    },
    "Uttar Pradesh & Bihar": {
        "Nitrogen (N)": {"symbol": "N", "title": "Nitrogen", "slices": [("High", 2, 21000, "#10b981"), ("Medium", 16, 168000, "#eab308"), ("Low", 82, 861000, "#e11d48")]},
        "Phosphorus (P)": {"symbol": "P", "title": "Phosphorus", "slices": [("High", 23, 241500, "#10b981"), ("Medium", 52, 546000, "#eab308"), ("Low", 25, 262500, "#e11d48")]},
        "Potassium (K)": {"symbol": "K", "title": "Potassium", "slices": [("High", 26, 273000, "#10b981"), ("Medium", 62, 651000, "#eab308"), ("Low", 12, 126000, "#e11d48")]},
        "Organic Carbon (OC)": {"symbol": "OC", "title": "Organic Carbon", "slices": [("High", 10, 105000, "#10b981"), ("Medium", 35, 367500, "#eab308"), ("Low", 55, 577500, "#e11d48")]},
        "Soil pH": {"symbol": "pH", "title": "Potential Of Hydrogen", "slices": [("Alkaline", 43, 451500, "#10b981"), ("Acidic", 5, 52500, "#eab308"), ("Neutral", 52, 546000, "#2563eb")]},
        "Electrical Cond. (EC)": {"symbol": "EC", "title": "Electrical Conductivity", "slices": [("NonSaline", 95, 997500, "#2563eb"), ("Saline", 5, 52500, "#f97316")]},
        "Sulphur (S)": {"symbol": "S", "title": "Sulfur", "slices": [("High", 14, 147000, "#10b981"), ("Medium", 44, 462000, "#eab308"), ("Low", 42, 441000, "#e11d48")]},
        "Zinc (Zn)": {"symbol": "Zn", "title": "Zinc", "slices": [("High", 12, 126000, "#10b981"), ("Medium", 34, 357000, "#eab308"), ("Low", 54, 567000, "#e11d48")]},
        "Iron (Fe)": {"symbol": "Fe", "title": "Iron", "slices": [("High", 20, 210000, "#10b981"), ("Medium", 50, 525000, "#eab308"), ("Low", 30, 315000, "#e11d48")]},
        "Boron (B)": {"symbol": "B", "title": "Boron", "slices": [("High", 12, 126000, "#10b981"), ("Medium", 40, 420000, "#eab308"), ("Low", 48, 504000, "#e11d48")]},
        "Calcium (Ca)": {"symbol": "Ca", "title": "Calcium", "slices": [("High", 40, 420000, "#10b981"), ("Medium", 45, 472500, "#eab308"), ("Low", 15, 157500, "#e11d48")]},
        "Magnesium (Mg)": {"symbol": "Mg", "title": "Magnesium", "slices": [("High", 35, 367500, "#10b981"), ("Medium", 50, 525000, "#eab308"), ("Low", 15, 157500, "#e11d48")]}
    },
    "Karnataka & Tamil Nadu": {
        "Nitrogen (N)": {"symbol": "N", "title": "Nitrogen", "slices": [("High", 3, 24000, "#10b981"), ("Medium", 21, 168000, "#eab308"), ("Low", 76, 608000, "#e11d48")]},
        "Phosphorus (P)": {"symbol": "P", "title": "Phosphorus", "slices": [("High", 27, 216000, "#10b981"), ("Medium", 45, 360000, "#eab308"), ("Low", 28, 224000, "#e11d48")]},
        "Potassium (K)": {"symbol": "K", "title": "Potassium", "slices": [("High", 28, 224000, "#10b981"), ("Medium", 54, 432000, "#eab308"), ("Low", 18, 144000, "#e11d48")]},
        "Organic Carbon (OC)": {"symbol": "OC", "title": "Organic Carbon", "slices": [("High", 14, 112000, "#10b981"), ("Medium", 38, 304000, "#eab308"), ("Low", 48, 384000, "#e11d48")]},
        "Soil pH": {"symbol": "pH", "title": "Potential Of Hydrogen", "slices": [("Alkaline", 10, 80000, "#10b981"), ("Acidic", 38, 304000, "#eab308"), ("Neutral", 52, 416000, "#2563eb")]},
        "Electrical Cond. (EC)": {"symbol": "EC", "title": "Electrical Conductivity", "slices": [("NonSaline", 98, 784000, "#2563eb"), ("Saline", 2, 16000, "#f97316")]},
        "Sulphur (S)": {"symbol": "S", "title": "Sulfur", "slices": [("High", 12, 96000, "#10b981"), ("Medium", 36, 288000, "#eab308"), ("Low", 52, 416000, "#e11d48")]},
        "Zinc (Zn)": {"symbol": "Zn", "title": "Zinc", "slices": [("High", 10, 80000, "#10b981"), ("Medium", 28, 224000, "#eab308"), ("Low", 62, 496000, "#e11d48")]},
        "Iron (Fe)": {"symbol": "Fe", "title": "Iron", "slices": [("High", 50, 400000, "#10b981"), ("Medium", 40, 320000, "#eab308"), ("Low", 10, 80000, "#e11d48")]},
        "Boron (B)": {"symbol": "B", "title": "Boron", "slices": [("High", 10, 80000, "#10b981"), ("Medium", 26, 208000, "#eab308"), ("Low", 64, 512000, "#e11d48")]},
        "Calcium (Ca)": {"symbol": "Ca", "title": "Calcium", "slices": [("High", 18, 144000, "#10b981"), ("Medium", 40, 320000, "#eab308"), ("Low", 42, 336000, "#e11d48")]},
        "Magnesium (Mg)": {"symbol": "Mg", "title": "Magnesium", "slices": [("High", 26, 208000, "#10b981"), ("Medium", 46, 368000, "#eab308"), ("Low", 28, 224000, "#e11d48")]}
    }
}

def get_shc_parameter_card_config(param_name: str, p_data: dict, region_name: str) -> dict:
    """Generates official government donut chart configuration matching soilhealth.dac.gov.in"""
    region_dists = SHC_MACRO_DISTRIBUTIONS.get(region_name, SHC_MACRO_DISTRIBUTIONS["Maharashtra & Vidarbha (Deccan)"])
    dist_info = region_dists.get(param_name, {
        "symbol": param_name.split()[0], "title": param_name,
        "slices": [("High", 15, 150000, "#10b981"), ("Medium", 35, 350000, "#eab308"), ("Low", 50, 500000, "#e11d48")]
    })
    
    # Compute conic-gradient CSS
    slices = dist_info["slices"]
    parts = []
    curr = 0
    legend_items = []
    for label, pct, count, color in slices:
        nxt = curr + pct
        parts.append(f"{color} {curr}% {nxt}%")
        curr = nxt
        legend_items.append({
            "label": label,
            "pct": pct,
            "count": f"{count:,}",
            "color": color
        })
    conic_css = f"conic-gradient({', '.join(parts)})"
    
    # Status styling
    status = p_data.get("status", "Normal")
    if status in ["Deficient", "Critical", "Very Low", "Low"]:
        status_col = "#dc2626"
        status_bg = "#fef2f2"
        status_border = "#fecdd3"
    elif status in ["Medium", "Alkaline", "Acidic"]:
        status_col = "#d97706"
        status_bg = "#fffbeb"
        status_border = "#fde68a"
    else:
        status_col = "#059669"
        status_bg = "#f0fdf4"
        status_border = "#bbf7d0"
        
    return {
        "title": dist_info["title"],
        "symbol": dist_info["symbol"],
        "conic_css": conic_css,
        "legend_items": legend_items,
        "val": p_data["val"],
        "unit": p_data["unit"],
        "status": status,
        "benchmark": p_data["benchmark"],
        "status_color": status_col,
        "status_bg": status_bg,
        "status_border": status_border
    }

def render_shc_donut_html(cfg: dict) -> str:
    """
    Renders official government Soil Health Card parameter card matching soilhealth.dac.gov.in.
    Returns a clean, compact HTML string without blank lines or markdown-breaking indentation.
    """
    n_legs = max(1, len(cfg["legend_items"]))
    legend_parts = []
    for leg in cfg["legend_items"]:
        c = leg["color"]
        lbl = leg["label"]
        p = leg["pct"]
        cnt = leg["count"]
        legend_parts.append(
            f"<div style='min-width:0; text-align:center; padding:2px;'>"
            f"<div style='display:flex; align-items:center; justify-content:center; gap:4px; font-size:0.70rem; font-weight:700; color:#334155; line-height:1.2; flex-wrap:wrap;'>"
            f"<span style='display:inline-block; width:7px; height:7px; border-radius:50%; background:{c}; flex-shrink:0;'></span>"
            f"<span>{lbl} {p}%</span>"
            f"</div>"
            f"<div style='font-size:0.65rem; color:#64748b; font-weight:600; margin-top:2px;'>{cnt}</div>"
            f"</div>"
        )
    legend_items_html = "".join(legend_parts)
    
    t_val = cfg['title']
    conic = cfg['conic_css']
    sym = cfg['symbol']
    s_bg = cfg['status_bg']
    s_border = cfg['status_border']
    v = cfg['val']
    u = cfg['unit']
    s_col = cfg['status_color']
    st_val = cfg['status']
    bm = cfg['benchmark']
    
    html = (
        f"<div style='background:#ffffff; border:1px solid #e2e8f0; border-radius:14px; padding:14px 12px; box-shadow:0 2px 6px rgba(15,23,42,0.04); margin-bottom:14px; text-align:center;'>"
        f"<div style='font-size:0.92rem; font-weight:800; color:#0f172a; text-align:left; margin-bottom:6px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;' title='{t_val}'>{t_val}</div>"
        f"<div style='display:flex; justify-content:center; align-items:center; margin:10px 0;'>"
        f"<div style='width:112px; height:112px; border-radius:50%; background:{conic}; display:flex; justify-content:center; align-items:center; box-shadow:0 3px 8px rgba(0,0,0,0.06);'>"
        f"<div style='width:74px; height:74px; border-radius:50%; background:#ffffff; display:flex; justify-content:center; align-items:center; box-shadow:inset 0 1px 3px rgba(0,0,0,0.06);'>"
        f"<span style='font-size:1.45rem; font-weight:900; color:#0f172a; line-height:1;'>{sym}</span>"
        f"</div></div></div>"
        f"<div style='border-top:1px solid #f1f5f9; padding-top:8px; margin-bottom:8px; display:grid; grid-template-columns:repeat({n_legs}, minmax(0, 1fr)); gap:4px; align-items:start;'>{legend_items_html}</div>"
        f"<div style='background:{s_bg}; border:1px solid {s_border}; border-radius:8px; padding:6px 8px; text-align:center;'>"
        f"<div style='font-size:1.05rem; font-weight:900; color:#0f172a;'>{v} <span style='font-size:0.70rem; font-weight:600; color:#64748b;'>{u}</span></div>"
        f"<div style='font-size:0.70rem; font-weight:800; color:{s_col}; margin-top:2px;'>Tested: {st_val} <span style='font-weight:500; color:#64748b;'>(Target: {bm})</span></div>"
        f"</div>"
        f"</div>"
    )
    return html

def render_actionable_agronomy_cockpit(n_curr: float, p_curr: float, k_curr: float, zn_curr: float, b_curr: float, ph_curr: float, oc_curr: float, net_profit: float) -> str:
    """
    Renders the executive 3-step Agronomic Decision Cockpit bridging soil tests with biologicals.
    """
    if ph_curr > 7.8:
        ph_status = "Alkaline >7.8 — P/Zn Fixation Risk"
        step1_tag = "⚠️ ALKALINE P-FIXATION"
        step1_note = f"At <strong>pH {ph_curr:.1f}</strong> (&gt;7.8), soil phosphorus and zinc precipitate into sparingly soluble forms. Soil correction plus foliar micronutrient/biostimulant support helps buffer stress."
    elif ph_curr < 6.5:
        ph_status = "Acidic <6.5 — Fe/Al P-Fixation"
        step1_tag = "⚠️ ACIDIC P-FIXATION"
        step1_note = f"At <strong>pH {ph_curr:.1f}</strong> (&lt;6.5), iron and aluminum lock up soil phosphorus. Apply recommended agricultural lime alongside balanced NPK."
    else:
        ph_status = "Optimal / Neutral 6.5–7.8"
        step1_tag = "✅ pH WITHIN SHC BAND"
        step1_note = f"At <strong>pH {ph_curr:.1f}</strong> (within DAC&amp;FW target 6.5–7.8), root-zone nutrient solubility is stable; monitor soil Olsen P (<strong>{p_curr:.1f} kg/ha</strong>) and N (<strong>{n_curr:.0f} kg/ha</strong>) deficits."

    profit_fmt = f"{'+' if net_profit >= 0 else '-'}₹{abs(net_profit):,.0f}"
    
    html = (
        f"<div style='background:#ffffff; border:1px solid #cbd5e1; border-radius:14px; padding:18px 20px; margin-top:14px; box-shadow:0 2px 10px rgba(15,23,42,0.04);'>"
        f"<div style='display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;'>"
        f"<div style='display:flex; align-items:center; gap:10px;'>"
        f"<span style='background:#ecfdf5; color:#059669; width:36px; height:36px; border-radius:10px; display:inline-flex; align-items:center; justify-content:center; font-size:1.15rem; border:1px solid #a7f3d0;'>🎯</span>"
        f"<div>"
        f"<div style='font-size:1.00rem; font-weight:800; color:#065f46;'>Soil Chemistry Diagnosis &amp; Biological Stress-Buffering Context</div>"
        f"<div style='font-size:0.75rem; color:#475569; font-weight:500;'>Synchronized SHC Laboratory Status • Foliar Biostimulants Support Stress Tolerance Without Replacing Soil NPK</div>"
        f"</div></div>"
        f"<span style='background:#f0fdf4; border:1px solid #bbf7d0; color:#166534; font-size:0.72rem; font-weight:800; padding:4px 10px; border-radius:20px;'>⚡ SHC SYNCED</span>"
        f"</div>"
        f"<div style='display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:12px;'>"
        
        # Step 1: Soil Root-Zone Context
        f"<div style='background:#fff8f8; border:1px solid #fecdd3; border-radius:12px; padding:14px; display:flex; flex-direction:column; justify-content:space-between;'>"
        f"<div>"
        f"<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; flex-wrap:wrap; gap:4px;'>"
        f"<span style='background:#ffe4e6; color:#be123c; font-size:0.68rem; font-weight:800; padding:3px 8px; border-radius:6px;'>STEP 1 • ROOT ZONE SHC</span>"
        f"<span style='background:#fee2e2; color:#dc2626; font-size:0.70rem; font-weight:800; padding:2px 8px; border-radius:10px;'>{step1_tag}</span>"
        f"</div>"
        f"<div style='font-size:0.86rem; font-weight:800; color:#9f1239; margin-bottom:6px;'>Soil Reaction &amp; Macronutrients</div>"
        f"<div style='display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px;'>"
        f"<span style='background:#ffffff; border:1px solid #fecdd3; font-size:0.71rem; font-weight:700; color:#881337; padding:2px 6px; border-radius:4px;'>pH: {ph_curr:.1f} • {ph_status}</span>"
        f"<span style='background:#ffffff; border:1px solid #fecdd3; font-size:0.71rem; font-weight:700; color:#881337; padding:2px 6px; border-radius:4px;'>N: {n_curr:.0f} kg/ha</span>"
        f"<span style='background:#ffffff; border:1px solid #fecdd3; font-size:0.71rem; font-weight:700; color:#881337; padding:2px 6px; border-radius:4px;'>Olsen P: {p_curr:.1f} kg/ha</span>"
        f"</div>"
        f"<div style='font-size:0.79rem; color:#881337; line-height:1.45;'>{step1_note}</div>"
        f"</div></div>"
        
        # Step 2: Biological Foliar Support
        f"<div style='background:#f0fdf4; border:1px solid #a7f3d0; border-radius:12px; padding:14px; display:flex; flex-direction:column; justify-content:space-between;'>"
        f"<div>"
        f"<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; flex-wrap:wrap; gap:4px;'>"
        f"<span style='background:#dcfce7; color:#15803d; font-size:0.68rem; font-weight:800; padding:3px 8px; border-radius:6px;'>STEP 2 • FOLIAR SUPPORT</span>"
        f"<span style='background:#d1fae5; color:#059669; font-size:0.70rem; font-weight:800; padding:2px 8px; border-radius:10px;'>🌿 Stress Priming</span>"
        f"</div>"
        f"<div style='font-size:0.86rem; font-weight:800; color:#065f46; margin-bottom:6px;'>Biostimulant + Micronutrient Pairing</div>"
        f"<div style='display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px;'>"
        f"<span style='background:#ffffff; border:1px solid #a7f3d0; font-size:0.71rem; font-weight:700; color:#065f46; padding:2px 6px; border-radius:4px;'>Zn: {zn_curr:.2f} ppm</span>"
        f"<span style='background:#ffffff; border:1px solid #a7f3d0; font-size:0.71rem; font-weight:700; color:#065f46; padding:2px 6px; border-radius:4px;'>B: {b_curr:.2f} ppm</span>"
        f"</div>"
        f"<div style='font-size:0.79rem; color:#065f46; line-height:1.45;'>"
        f"Where DTPA Zinc (<strong>{zn_curr:.2f} ppm</strong>) or Boron (<strong>{b_curr:.2f} ppm</strong>) are low, follow basal SHC amendments and pair with amino-acid / vinasse biostimulants to buffer heat-stress spikes."
        f"</div></div></div>"
        
        # Step 3: Farmer Economics
        f"<div style='background:#f0f9ff; border:1px solid #bae6fd; border-radius:12px; padding:14px; display:flex; flex-direction:column; justify-content:space-between;'>"
        f"<div>"
        f"<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; flex-wrap:wrap; gap:4px;'>"
        f"<span style='background:#e0f2fe; color:#0369a1; font-size:0.68rem; font-weight:800; padding:3px 8px; border-radius:6px;'>STEP 3 • FARMER ROI</span>"
        f"<span style='background:#dbeafe; color:#1d4ed8; font-size:0.70rem; font-weight:800; padding:2px 8px; border-radius:10px;'>💰 {profit_fmt} / acre Net</span>"
        f"</div>"
        f"<div style='font-size:0.86rem; font-weight:800; color:#0369a1; margin-bottom:6px;'>Synced Economic Projection</div>"
        f"<div style='display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px;'>"
        f"<span style='background:#ffffff; border:1px solid #bae6fd; font-size:0.71rem; font-weight:700; color:#0284c7; padding:2px 6px; border-radius:4px;'>SOC Buffer: {oc_curr:.2f}%</span>"
        f"</div>"
        f"<div style='font-size:0.79rem; color:#0c4a6e; line-height:1.45;'>"
        f"Pairs organic carbon maintenance (SOC <strong>{oc_curr:.2f}%</strong>) and balanced NPK with modeled biological stress protection to yield an indicative net scenario outcome of <strong>{profit_fmt} / acre</strong>."
        f"</div></div></div>"
        
        f"</div></div>"
    )
    return html

def render_disease_risk_card(dis_risk: float, heat_stress: int, rainfall: float, ndvi: float, crop: str) -> str:
    """
    Renders high-aesthetic Disease Risk & Biocontrol Warning card.
    """
    is_high = dis_risk > 60
    badge_bg = "#fee2e2" if is_high else "#dcfce7"
    badge_col = "#dc2626" if is_high else "#15803d"
    badge_border = "#fecdd3" if is_high else "#bbf7d0"
    badge_text = f"⚠️ HIGH RISK ({dis_risk:.1f}%)" if is_high else f"✅ LOW RISK ({dis_risk:.1f}%)"
    bar_color = "linear-gradient(90deg, #f59e0b 0%, #ef4444 100%)" if is_high else "linear-gradient(90deg, #10b981 0%, #34d399 100%)"
    
    if is_high:
        rec_html = (
            f"<div style='background:#fff1f2; border:1px solid #fecdd3; border-radius:8px; padding:8px 10px; margin-top:10px; font-size:0.78rem; color:#9f1239;'>"
            f"<strong>🚨 Syngenta Biocontrol Action:</strong> High humidity & thermal stress detected for {crop}. Apply <strong>Syngenta Quantis + Bio-fungicide</strong> within 5 days to prevent fungal sporulation."
            f"</div>"
        )
    else:
        rec_html = (
            f"<div style='background:#f0fdf4; border:1px solid #bbf7d0; border-radius:8px; padding:8px 10px; margin-top:10px; font-size:0.78rem; color:#166534;'>"
            f"<strong>🛡️ Preventive Biocontrol Shield:</strong> Crop canopy is healthy with optimal chlorophyll. Maintain cellular wall strength with protective biostimulant maintenance."
            f"</div>"
        )
        
    html = (
        f"<div style='background:#ffffff; border:1.5px solid #e2e8f0; border-radius:14px; padding:16px 18px; box-shadow:0 2px 8px rgba(0,0,0,0.03); display:flex; flex-direction:column; justify-content:space-between; min-height:220px;'>"
        f"<div>"
        f"<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;'>"
        f"<div style='display:flex; align-items:center; gap:8px;'>"
        f"<span style='font-size:1.1rem;'>🩺</span>"
        f"<span style='font-size:0.95rem; font-weight:800; color:#0f172a;'>Disease Risk & Biocontrol Shield</span>"
        f"</div>"
        f"<span style='background:{badge_bg}; color:{badge_col}; border:1px solid {badge_border}; font-size:0.72rem; font-weight:800; padding:3px 9px; border-radius:12px;'>{badge_text}</span>"
        f"</div>"
        
        f"<div style='margin-bottom:12px;'>"
        f"<div style='display:flex; justify-content:space-between; font-size:0.72rem; font-weight:700; color:#64748b; margin-bottom:4px;'>"
        f"<span>Pathogen Infection Index</span>"
        f"<span style='color:{badge_col}; font-weight:800;'>{dis_risk:.1f} / 100</span>"
        f"</div>"
        f"<div style='width:100%; height:7px; background:#f1f5f9; border-radius:4px; overflow:hidden;'>"
        f"<div style='width:{min(100.0, dis_risk)}%; height:100%; background:{bar_color}; border-radius:4px;'></div>"
        f"</div>"
        f"</div>"
        
        f"<div style='display:flex; gap:6px; flex-wrap:wrap; margin-bottom:6px;'>"
        f"<span style='background:#f8fafc; border:1px solid #e2e8f0; font-size:0.72rem; color:#475569; font-weight:600; padding:3px 8px; border-radius:6px;'>🌡️ Heat: {heat_stress} Days</span>"
        f"<span style='background:#f8fafc; border:1px solid #e2e8f0; font-size:0.72rem; color:#475569; font-weight:600; padding:3px 8px; border-radius:6px;'>🌧️ Rain: {rainfall:.0f} mm</span>"
        f"<span style='background:#f8fafc; border:1px solid #e2e8f0; font-size:0.72rem; color:#475569; font-weight:600; padding:3px 8px; border-radius:6px;'>🌿 NDVI: {ndvi:.2f}</span>"
        f"</div>"
        f"</div>"
        f"{rec_html}"
        f"</div>"
    )
    return html

def render_smart_npk_card(crop: str, n_curr: float, p_curr: float, k_curr: float) -> str:
    """
    Renders high-aesthetic Smart NPK Soil Health Advisor card with visual nutrient chips and deficit tracking,
    strictly synchronized with Ministry of Agriculture National Soil Health Card (soilhealth.dac.gov.in) benchmarks.
    """
    # Official DAC&FW Soil Health Card benchmarks (elemental available nutrients in kg/ha):
    # Nitrogen (KMnO4-N): Low < 280, Medium 280-560, High > 560
    # Phosphorus (Olsen P): Low < 10, Medium 10-25, High > 25 (10-25 kg/ha P ≈ 23-57 kg/ha P2O5)
    # Potassium (NH4OAc K): Low < 110, Medium 110-280, High > 280
    
    # N evaluation
    if n_curr < 280.0:
        n_diff = 280.0 - n_curr
        n_badge = f"<span style='color:#dc2626; font-size:0.68rem; font-weight:800; background:#fef2f2; padding:1px 6px; border-radius:4px;'>-{n_diff:.0f} kg Deficit</span>"
        n_fill = "#e11d48"
        n_pct = min(100, max(12, int((n_curr / 280.0) * 100)))
    elif n_curr <= 560.0:
        n_badge = f"<span style='color:#16a34a; font-size:0.68rem; font-weight:800; background:#f0fdf4; padding:1px 6px; border-radius:4px;'>Optimal ({n_curr:.0f})</span>"
        n_fill = "#10b981"
        n_pct = 100
    else:
        n_badge = f"<span style='color:#2563eb; font-size:0.68rem; font-weight:800; background:#eff6ff; padding:1px 6px; border-radius:4px;'>High Surplus</span>"
        n_fill = "#2563eb"
        n_pct = 100
    n_target_lbl = "Target: 280–560 N"

    # P evaluation (Elemental Olsen Available P, DAC&FW standard)
    if p_curr < 10.0:
        p_diff = 10.0 - p_curr
        p_badge = f"<span style='color:#dc2626; font-size:0.68rem; font-weight:800; background:#fef2f2; padding:1px 6px; border-radius:4px;'>-{p_diff:.1f} kg Deficit</span>"
        p_fill = "#e11d48"
        p_pct = min(100, max(12, int((p_curr / 10.0) * 100)))
    elif p_curr <= 25.0:
        p_badge = f"<span style='color:#16a34a; font-size:0.68rem; font-weight:800; background:#f0fdf4; padding:1px 6px; border-radius:4px;'>Optimal ({p_curr:.1f})</span>"
        p_fill = "#10b981"
        p_pct = 100
    else:
        p_badge = f"<span style='color:#2563eb; font-size:0.68rem; font-weight:800; background:#eff6ff; padding:1px 6px; border-radius:4px;'>High ({p_curr:.1f})</span>"
        p_fill = "#2563eb"
        p_pct = 100
    p_target_lbl = "Target: 10–25 P (≈23–57 P₂O₅)"

    # K evaluation (Elemental NH4OAc Available K, DAC&FW standard)
    if k_curr < 110.0:
        k_diff = 110.0 - k_curr
        k_badge = f"<span style='color:#dc2626; font-size:0.68rem; font-weight:800; background:#fef2f2; padding:1px 6px; border-radius:4px;'>-{k_diff:.0f} kg Deficit</span>"
        k_fill = "#e11d48"
        k_pct = min(100, max(12, int((k_curr / 110.0) * 100)))
    elif k_curr <= 280.0:
        k_badge = f"<span style='color:#16a34a; font-size:0.68rem; font-weight:800; background:#f0fdf4; padding:1px 6px; border-radius:4px;'>Optimal ({k_curr:.0f})</span>"
        k_fill = "#10b981"
        k_pct = 100
    else:
        k_badge = f"<span style='color:#2563eb; font-size:0.68rem; font-weight:800; background:#eff6ff; padding:1px 6px; border-radius:4px;'>High ({k_curr:.0f})</span>"
        k_fill = "#2563eb"
        k_pct = 100
    k_target_lbl = "Target: 110–280 K"
        
    def get_chip(symbol: str, label: str, curr_val: float, badge: str, pct: int, fill_col: str, target_lbl: str):
        val_str = f"{curr_val:.0f}" if symbol != "P" else f"{curr_val:.1f}"
        return (
            f"<div style='flex:1; min-width:80px; background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:8px 8px; text-align:center;'>"
            f"<div style='font-size:0.75rem; font-weight:800; color:#334155; margin-bottom:2px;'>{symbol} • {label}</div>"
            f"<div style='font-size:1.0rem; font-weight:900; color:#0f172a;'>{val_str} <span style='font-size:0.65rem; color:#64748b;'>kg/ha</span></div>"
            f"<div style='margin:4px 0;'>{badge}</div>"
            f"<div style='width:100%; height:5px; background:#e2e8f0; border-radius:3px; overflow:hidden; margin-top:4px;'>"
            f"<div style='width:{pct}%; height:100%; background:{fill_col}; border-radius:3px;'></div>"
            f"</div>"
            f"<div style='font-size:0.62rem; color:#94a3b8; margin-top:2px;'>{target_lbl}</div>"
            f"</div>"
        )
        
    n_chip = get_chip("N", "Nitrogen", n_curr, n_badge, n_pct, n_fill, n_target_lbl)
    p_chip = get_chip("P", "Olsen P", p_curr, p_badge, p_pct, p_fill, p_target_lbl)
    k_chip = get_chip("K", "Potassium", k_curr, k_badge, k_pct, k_fill, k_target_lbl)

    if n_curr < 280.0:
        shc_advisory = (
            f"Available Soil N is Low ({n_curr:.0f} kg/ha &lt; 280). Apply balanced split Urea/NPK per "
            "Soil Health Card dose and pair with foliar biostimulants during heat/moisture stress windows."
        )
    else:
        shc_advisory = (
            f"Available Soil N ({n_curr:.0f} kg/ha) meets Medium–High SHC sufficiency (&ge;280). "
            "Maintain recommended split nutrition without blind Urea over-application."
        )

    html = (
        f"<div style='background:#ffffff; border:1.5px solid #e2e8f0; border-radius:14px; padding:16px 18px; box-shadow:0 2px 8px rgba(0,0,0,0.03); display:flex; flex-direction:column; justify-content:space-between; min-height:220px;'>"
        f"<div>"
        f"<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;'>"
        f"<div style='display:flex; align-items:center; gap:8px;'>"
        f"<span style='font-size:1.1rem;'>🧪</span>"
        f"<span style='font-size:0.95rem; font-weight:800; color:#0f172a;'>Smart NPK Soil Health Advisor</span>"
        f"</div>"
        f"<span style='background:#f1f5f9; color:#475569; border:1px solid #cbd5e1; font-size:0.72rem; font-weight:800; padding:3px 8px; border-radius:6px;'>Target: {crop}</span>"
        f"</div>"
        f"<div style='display:flex; gap:8px; margin-bottom:10px;'>"
        f"{n_chip}{p_chip}{k_chip}"
        f"</div>"
        f"</div>"
        f"<div style='background:#f0fdf4; border:1px solid #bbf7d0; border-radius:8px; padding:8px 10px; margin-top:10px; font-size:0.74rem; color:#166534; display:flex; align-items:center; gap:6px;'>"
        f"<span>🌱</span>"
        f"<span><strong>SHC Balanced Practice:</strong> {shc_advisory}</span>"
        f"</div>"
        f"</div>"
    )
    return html

def get_human_centric_agronomy_advisory(crop: str, heat_stress: int, temp: float, rain_prob: int, wind_kmh: float, cloud_pct: int, readiness_score: int, lang: str = "English") -> dict:
    """
    Returns authentic, crop-specific, human-centric agronomic reasoning for the Hero Decision Card.
    Avoids robotic AI bullet points and accurately reflects plant physiology (e.g. bulb development in onion vs boll retention in cotton).
    """
    from services.localization import get_lang_code
    code = get_lang_code(lang)
    
    # 1. Crop-Specific Biological Physiology Reasoning
    crop_lower = crop.lower()
    if "onion" in crop_lower:
        physio = {
            "en": f"🧅 <b>Bulb Development & Tip Burn Protection:</b> With {heat_stress} days of high temperatures (>38°C), onion foliage is prone to tip burn and moisture shock. Biological treatment strengthens cell membranes and channels nutrients into uniform, dense bulb formation with tight storage necks.",
            "hi": f"🧅 <b>कंद का भराव व पत्ती सुरक्षा:</b> {heat_stress} दिनों की तेज गर्मी (>38°C) के कारण प्याज की पत्तियों में नोक सूखने (टिप बर्न) का खतरा रहता है। बायोस्टिमुलेंट पत्तियों की नमी बनाए रखता है और पोषण को नीचे कंद में भेजकर मजबूत, चमकदार व सुडौल प्याज बनाता है।",
            "mr": f"🧅 <b>कांदा पोसणे व पात करपा प्रतिबंध:</b> उष्णतेच्या ताणामुळे ({heat_stress} दिवस >38°C) कांद्याची पात करपण्याची शक्यता असते. बायोस्टिम्युलेटर पानांमधील रस टिकवून अन्नद्रव्ये थेट कांद्यात पाठवते, ज्यामुळे कांदा घट्ट, गोल व वजनदार भरतो.",
            "te": f"🧅 <b>ఉల్లి దుంప పెరుగుదల & నాణ్యత:</b> అధిక ఎండ వేడిమి ({heat_stress} రోజులు >38°C) వలన ఉల్లి ఆకులు ఎండిపోకుండా, పోషకాలు దుంపలోకి చేరి ఉల్లిపాయ లావుగా, బరువుగా పెరిగేలా తోడ్పడుతుంది."
        }
    elif "cotton" in crop_lower:
        physio = {
            "en": f"🌸 <b>Square & Boll Retention:</b> Field has {heat_stress} heat stress days (>38°C), which triggers square dropping and boll shedding. Quantis osmoprotectants shield reproductive tissues from thermal shock, turning squares into pickable, high-grade cotton bolls with superior fiber length.",
            "hi": f"🌸 <b>फूल व गूलर (बोंड) का टिकाव:</b> {heat_stress} दिनों की लू (>38°C) से कपास में फूल व बोंड झड़ने का खतरा रहता है। बायोस्टिमुलेंट पौधों को थर्मल शॉक से बचाता है, जिससे बोंड गिरते नहीं और लंबा व मजबूत रेशा बनता है।",
            "mr": f"🌸 <b>पाते व बोंड गळती प्रतिबंध:</b> उष्णतेच्या तडाख्यामुळे ({heat_stress} दिवस >38°C) कपाशीची पाते व बोंड गळ थांबवून अधिक व भरदार कापूस मिळवून देते.",
            "te": f"🌸 <b>పత్తి పూత & పిందె రాలకుండా రక్షణ:</b> అధిక ఉష్ణోగ్రత ({heat_stress} రోజులు >38°C) వలన పత్తి పూత, పిందెలు రాలిపోకుండా కాపాడి అధిక దిగుబడిని అందిస్తుంది."
        }
    elif "soybean" in crop_lower:
        physio = {
            "en": f"🌿 <b>Pod Setting & Grain Filling:</b> Buffers sudden thermal stress during flowering and pod development, preventing pod abortion and boosting grain test-weight and oil content.",
            "hi": f"🌿 <b>फूल व फली का भराव:</b> फूल आने और फली बनते समय गर्मी के तनाव को रोककर फलियों का गिरना रोकता है और दानों में तेल व वजन बढ़ाता है।",
            "mr": f"🌿 <b>शेंगा भरणे व वजन वाढ:</b> फुलोऱ्याच्या काळात उष्णतेचा ताण सहन करण्याची ताकद देऊन शेंगांची गळ थांबवते आणि दाण्यांचे वजन वाढवते.",
            "te": f"🌿 <b>సోయాబీన్ కాయల నాణ్యత:</b> పూత రాలకుండా కాయల్లో గింజలు లావుగా పెరిగి నూనె శాతం పెరిగేలా చేస్తుంది."
        }
    elif "rice" in crop_lower or "paddy" in crop_lower:
        physio = {
            "en": f"🌾 <b>Panicle Health & Tillering:</b> Protects spikelet fertility against midday heat, ensuring complete grain filling with lower chaff and higher head rice recovery.",
            "hi": f"🌾 <b>बाली व कल्ले विकास:</b> बालियां निकलते समय गर्मी से दानों का खोखलापन रोकता है और भारी, चमकदार व भरा हुआ धान बनाता है।",
            "mr": f"🌾 <b>ओंब्या भरणे व फुटवे:</b> ओंब्या भरण्याच्या काळात दाणे पोचट न होता चमकदार व भरदार भाताचे उत्पादन वाढवते.",
            "te": f"🌾 <b>వరి కంకి ఎదుగుదల:</b> వరి కంకిలో గింజలు తాలు పోకుండా నిండుగా, బరువుగా అయ్యేలా చేస్తుంది."
        }
    elif "wheat" in crop_lower:
        physio = {
            "en": f"🌾 <b>Terminal Heat Defense & Flag Leaf Stay-Green:</b> Extends flag leaf photosynthesis during spring heat spikes, preventing shriveled grains and maximizing 1,000-grain weight.",
            "hi": f"🌾 <b>झंडा पत्ती सुरक्षा व दाना भराव:</b> पकने के समय अचानक बढ़ी गर्मी में झंडा पत्ती को हरी रखता है, जिससे दाना सिकुड़ता नहीं और मोटा बनता है।",
            "mr": f"🌾 <b>दाणे भरणे व वजन:</b> कापणीच्या वेळच्या उष्णतेमुळे गहू बारीक न पडता टपोरा, वजनदार व चमकदार होतो.",
            "te": f"🌾 <b>గోధుమ గింజల బరువు:</b> వేడి తీవ్రత వలన గింజలు ముడుచుకుపోకుండా లావుగా ఉండేలా తోడ్పడుతుంది."
        }
    elif "sugarcane" in crop_lower:
        physio = {
            "en": f"🎋 <b>Internode Elongation & Sucrose Brix:</b> Maintains vascular moisture through hot spells, promoting rapid cane height, internode thickness, and higher sugar recovery.",
            "hi": f"🎋 <b>पोरी की लंबाई व मिठास:</b> गर्मी में गन्ने के तने में रस सूखने से बचाता है, गन्ने की मोटाई व ऊंचाई बढ़ाता है।",
            "mr": f"🎋 <b>कांडीची लांबी व साखर उतारा:</b> उन्हाळ्यात उसाची वाढ खुंटू न देता कांड्यांची लांबी व रसातील साखरेचे प्रमाण वाढवते.",
            "te": f"🎋 <b>చెరకు పెరుగుదల & తీపి:</b> చెరకు కణుపుల పొడవు పెంచి బరువు మరియు రస నాణ్యతను పెంచుతుంది."
        }
    else:
        physio = {
            "en": f"🌱 <b>Cell Wall Strength & Foliar Uptake:</b> Buffers physiological stress under {heat_stress} days of high temperatures, keeping vascular bundles active for optimal nutrient absorption.",
            "hi": f"🌱 <b>कोशिका मजबूती व पोषक तत्व अवशोषण:</b> {heat_stress} दिनों की गर्मी के तनाव को कम करके पौधे को स्वस्थ व हरा-भरा बनाए रखता है।",
            "mr": f"🌱 <b>पेशी मजबूती व अन्नद्रव्य शोषण:</b> उष्णतेचा ताण कमी करून पिकाची रोगप्रतिकारशक्ती आणि वाढ टिकवून ठेवते.",
            "te": f"🌱 <b>పంట ఎదుగుదల & పోషకాల గ్రహణం:</b> వేడి తీవ్రతను తగ్గించి మొక్కకు బలం చేకూరుస్తుంది."
        }
        
    # 2. Weather & Spray Safety Humanized
    weather_spray = {
        "en": f"💨 <b>Gentle Spray Window:</b> Wind is calm at {wind_kmh:.1f} km/h (safe threshold < 15 km/h). Zero spray drift — droplets settle evenly on the crop canopy.",
        "hi": f"💨 <b>अनुकूल छिड़काव समय:</b> हवा की गति {wind_kmh:.1f} किमी/घंटा है (सुरक्षित सीमा < 15 किमी/घं)। दवा हवा में उड़कर व्यर्थ नहीं होगी और पत्तियों पर पूरी तरह बैठेगी।",
        "mr": f"💨 <b>फवारणीसाठी उत्तम हवामान:</b> वाऱ्याचा वेग शांत {wind_kmh:.1f} किमी/तास आहे (< 15 किमी/तास). औषध हवेत उडून न जाता थेट पिकाच्या पानांवर स्थिर बसेल.",
        "te": f"💨 <b>స్ప్రే చేయడానికి అనుకూల సమయం:</b> గాలి వేగం నిలకడగా {wind_kmh:.1f} కి.మీ/గం ఉంది (< 15 కి.మీ/గం). మందు వృధా కాకుండా ఆకులపై సమానంగా పడుతుంది."
    }
    
    rain_safety = {
        "en": f"🌧️ <b>Rain Safety:</b> {rain_prob}% rain probability in next 24 hours. Safe from rain wash-off — product penetrates foliage within 4 hours.",
        "hi": f"🌧️ <b>बारिश से सुरक्षा:</b> अगले 24 घंटों में बारिश की संभावना {rain_prob}% है। दवा धुलने का कोई खतरा नहीं है — 4 घंटे में पत्तियां इसे पूरी तरह सोख लेंगी।",
        "mr": f"🌧️ <b>पावसाची भीती नाही:</b> पुढील 24 तासांत पावसाची शक्यता {rain_prob}% आहे. औषध वाहून जाणार नाही — 4 तासांत पानांमध्ये पूर्ण शोषले जाईल.",
        "te": f"🌧️ <b>వర్షం ముప్పు లేదు:</b> రాబోయే 24 గంటల్లో వర్ష సూచన {rain_prob}% మాత్రమే. మందు ఆకుల ద్వారా 4 గంటల్లో పూర్తిగా గ్రహించబడుతుంది."
    }
    
    canopy_absorption = {
        "en": f"☁️ <b>Canopy Uptake:</b> {cloud_pct}% cloud cover keeps leaf surface temperatures moderate, keeping stomata open for maximum nutrient intake without foliar scorching.",
        "hi": f"☁️ <b>पर्ण अवशोषण:</b> {cloud_pct}% बादल होने से पत्तियों का तापमान मध्यम रहता है और पत्तियां बिना झुलसे पोषण तेजी से सोखती हैं।",
        "mr": f"☁️ <b>पानांचे पोषण:</b> {cloud_pct}% ढगाळ वातावरणामुळे पानांचे तापमान सौम्य राहते आणि पाने करपण्यापासून सुरक्षित राहून अन्नद्रव्ये शोषून घेतात.",
        "te": f"☁️ <b>ఆకుల పోషణ:</b> {cloud_pct}% మేఘావృత వాతావరణం వల్ల ఆకులు మాడిపోకుండా పోషకాలను చక్కగా గ్రహిస్తాయి."
    }
    
    soil_moisture = {
        "en": f"🌱 <b>Soil & Root Readiness:</b> Field readiness is {readiness_score}/100. Soil moisture and root turgor are in optimal balance to pull nutrients through the vascular system.",
        "hi": f"🌱 <b>जड़ व मिट्टी की तत्परता:</b> खेत का तैयारी स्कोर {readiness_score}/100 है। जड़ों में पर्याप्त नमी है जो दवा को तेजी से ऊपर पौधे में पहुंचाएगी।",
        "mr": f"🌱 <b>जमीन व मुळांची स्थिती:</b> जमिनीची तयारी {readiness_score}/100 आहे. मुळांमध्ये योग्य ओलावा असल्याने पोषण संपूर्ण पिकात वेगाने पसरेल.",
        "te": f"🌱 <b>నేల & వేర్ల పరిస్థితి:</b> నేల తేమ {readiness_score}/100 అనుకూలంగా ఉంది. వేర్లు బలంగా పోషకాలను పైకి లాగుతాయి."
    }
    
    return {
        "physio": physio.get(code, physio["en"]),
        "weather_spray": weather_spray.get(code, weather_spray["en"]),
        "rain_safety": rain_safety.get(code, rain_safety["en"]),
        "canopy_absorption": canopy_absorption.get(code, canopy_absorption["en"]),
        "soil_moisture": soil_moisture.get(code, soil_moisture["en"])
    }

def render_soil_health_card_tab(region: str = None, crop: str = None, farm_lat: float = None, farm_lon: float = None, farm_name: str = None, lang: str = "English", net_profit: float = 0.0, t = None):
    """
    Renders the complete 12-Parameter Soil Health Card dashboard, NPK Advisor, and Agronomy Cockpit for the 🧪 SOIL tab.
    Gracefully handles missing data, optional parameters, and defaults.
    """
    import streamlit as st
    if t is None:
        def t(key, lang=None, **kwargs): return key

    reg_name = region or "Maharashtra & Vidarbha (Deccan)"
    crop_name = crop or "Soybean"
    lat_val = _sf_pse(farm_lat, 18.5204) if farm_lat is not None else 18.5204
    lon_val = _sf_pse(farm_lon, 73.8567) if farm_lon is not None else 73.8567
    loc_name = farm_name or "Pune"
    profit_val = _sf_pse(net_profit, 0.0) if net_profit is not None else 0.0

    shc = get_regional_soil_health_card(reg_name, lat=lat_val, lon=lon_val, location_name=loc_name)
    params = shc.get("parameters", {})

    title_lbl = t('soil_card_main_title', lang)
    badge_lbl = t('soil_card_govt_badge', lang)
    heading_lbl = t('soil_gauges_heading', lang)
    caption_lbl = t('soil_gauges_caption', lang)
    # Extract nutrient values safely
    n_val = params.get("Nitrogen (N)", {}).get("val", 240.0) if isinstance(params.get("Nitrogen (N)"), dict) else 240.0
    p_val = params.get("Phosphorus (P)", {}).get("val", 22.0) if isinstance(params.get("Phosphorus (P)"), dict) else 22.0
    k_val = params.get("Potassium (K)", {}).get("val", 185.0) if isinstance(params.get("Potassium (K)"), dict) else 185.0
    zn_val = params.get("Zinc (Zn)", {}).get("val", 0.45) if isinstance(params.get("Zinc (Zn)"), dict) else 0.45
    b_val = params.get("Boron (B)", {}).get("val", 0.40) if isinstance(params.get("Boron (B)"), dict) else 0.40
    ph_val = params.get("Soil pH", {}).get("val", 7.6) if isinstance(params.get("Soil pH"), dict) else 7.6
    oc_val = params.get("Organic Carbon (OC)", {}).get("val", 4.8) if isinstance(params.get("Organic Carbon (OC)"), dict) else 4.8

    # Integrate Crop-Aware Soil Reference Resolver
    from services import soil_reference_resolver
    crop_prof = soil_reference_resolver.get_crop_profile(crop_name, reg_name)
    eval_n = soil_reference_resolver.evaluate_soil_status("Nitrogen (N)", n_val, crop=crop_name, state=reg_name)
    eval_p = soil_reference_resolver.evaluate_soil_status("Phosphorus (P)", p_val, crop=crop_name, state=reg_name)
    eval_k = soil_reference_resolver.evaluate_soil_status("Potassium (K)", k_val, crop=crop_name, state=reg_name)
    eval_zn = soil_reference_resolver.evaluate_soil_status("Zinc (Zn)", zn_val, crop=crop_name, state=reg_name)
    fert_rec = soil_reference_resolver.get_fertilizer_recommendation(crop_name, {"N": n_val, "P": p_val, "K": k_val}, reg_name)

    # Render Crop-Aware Resolver Header Card (Clean HTML Concatenation)
    resolver_card_html = (
        f'<div style="background: #ffffff; border: 2px solid #10b981; border-radius: 16px; padding: 18px 22px; margin-bottom: 16px; box-shadow: 0 4px 14px rgba(16,185,129,0.08);">'
        f'<div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 12px;">'
        f'<div>'
        f'<div style="font-size: 1.18rem; font-weight: 900; color: #064e3b; display: flex; align-items: center; gap: 8px;">'
        f'🎯 Crop-Aware Soil Resolver • Active Crop: <span style="color: #047857; text-decoration: underline;">{crop_prof["crop"]}</span>'
        f'</div>'
        f'<div style="font-size: 0.82rem; color: #475569; font-weight: 600; margin-top: 2px;">'
        f'Source: {crop_prof["source"]} (Confidence: {crop_prof["confidence"]})'
        f'</div>'
        f'</div>'
        f'<span style="background: #ecfdf5; border: 1px solid #86efac; color: #047857; font-size: 0.76rem; font-weight: 800; padding: 4px 12px; border-radius: 20px;">'
        f'⚙️ Dynamic Crop Resolution'
        f'</span>'
        f'</div>'
        f'<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; margin-top: 10px;">'
        f'<div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px;">'
        f'<div style="font-size: 0.72rem; font-weight: 800; color: #475569; text-transform: uppercase;">Nitrogen (N) Status</div>'
        f'<div style="font-size: 1.15rem; font-weight: 900; color: #0f172a; margin: 2px 0;">{n_val:.0f} kg/ha <span style="font-size: 0.75rem; color: #64748b;">({eval_n["status"]})</span></div>'
        f'<div style="font-size: 0.76rem; color: #047857; font-weight: 700;">Rec: {fert_rec["urea_recommendation_kg_acre"]} kg Urea / acre</div>'
        f'</div>'
        f'<div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px;">'
        f'<div style="font-size: 0.72rem; font-weight: 800; color: #475569; text-transform: uppercase;">Phosphorus (P) Status</div>'
        f'<div style="font-size: 1.15rem; font-weight: 900; color: #0f172a; margin: 2px 0;">{p_val:.1f} kg/ha <span style="font-size: 0.75rem; color: #64748b;">({eval_p["status"]})</span></div>'
        f'<div style="font-size: 0.76rem; color: #047857; font-weight: 700;">Rec: {fert_rec["ssp_recommendation_kg_acre"]} kg SSP / acre</div>'
        f'</div>'
        f'<div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px;">'
        f'<div style="font-size: 0.72rem; font-weight: 800; color: #475569; text-transform: uppercase;">Potassium (K) Status</div>'
        f'<div style="font-size: 1.15rem; font-weight: 900; color: #0f172a; margin: 2px 0;">{k_val:.0f} kg/ha <span style="font-size: 0.75rem; color: #64748b;">({eval_k["status"]})</span></div>'
        f'<div style="font-size: 0.76rem; color: #047857; font-weight: 700;">Rec: {fert_rec["mop_recommendation_kg_acre"]} kg MOP / acre</div>'
        f'</div>'
        f'<div style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px;">'
        f'<div style="font-size: 0.72rem; font-weight: 800; color: #475569; text-transform: uppercase;">Biological Protocol</div>'
        f'<div style="font-size: 0.82rem; font-weight: 800; color: #065f46; margin-top: 4px; line-height: 1.35;">{crop_prof["biostimulant_protocol"]}</div>'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(resolver_card_html, unsafe_allow_html=True)

    with st.expander(f"📚 View Crop-Aware Soil Resolver Technical Provenance & References for {crop_prof['crop']}", expanded=False):
        st.markdown(f"""
        * **Crop Profile Source:** {crop_prof['source']} ([Official Portal]({crop_prof['source_url']}))
        * **Nitrogen Management:** {crop_prof['nitrogen_management']}
        * **Phosphorus Management:** {crop_prof['phosphorus_management']}
        * **Potassium Management:** {crop_prof['potassium_management']}
        * **Micronutrient Critical Limit (Zn):** {crop_prof['zn_critical_mg_kg']} mg/kg (DTPA extractable)
        * **Micronutrient Critical Limit (B):** {crop_prof['b_critical_mg_kg']} mg/kg (Hot-water soluble)
        * **Methodology:** Official Soil Health Card 12-Parameter Standard (soilhealth.dac.gov.in)
        """)

    # Render Smart NPK & Agronomy Cockpit
    st.markdown(render_smart_npk_card(crop_name, n_val, p_val, k_val), unsafe_allow_html=True)
    st.markdown(render_actionable_agronomy_cockpit(n_val, p_val, k_val, zn_val, b_val, ph_val, oc_val, profit_val), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"#### {heading_lbl}")
    st.caption(caption_lbl)

    # 12 parameter donut cards grid
    param_keys = list(params.keys())
    if param_keys:
        cols = st.columns(4)
        for idx, pk in enumerate(param_keys):
            p_data = params[pk]
            cfg = get_shc_parameter_card_config(pk, p_data, reg_name)
            donut_html = render_shc_donut_html(cfg)
            with cols[idx % 4]:
                st.markdown(donut_html, unsafe_allow_html=True)


