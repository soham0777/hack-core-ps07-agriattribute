# AgriAttribute AI — Causal Agronomic Decision & Yield Attribution Platform

> **"Before you act, know why. After you act, know whether it worked."**

**Authoritative Fork / PR Target:** `soham0777/hack-core-ps07-agriattribute`  
**Hack Core 2026 Problem Statement 07:** *Syngenta Biologicals × ANNAM.AI (IIT Ropar) — Team 15 BHOOMI*

AgriAttribute AI is a Streamlit-based agricultural decision-support platform designed for Indian smallholder farmers across 9 regional Indian languages (`en`, `hi`, `mr`, `pa`, `te`, `gu`, `kn`, `ta`, `bn`). It combines yield modeling, counterfactual treatment-effect estimation, 12-parameter Soil Health Card diagnostics, keyless Open-Meteo agrometeorology, Leaflet weather radar, and CACP cost-of-cultivation economics while explicitly distinguishing **synthetic model benchmarks** from verified farmer field trials.

---

## Key Scientific & Engineering Principles

1. **Strict Separation of Prediction vs. Causation**
   - **Predictive Yield & Attribution (`RandomForestRegressor` + sequential counterfactual/TreeSHAP decomposition):** Estimates harvest yield (`q/acre`) and decomposes differences relative to crop averages.
   - **Counterfactual Treatment Effect (`services/causal_engine.py` — `causal-aipw-v2.2`):** Uses cross-fitted **Doubly Robust (AIPW)** estimation and a **log-scale T-learner** with cluster-robust standard errors grouped by `experiment_id`, propensity overlap diagnostics (`e(x)`), **VanderWeele–Ding E-Value sensitivity analysis**, and percentile **Out-of-Distribution (OOD)** feature guards.
2. **Scale-Aware Multi-Crop Evaluation**
   - Pooled regression metrics across crops spanning `7.8 q/ac` (Tur) to `380 q/ac` (Sugarcane) inflate pooled $R^2$ (`0.994` even for a per-crop mean baseline!). Models in `pipeline/offline_training_pipeline.py` are benchmarked on **Mean Within-Crop Held-Out 2025 $R^2$**, 5-fold GroupKFold CV, and Leave-One-Region-Out (LORO) Spatial CV against a `Crop_Mean_Baseline` and `Log_Ridge` benchmark.
3. **Explicit Provenance & Honest Uncertainty**
   - `data/field_trials.csv` (`n = 2,400` rows, `1,200` paired plots across 2021–2025) is explicitly labeled **`SYNTHETIC_BENCHMARK_SIMULATION`** (`is_synthetic = True`), calibrated to public DAC&FW/ICAR/IMD/CCEA benchmarks with uncensored non-positive plot realizations retained (`178` treated plots `<= 0` difference).
   - Static **Agmarknet 2.0** (`04–06 Sep 2026`) prices are labeled as historical snapshot archives; **LeafVision** runs PyTorch `MobileNetV3-Small` inference with a non-leaf OOD rejection gate (rejecting bottles, cards, and blank inputs) and is clearly scoped as an **unvalidated preliminary visual symptom screener**.
4. **Security & Privacy Hardening**
   - Zero client-side API keys embedded in browser HTML/JS (weather radar map uses keyless Open-Meteo HTTPS & RainViewer tiles).
   - No server-side IP geolocation (`ipwhois` / HTTP `ip-api` removed).
   - Streamlit XSRF & CORS protection enabled (`enableXsrfProtection = true`, `enableCORS = true`), escaped LLM HTML/Web Speech outputs, and CIBRC/FCO regulatory alignment (Streptocycline and unverified `CropBio+` removed).

---

## System Architecture

```mermaid
flowchart TB
    UI["Streamlit UI (`app.py`, 9 Localized Tabs x 9 Languages)"]
    FC["Central Field Synchronizer (`services/field_context.py`)"]
    ML["Yield Model (`models/model.pkl` - Tuned RF, `yield-ml-v2.2`)"]
    CE["Causal Engine (`services/causal_engine.py` - Cross-Fitted AIPW + Log T-Learner)"]
    DS["5-Scenario Decision & CACP Simulator (`decision_simulator.py`, `cost_of_cultivation_service.py`)"]
    AG["Live Agromet & Radar (`openweather_service.py` + `interactive_map_service.py` via Open-Meteo/RainViewer)"]
    LV["Visual Symptom Screener (`leafvision_engine.py` - MobileNetV3 OOD Gate + ExG/HSV Mask)"]
    SOIL["Soil & Market Engines (`pricing_and_soil_engine.py`, `soil_reference_resolver.py`, `agmarknet_engine.py`)"]
    DB["Persistence Ledger (`supabase_client.py` + `docs/supabase_schema.sql`)"]

    UI --> FC
    AG --> FC
    SOIL --> FC
    FC --> ML
    FC --> CE
    ML --> DS
    CE --> DS
    DS --> UI
    LV --> UI
    UI --> DB
```

---

## Verified Quantitative Benchmarks (`yield-ml-v2.2` & `causal-aipw-v2.2`)

### 1. Yield Prediction Benchmark (2021–2024 Train `n=2,038` / Held-Out 2025 Test `n=362`)

| Candidate Model | Held-Out Pooled $R^2$ | **Mean Within-Crop $R^2$** | 5-Fold Group CV Within-Crop $R^2$ | LORO Spatial Within-Crop $R^2$ | Notes |
| --- | :---: | :---: | :---: | :---: | --- |
| `Dummy_Mean` (Global) | `-0.0143` | `-3996.64` | — | — | Ignores crop species |
| `Crop_Mean_Baseline` | `0.9940` | `-0.0634` | — | — | Explains cross-crop scale only |
| `Ridge_Linear` | `0.9896` | `-89.97` | — | — | Dominated by Sugarcane residuals |
| `XGBoost` (Unweighted) | `0.9890` | `-137.04` | `-12.62` | `-22.32` | Fails on low-yield crops (`8–11 q/ac`) |
| `Log_Ridge` (Scale-Invariant) | `0.9969` | `0.3853` | — | — | Strong log-linear benchmark (`med 0.438`) |
| **`Random_Forest` (Selected)** | **`0.9972`** | **`0.3921`** | **`0.3991 ± 0.023`** | **`0.3089`** | Selected: native `TreeSHAP` + positive $R^2$ across all 12 crops |

### 2. Causal Effect Estimation (`services/causal_engine.py`)

- **Global Cross-Fitted AIPW ATE:** `+5.194 q/ac` (95% cluster-robust CI: `[4.555, 5.832]`, grouped across `1,200` experiment clusters), matching simulated paired lift truth (`5.194 q/ac`).
- **Global Relative Lift:** `+7.18%` | **VanderWeele E-Value:** `2.57` | **Propensity Overlap (`[0.10, 0.90]`):** `100.0%` (`Max SMD = 0.0`).
- **Held-Out Relative Lift Correlation (`Log T-Learner`):** `r = 0.348` (`RMSE = 7.698 q/ac`) vs unweighted RF S-learner (`r = 0.227`, `RMSE = 9.53 q/ac`).

---

## Tech Stack

- **Frontend / Serving:** Streamlit (`1.x`), Plotly, Leaflet + OpenStreetMap / Esri / RainViewer / Open-Meteo
- **ML / Causal / Vision:** scikit-learn, XGBoost, SHAP (`TreeExplainer`), PyTorch + TorchVision (`MobileNetV3-Small`), Pandas, PyArrow, NumPy
- **Backend / AI / Export:** Supabase PostgreSQL (`supabase-py`), Google Gemini 2.5 Flash REST API, `fpdf2`, `xlsxwriter`
- **Quality & CI:** `pytest`, `ruff`, `.github/workflows/ci.yml`

---

## Installation & Configuration

```bash
git clone https://github.com/soham0777/hack-core-ps07-agriattribute.git
cd hack-core-ps07-agriattribute
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Optional environment variables in `.env` (see `.env.example` — **never commit `.env`**):
```env
OPENWEATHER_API_KEY=...        # Optional; app falls back cleanly to keyless Open-Meteo
GEMINI_API_KEY=...             # Optional; conversational AI uses offline domain fallback if unset
SUPABASE_URL=...               # Optional; local JSON Farm Memory ledger active when unset
SUPABASE_KEY=...
```

### Re-Running Data, Models & App

```bash
# 1. Regenerate synthetic benchmark dataset + train/validate yield model
python pipeline/offline_training_pipeline.py

# 2. Fit & persist cross-fitted AIPW / log-scale causal inference artifacts
python services/causal_engine.py

# 3. Launch Streamlit platform
streamlit run app.py
```

---

## Testing & Linting

```bash
pip install pytest ruff
python -m compileall -q app.py pipeline services tests
ruff check app.py pipeline services tests
python -m pytest -v
```

Current automated suite verifies **53 tests** across yield math/dose pinning/ROI identity, AIPW causal CIs/overlap/OOD detection, LeafVision OOD rejection/non-filename logic, web security (XSRF, CORS, zero client API keys, escaped HTML/JS, zero GeoIP), DAC&FW soil threshold parity, 2026-27 MSPs, 9-language localization (`501/501` keys & format placeholders), and live `AppTest` language-switching stability.

---

## Limitations & Roadmap

- **Synthetic Training Data:** Yield and CATE models are calibrated to a synthetic stress-response generator (`data/field_trials.csv`) rather than independently audited multi-location ICAR/Syngenta RCT raw plot logs. Replacing `data/field_trials.csv` with empirical field logs requires only re-running `offline_training_pipeline.py` and `services/causal_engine.py`.
- **Unvalidated Pathogen Vision Model:** LeafVision currently provides visual symptom segmentation (`MobileNetV3-Small` OOD gate + ExG/HSV masks) backed by user crop context; it is **not** trained on annotated multi-class Indian crop pathology datasets (PlantVillage/PlantDoc/ICAR) and should not prescribe pesticides without KVK verification.
- **Static Market Snapshot:** Bundled Agmarknet prices cover a 3-day historical archive (`04–06 Sep 2026`); integrate official e-NAM / CEDA / Agmarknet authenticated live feeds before production dispatch advisory use.
- **Road Ahead:** Ingest real multi-location RCT CSVs via `pipeline/offline_training_pipeline.py`, enable farmer-scoped Supabase Auth + RLS policies from `docs/supabase_schema.sql`, and fine-tune a calibrated multi-crop plant pathology classifier with temperature scaling.
