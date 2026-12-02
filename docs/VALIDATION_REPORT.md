# Validation Report — AgriAttribute AI (`v2.2`)

**Validation Timestamp:** `2026-12-02`  
**Pipeline Script:** `pipeline/offline_training_pipeline.py` & `services/causal_engine.py`

---

## 1. Multi-Model Benchmark (Held-Out 2025 Temporal Split, `n = 362`)

Why within-crop validation is mandatory: a `Crop_Mean_Baseline` that predicts nothing more than historical per-crop average yield achieves **Pooled $R^2 = 0.9940$**, hiding negative within-crop predictive power (`-0.0634`). Selection therefore maximizes **Mean Within-Crop $R^2$**.

| Model | Pooled $R^2$ | Pooled RMSE (`q/ac`) | **Mean Within-Crop $R^2$** | Median Within-Crop $R^2$ | Mean Normalized RMSE |
| --- | :---: | :---: | :---: | :---: | :---: |
| `Dummy_Mean` (Global) | `-0.0143` | `123.53` | `-3996.64` | `-2532.99` | `3.7714` |
| `Crop_Mean_Baseline` | `0.9940` | `9.53` | `-0.0634` | `-0.0368` | `0.0739` |
| `Ridge_Linear` | `0.9896` | `12.51` | `-89.97` | `-41.32` | `0.4932` |
| `XGBoost` (Unweighted) | `0.9890` | `12.85` | `-137.04` | `0.0378` | `0.2834` |
| `Log_Ridge` | `0.9969` | `6.83` | `0.3853` | `0.4381` | **`0.0547`** |
| **`Random_Forest` (Production)** | **`0.9972`** | **`6.43`** | **`0.3921`** | `0.3793` | `0.0555` |

## 2. Generalization Checks (GroupKFold & LORO Spatial CV)

- **5-Fold `GroupKFold` (`experiment_id` paired plots never split across folds):**
  - Pooled $R^2 = 0.9956 \pm 0.0017$
  - Mean Within-Crop $R^2 = 0.3991 \pm 0.0232$
- **Leave-One-Region-Out (LORO across 8 states):**
  - Pooled $R^2 = 0.9958$
  - Mean Within-Crop $R^2 = 0.3089$ (confirms modest spatial generalization degradation on unseen soil-climate combinations, captured by OOF conformal bands).

## 3. Causal Inference Diagnostics (`causal-aipw-v2.2`)

- **Clusters / Plots:** `1,200` paired experiments (`2,400` rows).
- **Uncensored Paired Realism:** `178 / 1,200` treated pairs (`14.8%`) yield zero or negative realized plot lifts (`yield_difference <= 0`).
- **Global AIPW ATE:** `+5.194 q/ac` (`95% CI: [4.555, 5.832]`), matching true paired mean `5.194 q/ac`.
- **Relative ATE:** `+7.18%` | **VanderWeele E-Value:** `2.57` | **Positivity Overlap (`0.10–0.90`):** `100.0%` (`Max SMD = 0.0`).
- **Paired Individual CATE Correlation:** `r = 0.348` (`RMSE = 7.698 q/ac`).

## 4. Automated Test & Live Verification Ledger

- **Static & Compilation:** `python -m compileall -q app.py pipeline services tests` + `ruff check app.py pipeline services tests` -> **All checks passed**.
- **Automated `pytest` Suite:** **62 tests collected & verified** across:
  - `tests/test_core_math.py` (`34` tests: dose pinning, cost scaling, ROI identity, attribution additivity, rainfall bounds, crop error bands)
  - `tests/test_causal_engine.py` (`4` tests: AIPW CIs, stress heterogeneity, OOD guards, 5-scenario exposure)
  - `tests/test_data_market_soil.py` (`5` tests: explicit synthetic provenance, uncensored negative lifts, Sugarcane rainfall, Streptocycline/`CropBio+` removal, DAC&FW soil cutoff parity, 2026-27 MSPs)
  - `tests/test_leafvision_and_security.py` (`7` tests: OOD rejection of bottle packshots & blank images, non-1.5x lesion math, no client API keys in map HTML, XSRF+CORS enabled, escaped Web Speech XSS, zero GeoIP, Streamlit `AppTest` Hindi switch rerun)
  - `tests/test_localization_parity.py` (`3` tests: 507-key parity, placeholder parity, `nav_*` tabs across 9 languages)
  - `tests/test_ui_and_e2e_features.py` (`9` tests: soil resolver Olsen P/K, pricing donut grid & pH 7.7 parity, Gemini elemental context, management copy parity, biological catalog rank/count, MCII Pune/Ludhiana nearest match & unique `327/327` `deviceid#topic` keys, weather/CACP/KCC exports, compact packshot thumbnails & PyArrow string serialization, and live `AppTest` Belt/Language switch checks)
- **Live Browser Verification (`http://localhost:8519`, Desktop `1440×900` & Mobile `640×820`):** Verified zero `[data-testid="stException"]` boxes across all 9 tabs (`Field & Mandi`, `Soil Health`, `Weather & Radar`, `Management` including `LeafVision` sample segmentation & `Farm Memory`, `Biologicals`, `Yield & SHAP`, `Cost CACP`, `Decision & ROI`, and `AI Copilot` quick-prompt auto-submit & Read Aloud), unique MCII station selection (`Mamidipalle #1 · NARL` vs `Chandigarh #1`), non-colliding Weather Radar HUD on mobile `640×820`, and clean `Hindi (हिंदी)` localization switch across main tabs and sub-tabs.
