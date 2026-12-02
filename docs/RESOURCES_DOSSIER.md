# AgriAttribute AI — Complete Data Sources, Scientific & Engineering Dossier (`v2.2`)

**Hack Core 2026 — Problem Statement 07 (Syngenta Biologicals × ANNAM.AI)**  
*Team 15 BHOOMI: Soham Prabhakar Kadu ([@soham0777](https://github.com/soham0777)), Bhakti Ajay Kadam ([@Bhakti2709](https://github.com/Bhakti2709)), Singireddy Prabhumitrareddy ([@prabhumitra123-debug](https://github.com/prabhumitra123-debug))*

---

## 1. Official Indian Government Portals & Agricultural Registries

| Resource Name | Statutory Authority / Ministry | Official Portal | Verified Usage & Caveats in AgriAttribute AI |
| :--- | :--- | :--- | :--- |
| **Agmarknet 2.0** | Directorate of Marketing & Inspection (DMI), MoA&FW | [agmarknet.gov.in](https://agmarknet.gov.in) | Archived 3-day APMC wholesale spot price snapshot (`04–06 Sep 2026`, 24 commodities in `data/agmarknet_daily_report.csv`). Explicitly labeled as historical snapshot archive rather than live intraday exchange telemetry. |
| **CACP MSP & FRP Schedule** | Commission for Agricultural Costs & Prices (CACP), MoA&FW | [cacp.dacnet.nic.in](https://cacp.dacnet.nic.in) | Official CCEA **2026–27 MSPs & Sugarcane FRP (`₹365/q`)** alongside itemized Cost `A2`, `A2+FL`, and `C2` tables scaled per acre (`HA_TO_ACRE = 2.47105381`). |
| **Soil Health Card (SHC) Manual** | Department of Agriculture & Farmers Welfare (DAC&FW) | [soilhealth.dac.gov.in](https://soilhealth.dac.gov.in) | Unified elemental nutrient cutoffs across all 5 modules: Available `N` (`<280 / 280–560 / >560`), Elemental Olsen `P` (`<10 / 10–25 / >25 kg/ha`), Elemental NH4OAc `K` (`<110 / 110–280 / >280 kg/ha`), plus 14 soil parameters (`12` SHC + `Ca/Mg`). Marked as regional baseline pending plot lab test. |
| **IMD KALP & Open-Meteo** | India Meteorological Department / Open-Meteo Archive | [mausam.imd.gov.in](https://mausam.imd.gov.in) / [open-meteo.com](https://open-meteo.com) | Keyless Open-Meteo HTTPS live current conditions, 5-day rain probability forecast, and rolling **45-day observed rainfall, GDD, `>=38°C` heat-stress days, ET₀, and `0–7 cm` moisture**, paired with crop phenology stages. |
| **ANNAM.AI MCII Network** | CoE AI in Agriculture, IIT Ropar (MoE) | CloudFront AWS Device Feed | Automatic Weather Station (AWS) live/cached telemetry (`327` stations loaded dynamically) synced automatically to the station closest to the farmer's selected district hub. |
| **TNAU Agritech & CIBRC** | Tamil Nadu Agricultural University & Central Insecticides Board | [agritech.tnau.ac.in](https://agritech.tnau.ac.in) / [cibrc.nic.in](https://cibrc.nic.in) | Crop protection references (`data/tnau/diseases.json`, `pests.json`) screened for regulatory safety (Streptocycline removed from Cotton Bacterial Blight per CIBRC antibiotic phase-out). |

---

## 2. Machine Learning, Causal Inference & Vision Architecture

| Component / Model | Scientific Citation / Method | Artifact / Module | Audited Behavior & Quantitative Metrics |
| :--- | :--- | :--- | :--- |
| **Tuned Random Forest Regressor (`yield-ml-v2.2`)** | Breiman (2001) + Scale-Aware Selection | `models/model.pkl` via `pipeline/offline_training_pipeline.py` | Selected over `Crop_Mean_Baseline` (`Within-Crop R² = -0.0634`), `XGBoost` (`-137.04`), and `Log_Ridge` (`0.3853`). Held-Out 2025: Pooled `R² = 0.9972`, **Mean Within-Crop `R² = 0.3921`**, 5-Fold `GroupKFold` Within-Crop `R² = 0.3991 ± 0.0232`, LORO Spatial Within-Crop `R² = 0.3089`, plus per-crop conformal `q90` bands. |
| **Doubly Robust Causal Engine (`causal-aipw-v2.2`)** | Chernozhukov et al. (*Econom. J.* 2018); Künzel et al. (*PNAS* 2019); VanderWeele & Ding (*Ann. Intern. Med.* 2017) | `services/causal_engine.py`, `models/causal_artifacts.pkl` | 5-fold cross-fitted AIPW (`ATE = +5.194 q/ac`, `95% CI [4.555, 5.832]`, `E-value = 2.57`, `100%` propensity overlap), log-scale GBR T-learner CATE (`r = 0.348`), 24x cluster-bootstrap CIs by `experiment_id`, and percentile OOD feature guards (`models/feature_bounds.json`). |
| **TreeSHAP Explainer** | Lundberg et al. (*Nat. Mach. Intell.* 2020) | In-memory `shap.TreeExplainer` + `decision_simulator.py` | Additive predictive feature decomposition (`Base + Soil + Weather + Bio`) cleanly separated from interventional CATE estimation. |
| **LeafVision Visual Screener** | Han et al. (*EAAI* 2026) / PyTorch `MobileNetV3-Small` | `services/leafvision_engine.py` | Active `MobileNetV3-Small` feature extractor with **non-leaf OOD rejection gate** (rejects product packshots and blank frames) and HSV/ExG spatial segmentation (`perf_counter` latency). Scoped as preliminary symptom screening (not pathogen classification). |
| **Google Gemini 2.5 Flash Co-Pilot** | Google Gemini REST API (`x-goog-api-key`) | `services/gemini_service.py` | Context-aware 9-language Q&A + image attachment + JSON-escaped Web Speech playback with deterministic domain fallback when offline/unkeyed. |

---

## 3. Security, Privacy & Cloud Integrations

| Layer / Integration | Endpoint / Mechanism | Security & Privacy Controls |
| :--- | :--- | :--- |
| **Keyless Weather & Doppler Radar** | Open-Meteo HTTPS + RainViewer (`maxNativeZoom: 7`) + Esri World Imagery | Zero third-party API keys embedded in browser HTML/JS; `escapeHtml()` DOM sanitization across interactive popups (`services/interactive_map_service.py`). |
| **Farm Memory PostgreSQL Ledger** | Supabase PostgreSQL (optional) + Local JSON/Excel/CSV | Schema aligned (`is_sample`, `record_type`, RLS policy templates in `docs/supabase_schema.sql`); `kcc_attestation_hash` computed via SHA-256 (`services/supabase_client.py`). No hardcoded project tokens. |
| **Streamlit Transport & Location** | `.streamlit/config.toml` + District Hub Presets | `enableXsrfProtection = true`, `enableCORS = true`, HTML-escaped LLM responses, JSON-escaped Web Speech JS, zero GeoIP / plain-HTTP `ip-api.com` calls. |

---

## 4. Verified Biological Inputs & Label Compliance

18 verified commercial formulations (`services/biological_catalog_service.py`) replacing earlier unverified mock entries:
- **Syngenta India Registered Formulations:** **Quantis®** (`1000–2000 ml/ha`, India abiotic stress biostimulant), **Isabion®** (`1.0–2.0 L/ha`, flagged for FCO Schedule VI protein-hydrolysate compliance verification), **Epivio® Energy** (`10–20 ml/kg` pre-sowing seed dressing).
- **International / Valagro Sheets:** **Megafol®**, **YieldON®**, **Talete®**, **Viva®**, **Vixeran®**, **MC Cream® / Extra®**, plus **Taegro® 370g** (**UK MAPP `19204`**, flagged explicitly as *Not CIBRC-registered in India*).
- **KRIBHCO Cooperative Bio-Fertilizers:** *Azotobacter*, *Azospirillum*, *Rhizobium*, PSB, KMB, ZSB, *Acetobacter*, and NPK Liquid Consortia.

---

## 5. Multilingual Interface & Testing Infrastructure

- **9 Indian Languages (`services/localization.py`):** 100% key and format-placeholder parity (`501+` keys) across English (`en`), Hindi (`hi`), Marathi (`mr`), Punjabi (`pa`), Telugu (`te`), Gujarati (`gu`), Kannada (`kn`), Tamil (`ta`), and Bengali (`bn`).
- **Automated Verification (`tests/`, `.github/workflows/ci.yml`):** `ruff` static lint checks + `pytest` suite spanning core attribution math, causal CIs & OOD detection, synthetic data provenance, LeafVision OOD rejection, web security (XSRF, CORS, zero key leak, zero GeoIP), DAC&FW soil/2026-27 MSP parity, 9-language parity, and Streamlit `AppTest` navigation/language reruns.
