# System Architecture — AgriAttribute AI (`v2.2`)

**Hack Core 2026 — Problem Statement 07 (Syngenta Biologicals × ANNAM.AI, IIT Ropar)**  
*Team 15 BHOOMI: Soham Prabhakar Kadu ([@soham0777](https://github.com/soham0777)), Bhakti Ajay Kadam ([@Bhakti2709](https://github.com/Bhakti2709)), Singireddy Prabhumitrareddy ([@prabhumitra123-debug](https://github.com/prabhumitra123-debug))*

---

## 1. Visual Pipeline Flow

<p align="center">
  <img src="./assets/causal_pipeline_flow.svg" alt="AgriAttribute AI End-to-End Synchronized Decision and Causal Attribution Architecture" width="100%"/>
</p>

---

## 2. Runtime Execution Architecture (`app.py`)

Every user interaction executes inside Streamlit with `enableXsrfProtection = true` and `enableCORS = true` (`.streamlit/config.toml`):

1. **Responsive SaaS Web Shell & Control Strip (`app.py`):**
   - Always-rendered unified CSS design system (`_SAAS_GLOBAL_CSS`) ensuring clean single-row wrapped navigation across all 9 tabs (`1440px` desktop) and clean mobile responsiveness without truncated pills or broken CSS after reruns.
   - Non-truncating top selectors for **Language** (9 Indian languages), **Agro-Climatic Belt**, and **District Agri Hub (`lat`, `lon`)**, plus a **4-Card Executive Verdict & KPI Strip** visible above the fold.
2. **Live Agrometeorology & Weather Telemetry (`services/openweather_service.py`):**
   - `fetch_live_current_weather(lat, lon)` + `fetch_live_5day_forecast(lat, lon)` via OpenWeather (when configured) with automatic **keyless Open-Meteo HTTPS** primary/fallback execution.
   - `fetch_seasonal_agromet_summary(lat, lon, past_days=45)` fetching real rolling 45-day rainfall, heat-stress days (`>= 38°C`), GDD (base `10°C`), 7-day ET₀, and topsoil moisture (`0–7 cm`).
3. **Synchronized Soil, Market & Central Context (`services/field_context.py`):**
   - Computes regional Soil Health Card (`get_regional_soil_health_card(region, lat, lon, location_name)`) once and propagates identical nutrient values across Soil gauges, LeafVision, Gemini AI, Cost sheet, and ML models.
   - Maps crop economics to CCEA 2026-27 MSPs + archived Agmarknet snapshot (`04–06 Sep 2026`) alongside `selected_bio_product` and user dosage (`L/acre`).
   - Pins model inference `bio_dosage_l_ha` to `TRAINED_BIO_DOSE[crop]` (`36` zero-leakage features) while scaling economic input costs accurately per acre (`HA_TO_ACRE = 2.47105381`).
4. **Dual Yield + Causal Engine (`services/decision_simulator.py`, `services/causal_engine.py`):**
   - **Yield Prediction (`models/model.pkl`):** Tuned `RandomForestRegressor` (`yield-ml-v2.2`) evaluated by **Mean Within-Crop Held-Out 2025 $R^2$ (`0.3921`)**, 5-fold `GroupKFold`, LORO spatial CV, and per-crop split-conformal `q90` uncertainty bands.
   - **Counterfactual CATE (`models/causal_artifacts.pkl`):** 5-fold cross-fitted **Doubly Robust AIPW** (`Global ATE = +5.194 q/ac`, `E-value = 2.57`, `100%` overlap) + log-scale `GradientBoostingRegressor` T-learner + 24x cluster-bootstrap 95% CIs grouped by `experiment_id`, plus empirical `p01–p99` OOD alerts (`models/feature_bounds.json`).
5. **9 Operational Web Workspaces:**
   - **Field & Mandi:** Sub-tabs for *Regional Crops & Acreage*, *Agmarknet 2.0 (24 Commodities)*, and *ANNAM.AI MCII Station Network (`327` stations synced to active hub coordinates)*.
   - **Soil Health:** Unified 14-parameter DAC&FW elemental Olsen `P` / NH4OAc `K` diagnosis, non-colliding donut cards, and SHC cockpit.
   - **Weather & Radar:** Unified live status banner, zero-key Leaflet map (`Open-Meteo` + `RainViewer maxNativeZoom: 7` + `escapeHtml`), wind drift meter, 5-day & 45-day telemetry, and IMD KALP phenology advisory.
   - **Management:** Organized into *Agronomic Cockpit & Gaps*, *LeafVision Foliar Screener (`MobileNetV3-Small` OOD Gate + spatial mask)*, and *Farm Memory & Cloud Ledger (`Supabase` SHA-256 + XLSX/CSV/SQL)*.
   - **Biologicals:** Uniform packshot gallery across 18 verified products with India-label prioritization and UK MAPP `19204` compliance badges.
   - **Yield & SHAP / Cost (CACP) / Decision & ROI / AI Copilot:** Synchronized waterfall attribution + Model Governance, CACP C2 break-even sheet, AIPW Causal ROI & 5-Scenario comparison, WhatsApp export, and XSS-safe Gemini 2.5 Voice/Chat.

---

## 3. Repository Directory Structure

```text
hack-core-ps07-agriattribute/
├── app.py                              # Responsive Streamlit shell & 9 localized operational workspaces
├── pipeline/
│   └── offline_training_pipeline.py    # Synthetic paired generator, within-crop benchmark, LORO CV & conformal bounds
├── services/
│   ├── field_context.py                # 36-feature central synchronizer & unit converter (HA_TO_ACRE)
│   ├── decision_simulator.py           # 5-scenario optimizer, soil sufficiency & sequential SHAP attribution
│   ├── causal_engine.py                # Cross-fitted AIPW, log-scale T-learner, bootstrap SE, E-value & OOD checks
│   ├── leafvision_engine.py            # MobileNetV3-Small OOD non-leaf gate + ExG/HSV lesion segmentation
│   ├── openweather_service.py          # Keyless Open-Meteo current + 5d + 45d agromet & OWM fallback
│   ├── interactive_map_service.py      # Zero-key Open-Meteo + RainViewer Leaflet widget with XSS escaping
│   ├── annam_mcii_service.py / _ui.py  # ANNAM.AI CloudFront 327 AWS feed & coordinate-nearest station UI
│   ├── pricing_and_soil_engine.py      # DAC&FW SHC distributions, smart NPK cards & 2026-27 MSP baselines
│   ├── soil_reference_resolver.py      # Crop-aware nutrient thresholds (elemental Olsen P & NH4OAc K)
│   ├── agmarknet_engine.py             # Archived Agmarknet 2.0 snapshot parser (04-06 Sep 2026)
│   ├── cost_of_cultivation_service.py  # CACP Cost A2, A2+FL, C2 break-even & synced scenario matrix
│   ├── biological_catalog_service.py   # 18 regulatory-screened biological products & packshot mapping
│   ├── biological_match_engine.py      # Crop/stage/stress compatibility scorer & uniform gallery UI
│   ├── management_engine.py            # Controllable farm management form, scorecards & gap analyzer
│   ├── supabase_client.py              # PostgreSQL + local Farm Memory ledger, SHA-256 KCC cert & XLSX/CSV
│   ├── gemini_service.py               # x-goog-api-key Gemini 2.5 Flash + escaped Web Speech fallback
│   ├── localization.py                 # 501+ verified keys across 9 Indian agricultural languages
│   └── indictrans_service.py / tnau_service.py
├── models/                             # Serialized RF, causal AIPW, feature schema, feature bounds & metrics JSONs
├── data/                               # Synthetic trials CSV, Agmarknet archive, MCII cache, TNAU IPM JSONs
├── assets/                             # Verified product packshots, feature art & reference leaf samples
├── docs/                               # Architecture, Model Card, Validation, Provenance, Audit & SVG visuals
├── tests/                              # 61 automated pytest checks (math, causal, market/soil, security, i18n, UI)
└── .github/workflows/                  # Ruff + pytest CI & Playwright app keep-alive monitor
```
