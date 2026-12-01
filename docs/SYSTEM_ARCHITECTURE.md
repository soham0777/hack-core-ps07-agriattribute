# System Architecture — AgriAttribute AI (`v2.2`)

## 1. Execution Flow (`app.py`)

Every user interaction runs inside Streamlit with `enableXsrfProtection = true` and `enableCORS = true` (`.streamlit/config.toml`):

1. **Model Loading (`load_ml_pipeline`):** Loads `models/model.pkl` (`RandomForestRegressor`), compiles in-memory `shap.TreeExplainer`, and loads governance metadata (`models/model_metrics.json`, `models/model_version.json`, `models/feature_schema.json`).
2. **Location & Agro-Climatic Selection:** Uses privacy-safe agricultural hub presets and manual lat/lon sync (`REGION_COORDS`), eliminating external GeoIP requests.
3. **Live Weather & 45-Day Agromet Ingestion (`services/openweather_service.py`):**
   - Calls `fetch_live_current_weather(lat, lon)` and `fetch_live_5day_forecast(lat, lon)` (OpenWeather when configured, automatic **keyless Open-Meteo HTTPS** fallback).
   - Calls `fetch_seasonal_agromet_summary(lat, lon, past_days=45)` to measure rolling 45-day rainfall, heat-stress days (`>= 38°C`), GDD (base `10°C`), next-7-day ET₀, topsoil moisture (`0–7 cm`), and 24-hour precipitation probability.
4. **Synchronized Soil, Market & Field Context (`services/field_context.py`):**
   - Computes regional Soil Health Card (`get_regional_soil_health_card(region, lat, lon, location_name)`) once and passes the identical nutrient state across all tabs and inference paths.
   - Syncs official 2026-27 MSPs and archived Agmarknet snapshot (`04–06 Sep 2026`) alongside user-selected `selected_bio_product` and dosage (`L/acre`).
   - Constructs a 36-feature vector (`ENCODED_COLUMNS`) via `FieldContext.to_feature_dataframe()`, pinning model `bio_dosage_l_ha` to `TRAINED_BIO_DOSE[crop]` while scaling economic cost accurately by farmer dose.
5. **Dual Yield + Causal Decision Engine (`services/decision_simulator.py`, `services/causal_engine.py`):**
   - `simulate_5_scenarios(...)` computes 5 management scenarios, Mitscherlich-Baule soil sufficiency optimums (converting per-ha soil nutrient gaps accurately via `HA_TO_ACRE = 2.47105381`), split-conformal per-crop residual error bands (`crop_error_band`), and sequential counterfactual decomposition (`decompose_yield`).
   - `estimate_field_cate(field_ctx)` evaluates counterfactual CATE $\hat{\tau}(x) = \hat{Y}_1(x) - \hat{Y}_0(x)$ from `models/causal_artifacts.pkl` with 95% cluster-bootstrap intervals, propensity positivity overlap checks, VanderWeele E-values, and percentile OOD feature alerts (`models/feature_bounds.json`).
6. **9 Localized Operational Subsystems:**
   - **Field:** Crop concentration & Agmarknet 2.0 snapshot explorer + ANNAM MCII station network (`327` stations loaded dynamically in `services/annam_mcii_ui.py`).
   - **Soil:** Unified DAC&FW 12-parameter SHC thresholds (elemental Olsen `P <10 / 10–25 / >25`, `K <110 / 110–280 / >280`).
   - **Weather:** Keyless Open-Meteo + RainViewer (`maxNativeZoom: 7`) Leaflet map (`services/interactive_map_service.py` — zero client API keys).
   - **Management & LeafVision (`services/management_engine.py`, `services/leafvision_engine.py`):** Controllable agronomic form + `MobileNetV3-Small` non-leaf OOD gate + ExG/HSV lesion segmentation + TNAU agritech lookup (`CropBio+` and Streptocycline removed).
   - **Biologicals (`services/biological_catalog_service.py`):** Verified Indian label dosages (`Quantis`, `Isabion`, `Epivio Energy`) and explicit UK MAPP `19204` (`Taegro`) jurisdiction flags.
   - **Yield & SHAP / Cost (CACP) / Causal ROI / AI Chat (`services/gemini_service.py`, `services/supabase_client.py`):** Synchronized CACP A2+FL / C2 worksheet (`render_cost_of_cultivation_tab(..., sim_scenarios=...)`), AIPW diagnostics, escaped XSS-safe Gemini Voice/Chat, and SHA-256 attested Supabase/local Farm Memory logging.
