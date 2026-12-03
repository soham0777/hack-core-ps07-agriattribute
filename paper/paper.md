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
    # orcid: 0000-0000-0000-0000 # Populate upon ORCID registration
    corresponding: true
    affiliation: 1
  - name: Bhakti Kadam
    # orcid: 0000-0000-0000-0000 # Populate upon ORCID registration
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

**AgriAttribute AI** (`v2.2`) is an open-source Python software workbench (`17,754` lines across `30` files) designed to separate associative yield forecasting from doubly-robust causal treatment attribution in smallholder multi-crop biostimulant workflows. Built around a typed single-source-of-truth field container (`FieldContext`, aligning `36` edaphic, climatic, phenological, and management features across `12` Indian crops and `8` agro-climatic hubs), the software unifies four methodological components: (i) a scale-invariant Random Forest yield model selected by within-crop $R^2$ rather than scale-inflated pooled variance; (ii) per-crop out-of-fold split-conformal $q_{90}$ prediction bands; (iii) a cross-fitted Augmented Inverse Probability Weighting (AIPW) and $\log(1+y)$ Gradient Boosted T-Learner causal inference engine reporting cluster-robust standard errors, Standardized Mean Difference (SMD) covariate balance, VanderWeele–Ding E-values, and empirical $[p_{01}, p_{99}]$ out-of-distribution (OOD) uncertainty widening; and (iv) `LeafVision`, a CPU-lightweight (`23.6–35.5 ms`) foliar screening pipeline combining PyTorch `MobileNetV3-Small` spatial energy maps with Excess Green (`ExG`) thresholding to veto non-leaf uploads before quantifying necrotic and chlorotic lesion fractions. An interactive English/Hindi Streamlit interface connects these statistical cores with live open weather telemetry, Soil Health Card parameters, and Agmarknet mandi price realization schedules.

# Statement of Need

Precision agronomy teams and extension researchers studying plant biostimulants [@dujardin2015biostimulants; @li2022biostimulants] frequently rely on heterogeneous multi-crop datasets spanning nearly two orders of magnitude in harvest mass—for example, `7.82 q/acre` in pigeon pea versus `379.84 q/acre` in sugarcane (`48.6×` dynamic range). When standard regression toolkits optimize unweighted squared error on pooled data [@vanklompenburg2020crop], high-tonnage crops dominate gradient updates and model selection criteria. In our reproducible benchmark (`models/model_metrics.json`), an unweighted `XGBoost` regressor achieves a seemingly accurate pooled $R^2 = 0.9890$ on unseen 2025 plots while collapsing to `-137.0434` mean within-crop $R^2$. Second, agronomic applications routinely equate TreeSHAP feature importances [@lundberg2020treeshap] with causal treatment ROI, omitting propensity overlap checks and unmeasured confounding bounds. Third, mobile vision modules frequently emit hallucinated crop diagnoses on non-botanical photographs [@barbedo2018factors]. **AgriAttribute AI** resolves all three failure modes inside one tested, reproducible MIT-licensed open codebase targeting agricultural data scientists, agronomy software engineers, and digital extension researchers.

# State of the Field and Software Architecture

Existing open-source tools rarely bridge econometric causal inference, distribution-free predictive intervals, and practical bilingual agronomy telemetry. On-farm precision experimentation workflows such as Kakimoto et al. [@kakimoto2022causalforest] apply Causal Forests [@athey2019generalized] to single-crop randomized nitrogen strips but do not handle `48×` cross-crop scale heteroskedasticity, compute E-value sensitivity checks [@vanderweele2017evalue], or expose counterfactual economic scenario simulators. Group-conditional conformal frameworks [@melki2023conformal; @lei2018conformal] quantify prediction intervals without causal treatment estimation, while deep leaf-disease models [@mohanty2016plantvillage; @khomkham2025mobilenetv3; @han2026leafvision] remain disconnected from edaphic chemistry and treatment ROI. Proprietary enterprise systems (e.g., US11645308B2) provide closed-source workflows unsuitable for academic auditing.

AgriAttribute AI separates statistical responsibilities cleanly across modular Python packages:

- **`services/field_context.py`:** Enforces a single synchronized `36`-feature state across predictions, scenario comparisons, fertilizer optimization, and price realization (`Soil Health Card` N/P/K/OC/pH units and `HA_TO_ACRE = 2.47105381`).
- **`pipeline/offline_training_pipeline.py`:** Implements an explicit, auditable paired counterfactual simulator (`1,200` paired control–treated experiments; `2,400` rows; `is_synthetic=True`, incorporating `14.83%` zero or negative realized lifts) evaluated under temporal holdout (`2021–2024 / 2025`), `5`-fold `GroupKFold`, and Leave-One-Region-Out spatial cross-validation. Model selection chooses Tuned `Random_Forest` (`within-crop R² = 0.3921`, `5-fold WC R² = 0.3991 ± 0.0232`, `LORO WC R² = 0.3089`) over unweighted `XGBoost` (`-137.0434`) and `Crop_Mean_Baseline` (`-0.0634`), achieving `92.27%` global 2025 empirical coverage via per-crop split-conformal $q_{90}$ bands (`8.5%–10.9%` relative half-widths).
- **`services/causal_engine.py`:** Implements 5-fold cross-fitted AIPW [@robins1994aipw; @chernozhukov2018double] and $\log(1+y)$ Gradient Boosted T-Learners [@kunzel2019metalearners] across pre-treatment covariates, recovering a relative ATE of `+7.18%` (`+5.194 q/acre`, `cluster SE = 0.326`, E-value `= 2.57` via @chinn2000oddsratio), alongside 24-replicate cluster-bootstrap Ridge CIs widened by `1.35×` when test features violate training `[p01, p99]` bounds.
- **`services/leafvision_engine.py`:** Combines PyTorch `MobileNetV3-Small` [@howard2019mobilenetv3; @paszke2019pytorch] with `ExG = 2G - R - B` foliar pixel masking [@woebbecke1995color] without filename reading. On an 18-image audit suite, all `10/10` leaf samples passed with measured lesion percentages (`0.0%–19.2%`), while `5/8` non-leaf agrochemical packshots and synthetic blanks were automatically vetoed (`9.8–19.9 ms`). Complete 5-scenario and CATE synthesis executes in `469.38 ms` median CPU latency.
- **Verification & Data Notice:** All training data carry explicit `is_synthetic=True` provenance flags; real farmer field trials have not yet been incorporated. Software reliability is guarded by `62` passing `pytest` unit/integration tests and GitHub Actions CI (`ruff` + `compileall` + `pytest`), following JOSS open research software guidelines [@smith2018joss].

# Acknowledgements

We thank the HACK CORE 2026 organizers at IIT Ropar, ANNAM.AI, and Syngenta for framing Problem Statement 07, and acknowledge early hackathon teammates Singireddy Prabhumitrareddy and YashBhand, together with hackathon mentors Dr. Shahbaz and Hana Hafer.

# References
