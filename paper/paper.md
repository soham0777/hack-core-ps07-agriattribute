---
title: 'AgriAttribute AI: A Causal Counterfactual and Conformal Decision-Support Workbench for Multi-Crop Biostimulant Evaluation'
tags:
  - Python
  - precision agriculture
  - causal inference
  - conformal prediction
  - biostimulants
  - plant pathology
authors:
  - name: Soham Kadu
    orcid: 0009-0009-2791-8755
    corresponding: true
    affiliation: 1
  - name: Bhakti Kadam
    orcid: 0009-0009-7418-765X
    affiliation: 2
affiliations:
 - name: Department of Artificial Intelligence & Machine Learning, School of Engineering & Technology, Sanjivani University, Kopargaon, Maharashtra, India
   index: 1
 - name: Department of Computer Science & Engineering, School of Engineering & Technology, Sanjivani University, Kopargaon, Maharashtra, India
   index: 2
date: 04 December 2026
bibliography: REFERENCES.bib
---

# Summary

**AgriAttribute AI** (`v2.2.0`, archived under MIT License at `10.5281/zenodo.24797884`) is an open-source Python research software workbench (`17,754` lines across `30` source files) engineered to separate associative yield forecasting from doubly-robust causal treatment attribution across heterogeneous Indian smallholder cropping systems. Anchored by an immutable single-source-of-truth schema (`FieldContext`, aligning `36` edaphic, meteorological, phenological, and management features over `12` canonical crops and `8` agro-climatic hubs), the software unifies four statistical engines: (i) a scale-invariant Random Forest yield model selected via unseen within-crop $R^2$; (ii) per-crop out-of-fold split-conformal $q_{90}$ uncertainty intervals; (iii) a cross-fitted Augmented Inverse Probability Weighting (AIPW) and $\log(1+y)$ Gradient Boosted T-Learner causal inference module reporting cluster-robust standard errors, Standardized Mean Difference (SMD) covariate balance, VanderWeele–Ding E-values, and empirical $[p_{01}, p_{99}]$ out-of-distribution (OOD) uncertainty widening; and (iv) `LeafVision`, a CPU-lightweight (`23.6–35.5 ms`) foliar screening pipeline combining `MobileNetV3-Small` spatial activation energy with Excess Green (`ExG`) masking to veto non-leaf uploads prior to necrotic and chlorotic lesion quantification.

# Statement of need

Agronomic researchers and digital extension engineers evaluating plant biostimulants [@dujardin2015biostimulants; @li2022biostimulants] confront multi-crop datasets spanning nearly two orders of magnitude in harvest yield—for instance, `7.82 q/acre` pigeon pea versus `379.84 q/acre` sugarcane (`48.6×` dynamic range). When off-the-shelf regression pipelines minimize unweighted squared error on pooled data [@vanklompenburg2020crop], high-tonnage cash crops dominate tree splits and residual optimization. On held-out 2025 test plots (`models/model_metrics.json`), unweighted `XGBoost` achieves a misleading pooled $R^2 = 0.9890$ while collapsing to `-137.0434` mean within-crop $R^2$ (`LORO spatial CV = -22.3183`). Second, applied agronomy tools routinely equate TreeSHAP feature importances [@lundberg2020treeshap] with causal intervention ROI without overlap diagnostics, cluster variance, or confounding sensitivity bounds. Third, mobile vision workflows emit confident false crop diagnoses when non-botanical photographs are uploaded [@barbedo2018factors]. **AgriAttribute AI** packages formal statistical defenses for all three failure modes into a reproducible, bilingual (English/Hindi) research workbench.

# State of the field

No existing open-source package jointly combines scale-invariant multi-crop yield regression, distribution-free split-conformal intervals, doubly-robust log-scale causal inference with unmeasured-confounding E-values, and OOD-vetoed foliar screening over South Asian public telemetry standards. In agricultural causal inference, Kakimoto et al. [@kakimoto2022causalforest] apply Generalized Random Forests [@athey2019generalized] to single-crop on-farm precision experimentation nitrogen strips, where cross-crop scale heteroskedasticity does not arise and counterfactual multi-scenario ROI budgeting or conformal coverage bands are outside scope. Conformal agronomy studies such as Melki et al. [@melki2023conformal] build on split-conformal theory [@lei2018conformal] for quantile uncertainty without counterfactual causal treatment estimation. Deep foliar classifiers [@mohanty2016plantvillage; @khomkham2025mobilenetv3; @han2026leafvision] advance in-domain disease categorization yet lack causal economic coupling and packaging/blank OOD rejection gates, while commercial patents (e.g., `US11645308B2`) remain proprietary and non-auditable. Building AgriAttribute AI as a standalone workbench rather than an upstream PR to `scikit-learn` or `econml` was driven by the domain-specific need to bind Soil Health Card unit normalizers, CCEA/Agmarknet pricing constraints, paired experimental DGP simulators, and Streamlit localization parity inside one unified contract.

# Software design

AgriAttribute AI enforces separation of concerns across modular packages rather than coupling analytics directly to the UI (`app.py`, `1,975` LOC):

- **Single-Source-of-Truth Schema Trade-Off (`services/field_context.py`, `567` LOC):** Rather than letting each calculator accept ad-hoc DataFrames—which previously risked hectare-vs-acre cost mismatches—every predictor, scenario simulator, and causal call consumes one `FieldContext` object (`HA_TO_ACRE = 2.47105381`, `ENCODED_COLUMNS` length `36`). Counterfactual treatment toggles fix the model feature column at `TRAINED_BIO_DOSE` while `product_cost_per_acre(d)` independently scales input expenditure.
- **Scale-Invariant Training & Group-Conditional Conformal Calibration (`pipeline/offline_training_pipeline.py`, `954` LOC):** Generates a transparent, explicitly labeled paired benchmark (`1,200` paired trials; `n = 2,400` rows over `2021–2025`; `is_synthetic=True`, preserving `14.83%` zero or negative paired lifts). Model selection ranks `Dummy_Mean`, `Crop_Mean_Baseline`, `Ridge_Linear`, `Log_Ridge`, tuned `Random_Forest`, and regularized `XGBoost` strictly by Mean Within-Crop $R^2$ across `2025` holdout (`n = 362`), `5`-fold `GroupKFold` (`experiment_id`), and Leave-One-Region-Out (LORO) spatial CV. Choosing tuned `Random_Forest` (`within-crop R² = 0.3921`, `5-fold = 0.3991 ± 0.0232`, `LORO = 0.3089`) over `XGBoost` (`-137.0434`) prevents catastrophic pulse/oilseed errors, while per-crop out-of-fold split-conformal residuals (`q90`) attain `92.27%` 2025 test coverage (`8.5%–10.9%` relative half-widths vs. `88.12%` global).
- **Decoupled Cross-Fitted AIPW Causal Core (`services/causal_engine.py`, `464` LOC):** Rather than reading counterfactual ROI off TreeSHAP splits, 5-fold cross-fitted AIPW [@robins1994aipw; @chernozhukov2018double] and $\log(1+y)$ Gradient Boosted T-Learners [@kunzel2019metalearners] isolate treatment contrasts across `34` pre-treatment confounders (`+7.18%` relative ATE, `+5.194 q/acre`, cluster SE `0.326`, E-value `= 2.57` via @chinn2000oddsratio and @vanderweele2017evalue). Runtime field estimates compute 24-replicate cluster-bootstrap Ridge intervals inflated by `1.35×` whenever covariates fall outside `[p01, p99]` empirical training quantiles. Five-scenario economic and CATE synthesis completes in `469.38 ms` median CPU latency.
- **Dual-Gate Vision Safety (`services/leafvision_engine.py`, `1,063` LOC):** Rejects filename inference and pairs `MobileNetV3-Small` [@howard2019mobilenetv3; @paszke2019pytorch] spatial energy maps with Excess Green (`ExG = 2G - R - B`) thresholding [@woebbecke1995color]. Across an 18-image audit, `10/10` crop leaf images passed acceptance (`23.6–35.5 ms`, measured lesion area `0.0%–19.2%`), while `5/8` non-leaf packshots and blanks vetoed (`9.8–19.9 ms`).
- **Verification & Data Notice:** All benchmark records retain explicit `is_synthetic=True` provenance flags pending multi-location KVK/FPO empirical plot trials. Reliability is continuously checked across `62` passing `pytest` tests (`compileall`, `ruff`, unit, security, localization parity, and Streamlit `AppTest`), matching JOSS engineering standards [@smith2018joss].

# Research impact statement

AgriAttribute AI originated during Problem Statement 07 at HACK CORE 2026 (IIT Ropar × ANNAM.AI × Syngenta), advancing to the **Top 6 of 556 national teams** and subsequently hardened through open-source refactoring, automated testing, and methodological evaluation. For agricultural AI researchers and extension software engineers, the codebase provides: (1) an open reproducible benchmark quantifying how naive pooled $R^2$ (`0.994`) conceals negative within-crop skill; (2) reusable log-scale cross-fitted AIPW, E-value, and OOD interval widening primitives ready for observational plot spreadsheets; (3) an empirical 18-image OOD test case documenting green packaging leakage limits; and (4) an operational bilingual English/Hindi web workbench archived permanently under MIT License (`10.5281/zenodo.24797884`). *(Note: Empirical agronomic efficacy remains contingent upon future calibration with non-synthetic Indian KVK/FPO randomized field trials.)*

# AI usage disclosure

Generative AI assistance (Google Gemini / Antigravity coding assistant workflows) was utilized during post-hackathon codebase refactoring, test scaffolding (`tests/`), UI layout styling (`app.py`), bibliography audit scripting, and structural drafting/copy-editing of documentation and this manuscript. Within the runtime software itself, Google Gemini API is also supported strictly as an optional secondary natural-language translation/summary fallback (`services/gemini_service.py`) decoupled from deterministic causal and conformal computations. Human authors **Soham Kadu** and **Bhakti Kadam** conceived the research architecture and biostimulant attribution formulation, inspected and validated every equation, verified all external Crossref/DataCite citations, executed all regression (`62 pytest`), causal, and vision benchmarks locally, reviewed every line of final manuscript prose, and assume complete human responsibility for the software and this paper.

# Acknowledgements

We thank the HACK CORE 2026 organizers at IIT Ropar, ANNAM.AI, and Syngenta for framing Problem Statement 07, and acknowledge early hackathon collaborators Singireddy Prabhumitrareddy and YashBhand, together with mentors Dr. Shahbaz and Hana Hafer.

# References
