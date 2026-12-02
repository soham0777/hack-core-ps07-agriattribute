# Model Card — AgriAttribute AI (`yield-ml-v2.2` & `causal-aipw-v2.2`)

## 1. Model Overview

| Artifact | Purpose | Algorithm | Version |
| --- | --- | --- | --- |
| `models/model.pkl` | Harvest yield prediction (`q/acre`) & TreeSHAP attribution | `RandomForestRegressor` (`n_estimators=220, max_depth=16, min_samples_leaf=3`) | `yield-ml-v2.2` |
| `models/causal_artifacts.pkl` | Counterfactual biological treatment CATE $\tau(x)$, 95% CI, propensity & E-value | Cross-fitted 5-fold AIPW + Log-Scale `GradientBoostingRegressor` T-Learner + 24x Cluster-Bootstrap Ridge | `causal-aipw-v2.2` |
| `LeafVisionFoundationModel` | Preliminary foliar screening & non-leaf rejection | `torchvision.models.mobilenet_v3_small` OOD Gate + Spatial CAM + ExG/HSV Mask | `v2.2-screener` |

## 2. Intended Use & Out-of-Scope Applications

- **Intended Use:** Educational, hackathon decision-support, and pre-season / mid-season scenario comparison for 12 Indian crops under abiotic heat/moisture stress and DAC&FW soil profiles.
- **Explicitly Out of Scope:**
  - Not approved for autonomous chemical/pesticide prescription or statutory crop insurance claim adjudication without verified farmer yield logs and KVK inspection.
  - `LeafVision` is **not** trained on field pathology classification datasets; it acts strictly as an unvalidated symptom area screener guarded against non-leaf objects.

## 3. Training Data & Leakage Controls

- **Dataset:** `data/field_trials.csv` (`2,400` synthetic plots across `1,200` paired experiments, 2021–2025, 12 crops × 8 states).
- **Zero-Leakage Features (`36` columns):** Pre-treatment soil chemistry (DAC&FW elemental units), climate/stress features, binary treatment indicators (`bio_applied`, `bio_dosage_l_ha`), and crop/region encodings. Post-harvest columns (`yield_difference`, `treatment_yield`, `net_profit_rs`) are strictly excluded.

## 4. Quantitative Performance Summary

- **Held-Out 2025 Test (`n = 362`):**
  - Pooled $R^2 = 0.9972$, RMSE $= 6.43\text{ q/ac}$, MAE $= 3.11\text{ q/ac}$, MAPE $= 4.63\%$
  - **Mean Within-Crop $R^2 = 0.3921$** (median $= 0.3793$, mean normalized RMSE $= 5.55\%$)
  - 100% non-negative within-crop $R^2$ across all 12 crops (`0.2393` Cotton to `0.4125+` grains/pulses/horticulture)
- **Cross-Validation (2021–2024):**
  - 5-Fold `GroupKFold` (`experiment_id`): Within-Crop $R^2 = 0.3991 \pm 0.0232$ (Pooled $= 0.9956$)
  - Leave-One-Region-Out (LORO) Spatial CV: Within-Crop $R^2 = 0.3089$ (Pooled $= 0.9958$)
- **Causal Estimation (`causal-aipw-v2.2`):**
  - Cross-fitted AIPW ATE $= +5.194\text{ q/ac}$ (95% cluster-robust CI `[4.555, 5.832]`, relative lift `+7.18%`, E-value `2.57`).

## 5. Caveats & Ethical Considerations

- Because cross-crop yield spans nearly two orders of magnitude (`7.8 q/ac` Tur vs `380 q/ac` Sugarcane), **within-crop $R^2$ (`0.39`) and split-conformal per-crop bands**—not pooled $R^2$ (`0.997`)—govern decision uncertainty.
- Always surface `OOD_EXTRAPOLATION` alerts when live weather or soil parameters leave `models/feature_bounds.json` empirical `p01–p99` crop quantiles.
