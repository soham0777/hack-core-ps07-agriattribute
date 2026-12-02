<div align="center">

<img src="docs/assets/agriattribute_hero.svg" alt="AgriAttribute AI — Causal Agronomic Decision & Yield Attribution Platform" width="100%"/>

<br/><br/>

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-059669?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)
[![Streamlit App](https://img.shields.io/badge/Live%20Platform-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://annam-iitrpr-hack-core-ps07-agriattribute-app-vtodss.streamlit.app/)
[![Causal Engine](https://img.shields.io/badge/Causal%20Engine-AIPW%20%2B%20T--Learner%20v2.2-0284c7?style=for-the-badge)](services/causal_engine.py)
[![Tests](https://img.shields.io/badge/Tests-62%20Passing-16a34a?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![Languages](https://img.shields.io/badge/Indic%20UX-9%20Languages-d97706?style=for-the-badge)](services/localization.py)

<p align="center">
  <strong>“Before you act, know why. After you act, know whether it worked.”</strong><br/>
  Counterfactual Biological Attribution, Soil-Climate Diagnostics &amp; CACP Farm Economics for Indian Smallholders<br/>
  <em>Syngenta Biologicals × ANNAM.AI (IIT Ropar) · Hack Core 2026 Problem Statement 07 · Team 15 BHOOMI</em>
</p>

<p align="center">
  <a href="https://annam-iitrpr-hack-core-ps07-agriattribute-app-vtodss.streamlit.app/"><strong>🚀 Live App</strong></a> ·
  <a href="#-the-problem-we-solve"><strong>Problem Statement</strong></a> ·
  <a href="#-synchronized-architecture--decision-flow"><strong>Architecture Flowchart</strong></a> ·
  <a href="#-data-sources--verified-provenance-atlas"><strong>Data Sources</strong></a> ·
  <a href="#-live-platform-ui-showcase"><strong>UI Tour</strong></a> ·
  <a href="#-verified-quantitative-benchmarks"><strong>Benchmarks</strong></a> ·
  <a href="#-quick-start--reproducibility"><strong>Quick Start</strong></a> ·
  <a href="#-team-15-bhoomi--credits"><strong>Team</strong></a>
</p>

</div>

---

## 🎯 The Problem We Solve

Indian smallholders adopting biostimulants and biofertilizers face four structural failures in existing agronomic software:

| Real-World Problem | Why Naive AI Fails Farmers | How AgriAttribute AI (`v2.2`) Fixes It |
| :--- | :--- | :--- |
| **1. Spurious Correlation Mistaken for Causality** | Standard regression & SHAP explain predictive variance $f(x)$, not whether a product caused extra yield $\tau(x)$ vs good soil/rain. | Separates prediction (`yield-ml-v2.2`) from causal estimation (**5-Fold Cross-Fitted AIPW + Log-Scale T-Learner**, cluster-robust 95% CIs, **VanderWeele E-Value** sensitivity, and `e(x)` overlap checks). |
| **2. The Pooled Multi-Crop $R^2$ Illusion** | Across crops ranging from `7.8 q/ac` (Tur) to `380 q/ac` (Sugarcane), predicting the *crop mean alone* scores Pooled $R^2 = 0.9940$. | Benchmarks models strictly on **Mean Within-Crop Held-Out $R^2$**, 5-fold `GroupKFold`, and Leave-One-Region-Out (**LORO**) spatial CV with per-crop 90% conformal bands. |
| **3. Unsafe Dose, Unit & Regulatory Drift** | Hardcoded EU/potato dose labels (`2.0 L/acre` Quantis), `ha`-vs-`acre` fertilizer cost mix-ups, Olsen $P$ vs $P_2O_5$ unit confusion, and prohibited antibiotics. | Enforces Syngenta India rates, `HA_TO_ACRE = 2.471` unit scaling, unified **DAC&FW Olsen P / NH4OAc K** limits, 2026–27 CCEA MSPs, and CIBRC safety (removing Streptocycline & fabricated `CropBio+`). |
| **4. Broken Field UX & Leaked API Keys** | Exposing OpenWeather keys in client JS, datacenter IP geolocation, broken 9-tab scrolling, and slow base64 stalls block farmers on mobile. | Zero client API secrets (keyless **Open-Meteo HTTPS + RainViewer** radar), responsive wrapped 9-tab SaaS layout across **9 Indian languages**, and cached packshot thumbnails. |

---

## 🔄 Synchronized Architecture & Decision Flow

<div align="center">
  <img src="docs/assets/causal_pipeline_flow.svg" alt="AgriAttribute AI End-to-End Decision and Causal Pipeline Flowchart" width="100%"/>
</div>

Every regional selector, soil slider, agromet telemetry pull, and biological dose change converges into one deterministic [`FieldContext`](services/field_context.py) before downstream engines run:

```mermaid
flowchart LR
    U["Farmer Workspace<br/>9 Languages · Belt & GPS Hub"] --> FC["Central FieldContext<br/>36 Zero-Leakage Features · HA/Acre Scale"]
    MET["Open-Meteo & RainViewer<br/>Live 5d Forecast · 45d GDD · Radar"] --> FC
    MCII["ANNAM.AI MCII AWS Network<br/>327 Indian Weather Stations"] --> FC
    SOIL["DAC&FW Soil Health Card<br/>14 Params · Olsen P & NH4OAc K"] --> FC
    MKT["Agmarknet 2.0 & CCEA MSP<br/>24-Commodity Archive · 2026-27 Rates"] --> FC

    FC --> YML["Yield Model (yield-ml-v2.2)<br/>Tuned RF · Conformal q90 · TreeSHAP"]
    FC --> CAU["Causal Engine (causal-aipw-v2.2)<br/>5-Fold AIPW + Log T-Learner + E-Value"]
    LV["LeafVision Screener<br/>MobileNetV3 OOD Gate + ExG/HSV Mask"] --> BIO["18 Verified Biologicals<br/>CIBRC/FCO Screened Dossiers"]

    YML --> SIM["5-Scenario & CACP Engine<br/>A2 · A2+FL · C2 Costs in Rs/acre"]
    CAU --> SIM
    BIO --> SIM
    SIM --> OUT["Action Verdict · AIPW ROI · KCC & WhatsApp · Gemini 2.5 Copilot"]
```

Deep architectural & modeling documentation:
[`SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) · [`MODEL_CARD.md`](docs/MODEL_CARD.md) · [`VALIDATION_REPORT.md`](docs/VALIDATION_REPORT.md) · [`AUDIT_2026-12.md`](docs/AUDIT_2026-12.md)

---

## 🌐 Data Sources & Verified Provenance Atlas

<div align="center">
  <img src="docs/assets/data_sources_atlas.svg" alt="AgriAttribute AI Official Data Sources and Provenance Matrix" width="100%"/>
</div>

Every telemetry feed, government table, and benchmark dataset carries explicit provenance metadata ([`DATA_PROVENANCE.md`](docs/DATA_PROVENANCE.md) & [`RESOURCES_DOSSIER.md`](docs/RESOURCES_DOSSIER.md)):

| Source / Registry | Link & Module | Coverage & Provenance Class | Role in Platform |
| :--- | :--- | :--- | :--- |
| **Open-Meteo HTTPS API** | [open-meteo.com](https://open-meteo.com/) · [`openweather_service.py`](services/openweather_service.py) | **Live Keyless API** (`temp`, `RH`, `wind`, 5-day rain prob, 45-day rolling `GDD` & `ET0`) | Real-time foliar spray readiness & thermal stress feature generation |
| **RainViewer + Esri / OSM** | [rainviewer.com](https://www.rainviewer.com/) · [`interactive_map_service.py`](services/interactive_map_service.py) | **Live Keyless Tiles** (`maxNativeZoom: 7`, zero client API keys in JS) | Interactive precipitation Doppler radar, wind stream & cloud overlay |
| **ANNAM.AI MCII AWS Network** | [CloudFront AWS Feed](https://d1b09mxwt0ho4j.cloudfront.net/default/WS_Device_Activity) · [`annam_mcii_service.py`](services/annam_mcii_service.py) | **Live + Cached AWS Feed** (`327` stations across 15 Indian States/UTs; unique `deviceid#topic` keys) | Hyperlocal AWS micro-climate ground truth synced to active farm GPS |
| **DAC&FW Soil Health Card** | [soilhealth.dac.gov.in](https://soilhealth.dac.gov.in/) · [`pricing_and_soil_engine.py`](services/pricing_and_soil_engine.py), [`soil_reference_resolver.py`](services/soil_reference_resolver.py) | **Govt Reference + Regional Baseline** (14 params; elemental Olsen $P$ `<10/10–25/>25` & $K$ `<110/110–280/>280`) | Soil nutrient diagnosis, deficiency donut plots & balanced NPK costing |
| **Agmarknet 2.0 & CCEA / CACP** | [agmarknet.gov.in](https://agmarknet.gov.in/) · [CACP](https://cacp.dacnet.nic.in/) · [`agmarknet_engine.py`](services/agmarknet_engine.py), [`cost_of_cultivation_service.py`](services/cost_of_cultivation_service.py) | **Historical Snapshot (`04–06 Sep 2026`, 24 commodities) + 2026–27 MSP & FRP (`₹365/q` Sugarcane)** | Realizable APMC spot pricing & itemized `A2` / `A2+FL` / `C2` CACP economics |
| **TNAU Agritech & CIBRC India** | [agritech.tnau.ac.in](https://agritech.tnau.ac.in/) · [`diseases.json`](data/tnau/diseases.json) | **Verified Institutional KB (CIBRC-screened)** | Crop disease advisories with Streptocycline removed per antibiotic phase-out |
| **Synthetic Parametric Trials** | [`data/field_trials.csv`](data/field_trials.csv) · [`offline_training_pipeline.py`](pipeline/offline_training_pipeline.py) | **Synthetic Benchmark Simulation (`is_synthetic=True`)** (`2,400` rows / `1,200` paired plots, 2021–25, `178 <= 0` lifts) | Stress-response benchmark calibration until empirical RCT CSVs are supplied |

### 🧪 Sample Verified Biological & Specimen Assets in Repository

| **Quantis® (Syngenta India)** | **Megafol® (Syngenta Global)** | **Isabion® (Syngenta India)** | **KRIBHCO NPK Consortia** | **Taegro® 370g (Agrigem UK)** | **Foliar Specimen Sample** |
| :---: | :---: | :---: | :---: | :---: | :---: |
| <img src="assets/biologicals/syngenta/quantis/quantis_packshot_clean.png" width="110" alt="Quantis Packshot"/> | <img src="assets/biologicals/syngenta/megafol/megafol_packshot_01.png" width="145" alt="Megafol Technical Sheet"/> | <img src="assets/biologicals/syngenta/isabion/isabion_packshot_01.jpg" width="110" alt="Isabion Packshot"/> | <img src="assets/biologicals/external/kribhco/kribhco_npk_consortia_packshot.png" width="110" alt="KRIBHCO NPK Consortia"/> | <img src="assets/biologicals/external/agrigem/taegro_370g_packshot.png" width="110" alt="Taegro 370g Packshot"/> | <img src="assets/leaf_samples/cotton_bacterial_blight.jpg" width="120" alt="Cotton Leaf Sample"/> |
| `0.4–0.8 L/acre` India label (`Soybean/Cotton/Wheat/Rice`) | `0.5–1.0 L/acre` (`Proline, Betaines 28%`) | `400 mL/acre` foliar (`FCO Sched. VI` note) | `250–500 mL/acre` Bio-NPK (`ICAR/CIBRC`) | `UK MAPP 19204` *(Not CIBRC India reg.)* | `LeafVision MobileNetV3` OOD-gated screening |

---

## 🖥️ Live Platform UI Showcase

*All screenshots below were captured directly from the verified running Streamlit application (`1440×900` desktop & tested down to `640×820` responsive mobile across English & Indic scripts).*

| Executive KPIs, Wrapped 9-Tab Nav & Field Mandi Grid | Keyless Live Weather & RainViewer Doppler Radar |
| :---: | :---: |
| <img src="docs/assets/ui_dashboard_overview.png" alt="AgriAttribute AI Dashboard Overview" width="100%"/> | <img src="docs/assets/ui_weather_radar.png" alt="AgriAttribute AI Live Weather Radar and Spray HUD" width="100%"/> |
| **18 Verified Biologicals & Fast Cached Thumbnails** | **Decision Card, Cross-Fitted AIPW CATE & Cluster-Boot CI** |
| <img src="docs/assets/ui_biologicals_catalog.png" alt="AgriAttribute AI Biologicals Catalog" width="100%"/> | <img src="docs/assets/ui_decision_causal_roi.png" alt="AgriAttribute AI Decision and Causal ROI" width="100%"/> |

---

## 📊 Verified Quantitative Benchmarks

### 1. Yield Prediction Benchmark (`yield-ml-v2.2`, Held-Out 2025 Temporal Split `n = 362`)

Why within-crop validation is mandatory: across crops spanning 50× yield scale, a trivial **`Crop_Mean_Baseline`** achieves **Pooled $R^2 = 0.9940$** while failing completely within crops (`-0.0634`). Production selection optimizes **Mean Within-Crop $R^2$** without leakage:

| Candidate Model | Held-Out Pooled $R^2$ | Pooled RMSE (`q/ac`) | **Mean Within-Crop $R^2$** | 5-Fold GroupKFold Within-Crop $R^2$ | LORO Spatial Within-Crop $R^2$ | Selection Rationale |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `Dummy_Mean` (Global) | `-0.0143` | `123.53` | `-3996.64` | — | — | Ignores crop biology |
| `Crop_Mean_Baseline` | `0.9940` | `9.53` | `-0.0634` | — | — | Proves pooled $R^2$ hides scale illusion |
| `Ridge_Linear` | `0.9896` | `12.51` | `-89.97` | — | — | Skewed by high-tonnage Sugarcane |
| `XGBoost` (Unweighted) | `0.9890` | `12.85` | `-137.04` | — | — | Fails on low-yield pulses/oilseeds |
| `Log_Ridge` (Scale-Invariant) | `0.9969` | `6.83` | `0.3853` | — | — | Strong scale-invariant linear benchmark |
| **`Random_Forest` (Production)** | **`0.9972`** | **`6.43`** | **`0.3921`** | **`0.3991 ± 0.0232`** | **`0.3089`** | Selected: positive $R^2$ across all 12 crops + native `TreeSHAP` |

### 2. Counterfactual Causal Attribution (`services/causal_engine.py`, `causal-aipw-v2.2`)

- **Cross-Fitted 5-Fold AIPW ATE:** **`+5.194 q/ac`** (`95% Cluster-Robust CI: [4.555, 5.832]` across `1,200` paired `experiment_id` clusters; `+7.18%` relative lift).
- **Sensitivity & Positivity:** Propensity overlap `[0.10, 0.90]` = **`100.0%`** (`Max SMD = 0.0`) · **VanderWeele–Ding E-Value = `2.57`**.
- **Individual CATE (`Log-Scale T-Learner` + `24×` Cluster Bootstrap):** Held-out paired lift correlation `r = 0.348` (`RMSE = 7.698 q/ac`), plus empirical `p01–p99` crop-specific **Out-of-Distribution (OOD)** feature guards.

---

## 🗂️ Repository Structure

```text
hack-core-ps07-agriattribute/
├── app.py                              # Responsive 9-tab Streamlit SaaS frontend & KPI shell
├── pyproject.toml                      # Ruff + Pytest project configuration
├── requirements.txt                    # Reproducible runtime dependencies
├── .streamlit/config.toml              # Production server settings (XSRF + CORS enabled)
├── pipeline/
│   └── offline_training_pipeline.py    # Parametric dataset generator + RF/LogRidge/LORO/Conformal trainer
├── services/
│   ├── field_context.py                # Single synchronized FieldContext & zero-leakage feature builder
│   ├── causal_engine.py                # Cross-fitted 5-fold AIPW + Log-scale T-learner + E-value + OOD guard
│   ├── decision_simulator.py           # 5-scenario counterfactual simulator & readiness scorer
│   ├── pricing_and_soil_engine.py      # 14-param SHC analyzer, regional baselines & 2026-27 MSP lookup
│   ├── soil_reference_resolver.py      # Canonical DAC&FW Olsen P / NH4OAc K threshold evaluator
│   ├── cost_of_cultivation_service.py  # Itemized CACP A2, A2+FL, C2 economics synced to decision simulator
│   ├── biological_catalog_service.py   # 18 CIBRC-screened products + cached lightweight packshot thumbnails
│   ├── biological_match_engine.py      # Agronomic & India-prioritized biological matching cards
│   ├── management_engine.py            # Management quality score & PyArrow-safe covariates DataFrame
│   ├── leafvision_engine.py            # MobileNetV3-Small non-leaf OOD gate + ExG/HSV lesion screener
│   ├── openweather_service.py          # Keyless Open-Meteo current, 5d forecast & 45d agromet feed
│   ├── interactive_map_service.py      # Keyless Leaflet + RainViewer Doppler radar & responsive Spray HUD
│   ├── annam_mcii_service.py           # ANNAM.AI MCII 327-station telemetry (unique deviceid#topic keys)
│   ├── annam_mcii_ui.py                # MCII station explorer, diurnal trend chart & clean India Leaflet map
│   ├── agmarknet_engine.py             # 24-commodity Agmarknet 2.0 APMC snapshot & 2026-27 MSP parity
│   ├── supabase_client.py              # Cloud Supabase / offline JSON farm memory ledger & SHA-256 KCC cert
│   ├── gemini_service.py               # Gemini 2.5 Flash copilot, offline agronomic expert & safe Web Speech
│   └── localization.py                 # Full 9-language translation matrix (en, hi, mr, pa, te, gu, kn, ta, bn)
├── data/                               # Paired benchmark CSVs, TNAU diseases JSON, Agmarknet & MCII cache
├── models/                             # Serialized yield-ml-v2.2 RF, causal-aipw-v2.2, TreeSHAP & bounds
├── assets/                             # Verified product PDFs, downscaled packshots & LeafVision specimens
├── docs/                               # Architecture, Model Card, Provenance, Validation Report, SVGs & PNGs
└── tests/                              # 62 automated pytest checks covering math, causal, vision, security & UI
```

---

## ⚡ Quick Start & Reproducibility

### 1. Local Installation

```bash
git clone https://github.com/soham0777/hack-core-ps07-agriattribute.git
cd hack-core-ps07-agriattribute
git checkout hydrogen/agriattribute-research-upgrade   # Recommended upgraded branch

python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Optional API Keys (Works Keyless Out of the Box)

Copy `.env.example` to `.env` *(never commit `.env`)* — every external portal has a clean local or keyless live fallback:

```env
OPENWEATHER_API_KEY=...   # Optional — Open-Meteo HTTPS + RainViewer run live with zero key
GEMINI_API_KEY=...        # Optional — Offline Agronomic Expert + IndicTrans2 active if unset
SUPABASE_URL=...          # Optional — Local JSON Farm Memory ledger active if unset
SUPABASE_KEY=...
```

On **Streamlit Community Cloud**, place optional keys in *App Settings → Secrets* (`OPENWEATHER_API_KEY`, `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`). Keep [`supabase_schema.sql`](docs/supabase_schema.sql) applied if connecting a fresh PostgreSQL project.

### 3. Re-Train Models & Launch

```bash
# Regenerate parametric field trials & train yield-ml-v2.2
python pipeline/offline_training_pipeline.py

# Fit & serialize cross-fitted AIPW / log-scale CATE artifacts (causal-aipw-v2.2)
python services/causal_engine.py

# Launch Streamlit platform
streamlit run app.py
```

### 4. Verify Code Quality, Syntax & All 62 Tests

```bash
pip install pytest ruff
python -m compileall -q app.py pipeline services tests
ruff check app.py pipeline services tests
python -m pytest -v
```

---

## ⚠️ Known Scope & Scientific Caveats

- **Synthetic Training Benchmark:** `data/field_trials.csv` is a stress-response parametric simulation calibrated to public DAC&FW/IMD/CCEA distributions (`is_synthetic=True`), **not** empirical multi-location Syngenta/ICAR RCT plot logs. Dropping real empirical logs into [`offline_training_pipeline.py`](pipeline/offline_training_pipeline.py) and re-running updates every downstream model automatically.
- **LeafVision Clinical Boundary:** [`leafvision_engine.py`](services/leafvision_engine.py) uses pretrained `MobileNetV3-Small` features as an **Out-of-Distribution (OOD) non-leaf rejection gate** paired with ExG/HSV lesion segmentation. It is an unvalidated visual screener (not a trained plant pathology classifier) and should be verified with a local Krishi Vigyan Kendra (KVK) before chemical sprays.
- **Market Feed Provenance:** Agmarknet APMC spot figures reflect a historical `04–06 Sep 2026` 24-commodity snapshot alongside statutory **2026–27 MSP & Sugarcane FRP (`₹365/q`)** schedules.

---

## 👥 Team 15 BHOOMI & Credits

<div align="center">

| Team Member | Role | GitHub Profile |
| :--- | :--- | :--- |
| **Soham Prabhakar Kadu** | Team Lead · Architecture, Causal ML & System Integration | [@soham0777](https://github.com/soham0777) |
| **Bhakti Ajay Kadam** | Agronomy, Soil Health & Biological Dossiers | [@Bhakti2709](https://github.com/Bhakti2709) |
| **Singireddy Prabhumitrareddy** | Telemetry, Agmarknet & Geospatial Engineering | [@prabhumitra123-debug](https://github.com/prabhumitra123-debug) |

**Hackathon Mentors:** *Dr. Shahbaz ([ANNAM.AI, IIT Ropar](https://annam.ai/))* · *Hana Hafer (Syngenta Biologicals)*  
**Upstream Competition Repo:** [annam-iitrpr/hack-core-ps07-agriattribute](https://github.com/annam-iitrpr/hack-core-ps07-agriattribute)

</div>
