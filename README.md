<div align="center">

<img src="docs/assets/agriattribute_hero.svg" alt="AgriAttribute AI — Counterfactual Yield Attribution & Farmer Decision Platform" width="100%"/>

<br/><br/>

[![CI Status](https://img.shields.io/github/actions/workflow/status/soham0777/hack-core-ps07-agriattribute/ci.yml?branch=main&style=for-the-badge&logo=githubactions&logoColor=white&label=CI%20Build)](https://github.com/soham0777/hack-core-ps07-agriattribute/actions/workflows/ci.yml)
[![Live App](https://img.shields.io/badge/Live%20Platform-Launch%20Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://hack-core-ps07-agriattribute-owurehhkah57avqs7qrjfm.streamlit.app/)
[![Causal Engine](https://img.shields.io/badge/Causal%20Engine-AIPW%20%2B%20T--Learner%20v2.2-0284c7?style=for-the-badge)](services/causal_engine.py)
[![Tests](https://img.shields.io/badge/Automated%20Tests-63%20Passing-16a34a?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![Indic UX](https://img.shields.io/badge/Languages-9%20Indian%20Scripts-d97706?style=for-the-badge)](services/localization.py)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-059669?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)

<p align="center">
  <strong>“Before you act, know why. After you act, know whether it worked.”</strong><br/>
  Counterfactual Biological Attribution, Soil-Climate Diagnostics &amp; CACP Farm Economics for Indian Smallholders<br/>
  <em>Syngenta Biologicals × ANNAM.AI (IIT Ropar) · Hack Core 2026 Problem Statement 07 · Team 15 BHOOMI</em><br/>
  <strong>Result: Team BHOOMI, Final 6 among 556 applications, HACK CORE 2026 (ANNAM.AI, IIT Ropar), selected for the Build Sprint</strong>
</p>

**[🚀 Live Platform](https://hack-core-ps07-agriattribute-owurehhkah57avqs7qrjfm.streamlit.app/)** · **[🌱 The Problem](#-the-problem-in-four-numbers)** · **[🎬 Watch Live Tour](#-watch-the-platform-in-action)** · **[🧪 Interactive Scenarios](#-change-one-field-condition-see-what-shifts)** · **[🔄 Architecture](#-how-agriattribute-thinks)** · **[🌐 Data Sources](#-data-sources--verified-biological-assets)** · **[📊 Benchmarks](#-within-crop--aipw-validation)** · **[⚡ Quick Start](#-quick-start--reproducibility)**

</div>

---

## 🌱 The Problem, in Four Numbers

| | |
|---:|---|
| **50× yield scale gap** | spans Indian crops from `7.8 q/ac` (Tur) to `380 q/ac` (Sugarcane) — predicting the *crop mean alone* fakes a **Pooled $R^2 = 0.9940$** while failing completely inside any crop (`Within-Crop R² = -0.0634`). |
| **178 / 1,200 paired plots** | realize **zero or negative difference (`<= 0 q/ac`)** when moisture, baseline soil fertility, or application timing is unfavorable — blind positive ROI multipliers mislead smallholders. |
| **327 AWS sensors + 14 soil metrics** | across India must synchronize uniformly in `kg/ha` vs `₹/acre` (`HA_TO_ACRE = 2.471`) without confusing elemental **Olsen $P$** (`<10 / 10–25 / >25`) with fertilizer $P_2O_5$. |
| **0 leaked client keys** | in browser JavaScript — live weather, RainViewer Doppler radar, and 9-language farmer voice guidance operate keyless via **Open-Meteo HTTPS** with full XSRF/CORS & HTML-escaping hardening. |

## 💡 Our Answer

> **AgriAttribute AI locks soil chemistry, live Open-Meteo agromet, ANNAM.AI AWS telemetry, and CCEA 2026–27 economics into one synchronized `FieldContext`, separates predictive SHAP (`yield-ml-v2.2`) from cross-fitted Doubly Robust AIPW causation (`causal-aipw-v2.2`), and explains both clearly across 9 Indian languages.**

---

## 🎬 Watch the Platform in Action

<div align="center">
  <a href="https://hack-core-ps07-agriattribute-owurehhkah57avqs7qrjfm.streamlit.app/">
    <img src="docs/assets/agriattribute_live_tour.gif" alt="AgriAttribute AI v2.2 Live Interactive Tour Across All Views" width="100%"/>
  </a>
  <br/>
  <sub>Live capture cycling across all upgraded SaaS views: Executive KPIs → Open-Meteo &amp; RainViewer Radar → 18 Biologicals Packshots → Cross-Fitted AIPW Decision &amp; ROI → Synchronized Coimbatore Sugarcane CACP → 9-Language Hindi UI. Click the preview to open the <a href="https://hack-core-ps07-agriattribute-owurehhkah57avqs7qrjfm.streamlit.app/">live Streamlit Cloud app</a>.</sub>
</div>

---

## 🧪 Change One Field Condition, See What Shifts

Every tab reacts deterministically to real agronomic state changes rather than static templates:

| Field Action / Input | What Changes in AgriAttribute (`v2.2`) | Why It Works That Way |
| :--- | :--- | :--- |
| Switch Hub to **Coimbatore (`Sugarcane`)** during high rain | Status shifts to `⚠️ Delay Spray (Weather)` (`Rain risk 97%`), CACP floor updates to `₹373/q`, `Selling Price` clamps cleanly above `₹100/q` | Prevents washing off foliar sprays & uses CCEA Sugarcane FRP instead of hardcoded ₹500 min bounds |
| Upload a **product bottle** or blank card to LeafVision | 🛑 **`NON_LEAF_OOD` Rejection Gate** blocks lesion scoring | `MobileNetV3-Small` cosine similarity & ExG tissue gates block hallucinated 99% leaf confidence on bottles |
| Wind speed jumps **`> 15 km/h`** on Radar HUD | Spray Readiness drops with **Drift Alert** in HUD & AI Copilot | Biophysical drift window checks real wind & humidity telemetry from keyless Open-Meteo / MCII |
| Inspect **Soil `pH 7.7` + Olsen `P 16.4 kg/ha`** | Shows **`Optimal pH`** (`6.5–7.8`) and **`Medium P`** uniformly across all tabs | Unified DAC&FW thresholds (`soil_reference_resolver.py`) + single shared `FieldContext` |
| Switch **Mamidipalle `#1` (`NARL`) vs Chandigarh `#1`** | Leaflet opens exact station marker with rounded `XX.X %` humidity | Globally unique compound `deviceid#topic` IDs (`327/327`) eliminate `DeviceId #1` collisions |

---

## 🔄 How AgriAttribute Thinks

<div align="center">
  <img src="docs/assets/causal_pipeline_flow.svg" alt="AgriAttribute AI Synchronized Decision and Causal Pipeline Flowchart" width="100%"/>
</div>

<details>
<summary><b>🔎 Expand Interactive Mermaid Flow &amp; Deep Technical Documents</b></summary>

```mermaid
flowchart LR
    U["Farmer Workspace<br/>9 Languages · Belt & GPS Hub"] --> FC["Central FieldContext<br/>36 Zero-Leakage Features · HA/Acre"]
    MET["Open-Meteo & RainViewer<br/>Live 5d Forecast · 45d GDD · Radar"] --> FC
    MCII["ANNAM.AI MCII Network<br/>327 Indian AWS Stations"] --> FC
    SOIL["DAC&FW Soil Health Card<br/>14 Params · Olsen P & NH4OAc K"] --> FC
    MKT["Agmarknet 2.0 & CCEA MSP<br/>24-Commodity Snapshot · 2026-27"] --> FC

    FC --> YML["Yield Model (yield-ml-v2.2)<br/>Tuned RF · Conformal q90 · TreeSHAP"]
    FC --> CAU["Causal Engine (causal-aipw-v2.2)<br/>5-Fold AIPW + Log T-Learner + E-Value"]
    LV["LeafVision Screener<br/>MobileNetV3 OOD Gate + ExG Mask"] --> BIO["18 Verified Biologicals<br/>CIBRC / FCO Screened"]

    YML --> SIM["5-Scenario & CACP Engine<br/>A2 · A2+FL · C2 Economics (Rs/ac)"]
    CAU --> SIM
    BIO --> SIM
    SIM --> OUT["Action Verdict · AIPW ROI · KCC & WhatsApp · Gemini 2.5 Copilot"]
```

- [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) — Modular architecture, session state & unit invariants
- [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md) — `yield-ml-v2.2`, `causal-aipw-v2.2` & `LeafVision` intended boundaries
- [`docs/VALIDATION_REPORT.md`](docs/VALIDATION_REPORT.md) — Holdout, 5-fold GroupKFold, LORO Spatial CV & AIPW CIs
- [`docs/AUDIT_2026-12.md`](docs/AUDIT_2026-12.md) — Full Phase-1 & Phase-2 defect resolution ledger

</details>

---

## 🌐 Data Sources & Verified Biological Assets

<div align="center">
  <img src="docs/assets/data_sources_atlas.svg" alt="AgriAttribute AI Verified Public Data Sources and Provenance Matrix" width="100%"/>
</div>

Every telemetry stream and label claim is explicitly classified in [`docs/DATA_PROVENANCE.md`](docs/DATA_PROVENANCE.md) & [`docs/RESOURCES_DOSSIER.md`](docs/RESOURCES_DOSSIER.md):

| Data Feed / Institutional Registry | Live / Official Link | Coverage & Classification | Module |
| :--- | :--- | :--- | :--- |
| **Open-Meteo HTTPS API** | [open-meteo.com](https://open-meteo.com/) | **Live Keyless API** (Current, 5-day rain prob, 45-day rolling GDD & ET₀) | [`openweather_service.py`](services/openweather_service.py) |
| **RainViewer + Esri / OSM** | [rainviewer.com](https://www.rainviewer.com/) | **Live Keyless Tiles** (Doppler radar & wind streamlines; 0 client keys) | [`interactive_map_service.py`](services/interactive_map_service.py) |
| **ANNAM.AI MCII AWS Network** | [CloudFront AWS Feed](https://d1b09mxwt0ho4j.cloudfront.net/default/WS_Device_Activity) | **Live + Cached AWS Telemetry** (`327` stations, unique `deviceid#topic`) | [`annam_mcii_service.py`](services/annam_mcii_service.py) |
| **DAC&FW Soil Health Card** | [soilhealth.dac.gov.in](https://soilhealth.dac.gov.in/) | **Govt Reference + Baseline** (14 params, Olsen $P$ & NH₄OAc $K$) | [`pricing_and_soil_engine.py`](services/pricing_and_soil_engine.py) |
| **Agmarknet 2.0 & CCEA / CACP** | [agmarknet.gov.in](https://agmarknet.gov.in/) · [CACP](https://cacp.dacnet.nic.in/) | **Snapshot (`04–06 Sep 2026`) + 2026–27 MSP & FRP (`₹365/q` Sugarcane)** | [`agmarknet_engine.py`](services/agmarknet_engine.py) |
| **TNAU Agritech & CIBRC India** | [agritech.tnau.ac.in](https://agritech.tnau.ac.in/) | **Institutional KB** (Streptocycline removed per CIBRC antibiotic rule) | [`diseases.json`](data/tnau/diseases.json) |
| **Parametric Field Trials** | [`data/field_trials.csv`](data/field_trials.csv) | **Synthetic Benchmark Simulation (`is_synthetic=True`)** (`1,200` paired plots) | [`offline_training_pipeline.py`](pipeline/offline_training_pipeline.py) |

### 🧬 Product Dossier & Specimen Assets in Repository

<div align="center">
<table>
<tr>
<td align="center" width="16.6%"><img src="assets/biologicals/syngenta/quantis/quantis_packshot_clean.png" height="92" alt="Quantis Packshot"/><br/><b>Quantis®</b><br/><sub><code>0.4–0.8 L/ac</code> India label<br/>Syngenta Biologicals</sub></td>
<td align="center" width="16.6%"><img src="assets/biologicals/syngenta/megafol/megafol_packshot_01.png" height="92" alt="Megafol Sheet"/><br/><b>Megafol®</b><br/><sub><code>0.5–1.0 L/ac</code> Osmoprotect<br/>Proline · Betaines 28%</sub></td>
<td align="center" width="16.6%"><img src="assets/biologicals/syngenta/isabion/isabion_packshot_01.jpg" height="92" alt="Isabion Packshot"/><br/><b>Isabion®</b><br/><sub><code>400 mL/ac</code> Foliar Rate<br/>FCO Sched. VI noted</sub></td>
<td align="center" width="16.6%"><img src="assets/biologicals/external/kribhco/kribhco_npk_consortia_packshot.png" height="92" alt="KRIBHCO NPK"/><br/><b>KRIBHCO NPK</b><br/><sub><code>250–500 mL/ac</code> Bio-NPK<br/>ICAR / CIBRC Aligned</sub></td>
<td align="center" width="16.6%"><img src="assets/biologicals/external/agrigem/taegro_370g_packshot.png" height="92" alt="Taegro 370g"/><br/><b>Taegro® 370g</b><br/><sub><code>UK MAPP 19204</code><br/>*(Not CIBRC India Reg.)*</sub></td>
<td align="center" width="16.6%"><img src="assets/leaf_samples/cotton_bacterial_blight.jpg" height="92" alt="Leaf Specimen"/><br/><b>LeafVision</b><br/><sub><code>MobileNetV3</code> OOD Gate<br/>ExG / HSV Lesion Mask</sub></td>
</tr>
</table>
</div>

---

## 🖥️ Inside the Live Platform (`1440×900` & Mobile Tested)

<div align="center">
<table>
<tr>
<td align="center" width="33.3%"><img src="docs/assets/ui_dashboard_overview.png" width="100%" alt="Executive KPIs and Wrapped Tabs"/><br/><b>1 · Executive KPIs &amp; Field Mandi</b><br/><sub>9 wrapped tabs · zero clipping</sub></td>
<td align="center" width="33.3%"><img src="docs/assets/ui_weather_radar.png" width="100%" alt="Doppler Radar and Spray HUD"/><br/><b>2 · Live Doppler Radar &amp; HUD</b><br/><sub>Keyless Open-Meteo + RainViewer</sub></td>
<td align="center" width="33.3%"><img src="docs/assets/ui_biologicals_catalog.png" width="100%" alt="18 Verified Biologicals Catalog"/><br/><b>3 · Verified Biologicals Catalog</b><br/><sub>18 products · cached compact thumbs</sub></td>
</tr>
<tr>
<td align="center" width="33.3%"><img src="docs/assets/ui_decision_causal_roi.png" width="100%" alt="Decision Card and AIPW Causal Engine"/><br/><b>4 · AIPW Causal Engine &amp; ROI</b><br/><sub>Cross-fitted CATE · E-Value · CI</sub></td>
<td align="center" width="33.3%"><img src="docs/assets/ui_sugarcane_cacp_live.png" width="100%" alt="Coimbatore Sugarcane Live View"/><br/><b>5 · Coimbatore Sugarcane &amp; CACP</b><br/><sub>On-change hub sync · FRP ₹373/q</sub></td>
<td align="center" width="33.3%"><img src="docs/assets/ui_hindi_live.png" width="100%" alt="Live Hindi Interface on Streamlit Cloud"/><br/><b>6 · 9-Language Indic Cloud UI</b><br/><sub>507/507 translated keys live</sub></td>
</tr>
</table>
</div>

---

## 📊 Within-Crop & AIPW Validation

<div align="center">
  <img src="docs/assets/impact_metrics_card.svg" alt="AgriAttribute AI Within-Crop Validation vs Pooled R2 Illusion and AIPW Metrics" width="100%"/>
</div>

### Why we score models inside each crop

<div align="center">
  <img src="docs/assets/within_crop_r2.gif" alt="Animation: predicted versus actual 2025 yields for all 12 crops. The crop-mean baseline sits on the diagonal with pooled R² 0.994, but zooming into Mustard shows a flat line of identical predictions (R² −0.001). Switching to the shipped Random Forest spreads the predictions along the diagonal (R² +0.396)." width="100%"/>
</div>

<sub>Recomputed from the repo's own files by [`tools/within_crop_gif.py`](tools/within_crop_gif.py): the 2025 held-out plots of [`data/field_trials.csv`](data/field_trials.csv) (a **synthetic** benchmark) and the shipped [`models/model.pkl`](models/model.pkl). `--check` confirms the numbers match [`models/model_metrics.json`](models/model_metrics.json).</sub>

- **Pooled R² rewards knowing which crop it is.** Yields run from about 8 q/acre (Mustard, Tur) to about 380 q/acre (Sugarcane), so simply predicting each crop's average already scores **0.994**.
- **Inside a crop, that baseline knows nothing.** Every Mustard field gets the same number, so the within-crop R² is about zero (**−0.063** averaged over the 12 crops).
- **The model earns its keep only within a crop.** The Random Forest lifts pooled R² by just 0.003, but within-crop R² goes from **−0.06 to +0.39**. That is why model selection uses within-crop R².
- **There is still room to grow.** The forest's predictions sit flatter than the diagonal (it shrinks toward each crop's average), which is where the remaining 0.6 of within-crop R² is lost.

<details>
<summary><b>📈 Expand Full 6-Model Benchmark Matrix &amp; Causal Inference Diagnostics</b></summary>

### Yield Prediction Benchmark (`yield-ml-v2.2`, Held-Out 2025 Temporal Split `n = 362`)

| Candidate Model | Held-Out Pooled $R^2$ | Pooled RMSE (`q/ac`) | **Mean Within-Crop $R^2$** | 5-Fold GroupKFold Within-Crop $R^2$ | LORO Spatial Within-Crop $R^2$ | Selection Rationale |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `Dummy_Mean` (Global) | `-0.0143` | `123.53` | `-3996.64` | — | — | Ignores crop biology |
| `Crop_Mean_Baseline` | `0.9940` | `9.53` | `-0.0634` | — | — | Exposes cross-crop scale illusion |
| `Ridge_Linear` | `0.9896` | `12.51` | `-89.97` | — | — | Dominated by Sugarcane residuals |
| `XGBoost` (Unweighted) | `0.9890` | `12.85` | `-137.04` | — | — | Unstable on low-yield crops (`8–11 q/ac`) |
| `Log_Ridge` | `0.9969` | `6.83` | `0.3853` | — | — | Strong scale-invariant linear benchmark |
| **`Random_Forest` (Production)** | **`0.9972`** | **`6.43`** | **`0.3921`** | **`0.3991 ± 0.0232`** | **`0.3089`** | Selected: positive $R^2$ across all 12 crops + native `TreeSHAP` |

### Counterfactual Causal Estimation (`services/causal_engine.py`, `causal-aipw-v2.2`)

- **Global 5-Fold AIPW ATE:** **`+5.194 q/ac`** (`95% Cluster-Robust CI: [4.555, 5.832]` across `1,200` experiment clusters; `+7.18%` lift)
- **Sensitivity & Overlap:** Propensity overlap `[0.10, 0.90]` = **`100.0%`** (`Max SMD = 0.0`) · **VanderWeele E-Value = `2.57`**
- **Individual CATE (`Log-Scale T-Learner` + `24×` Cluster Bootstrap):** Held-out correlation `r = 0.348` (`RMSE = 7.698 q/ac`) + `p01–p99` OOD bounds

</details>

---

## 🗂️ Modular Codebase Map

| Directory / Module | Purpose | Key Files |
| :--- | :--- | :--- |
| **Application Shell** | Responsive 9-tab SaaS UI, KPI cards, `on_change` Belt/Hub sync | [`app.py`](app.py), [`.streamlit/config.toml`](.streamlit/config.toml) |
| **Training Pipeline** | Parametric trial generator (`v2.2`), GroupKFold/LORO CV, Conformal `q90` | [`pipeline/offline_training_pipeline.py`](pipeline/offline_training_pipeline.py) |
| **Causal & Decision Core** | Synchronized `FieldContext`, 5-fold AIPW + Log T-Learner, 5-scenario engine | [`field_context.py`](services/field_context.py), [`causal_engine.py`](services/causal_engine.py), [`decision_simulator.py`](services/decision_simulator.py) |
| **Soil, Cost & Markets** | DAC&FW Olsen P/K limits, 2026–27 MSPs, CACP `A2`/`A2+FL`/`C2` economics | [`soil_reference_resolver.py`](services/soil_reference_resolver.py), [`pricing_and_soil_engine.py`](services/pricing_and_soil_engine.py), [`cost_of_cultivation_service.py`](services/cost_of_cultivation_service.py), [`agmarknet_engine.py`](services/agmarknet_engine.py) |
| **Agromet, Vision & Catalog** | Keyless Open-Meteo & RainViewer, 327 MCII AWS, MobileNetV3 OOD, 18 biologicals | [`openweather_service.py`](services/openweather_service.py), [`interactive_map_service.py`](services/interactive_map_service.py), [`annam_mcii_service.py`](services/annam_mcii_service.py), [`leafvision_engine.py`](services/leafvision_engine.py), [`biological_catalog_service.py`](services/biological_catalog_service.py) |
| **Multilingual, Ledger & AI** | 507-key 9-language translation matrix, Gemini 2.5 + Web Speech, Supabase/KCC | [`localization.py`](services/localization.py), [`gemini_service.py`](services/gemini_service.py), [`supabase_client.py`](services/supabase_client.py) |
| **README Animations** | Recomputes pooled vs within-crop R² from the shipped model and draws the GIF above | [`tools/within_crop_gif.py`](tools/within_crop_gif.py) |
| **Quality & CI** | 63 automated tests (math, causal, OOD, security, i18n, UI/AppTest), Ruff + GitHub CI | [`tests/`](tests/), [`pyproject.toml`](pyproject.toml), [`ci.yml`](.github/workflows/ci.yml) |

---

## ⚡ Quick Start & Reproducibility

```bash
git clone https://github.com/soham0777/hack-core-ps07-agriattribute.git
cd hack-core-ps07-agriattribute
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Optional `.env` keys *(the app operates cleanly offline/keyless if left blank — never commit `.env`)*:
`OPENWEATHER_API_KEY` *(Open-Meteo keyless active)* · `GEMINI_API_KEY` *(Offline expert active)* · `SUPABASE_URL` & `SUPABASE_KEY` *(Local JSON Farm Memory + [`supabase_schema.sql`](docs/supabase_schema.sql) ready)*

<details>
<summary><b>🛠️ Re-Train Models &amp; Run All 63 Automated Checks</b></summary>

```bash
# 1. Regenerate parametric benchmark dataset & re-fit yield-ml-v2.2
python pipeline/offline_training_pipeline.py

# 2. Re-fit cross-fitted AIPW / log-scale CATE artifacts (causal-aipw-v2.2)
python services/causal_engine.py

# 3. Verify syntax, lint, and all 63 automated tests
pip install pytest ruff
python -m compileall -q app.py pipeline services tests
ruff check app.py pipeline services tests
python -m pytest -v
```

</details>

> [!NOTE]
> **Scientific & Regulatory Scope:** `data/field_trials.csv` (`2,400` rows, `1,200` paired plots) is a stress-response parametric simulation calibrated to public DAC&FW/IMD/CCEA distributions (`is_synthetic=True`), **not** empirical multi-location Syngenta/ICAR RCT plot logs. **LeafVision** runs pretrained `MobileNetV3-Small` features as an Out-of-Distribution non-leaf gate paired with ExG/HSV lesion segmentation (not a trained plant pathology classifier; consult a local KVK before chemical intervention).

---

## 👥 Team 15 BHOOMI & Credits

<div align="center">

| Team Member | Role | GitHub |
| :--- | :--- | :--- |
| **Soham Prabhakar Kadu** | Team Lead · ML architecture (XGBoost + SHAP, counterfactual estimate) & platform integration | [@soham0777](https://github.com/soham0777) |
| **Bhakti Ajay Kadam** | Development Head · backend, cloud & data · built the backend services and the original 18 tests | [@Bhakti2709](https://github.com/Bhakti2709) |
| **Singireddy Prabhumitrareddy** | Research Head · agronomic research, product & UI | [@prabhumitra123-debug](https://github.com/prabhumitra123-debug) |

This is the official Team 15 roster. The commit history also has 4 commits by [@YashBhand](https://github.com/YashBhand), who was not part of Team 15.

**Hackathon Mentors:** *Dr. Shahbaz ([ANNAM.AI, IIT Ropar](https://annam.ai/))* · *Hana Hafer (Syngenta Biologicals)*  
**Live Deployment:** [hack-core-ps07-agriattribute.streamlit.app](https://hack-core-ps07-agriattribute-owurehhkah57avqs7qrjfm.streamlit.app/) · **Upstream Base:** [annam-iitrpr/hack-core-ps07-agriattribute](https://github.com/annam-iitrpr/hack-core-ps07-agriattribute)

</div>
