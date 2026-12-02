# Scientific Research & Agronomic Evidence Dossier

## 1. Core Scientific Problem

Estimating incremental biological yield attribution $\tau(x) = \mathbb{E}[Y(1) - Y(0) \mid X = x]$ and farmer economic benefit requires separating biological stress mitigation from soil heterogeneity, crop genetic scale (`7.8` to `380 q/ac`), seasonal weather anomalies, dosage adherence, and economic input cost.

## 2. Biostimulant Mechanisms & Product Verification

- **Biostimulant Physiological Role (du Jardin, 2015, *Scientia Horticulturae* `10.1016/j.scienta.2015.09.021`; Li et al., 2022):** Plant biostimulants (potassium/vinasse organic carbon extracts like **Quantis®**, and amino-acid/peptide hydrolysates like **Isabion®**) act primarily by enhancing **osmotic adjustment**, **antioxidant enzyme buffering (SOD/CAT/APX)**, **chlorophyll SPAD retention**, and **reproductive heat/drought resilience** rather than acting as direct fungicides or replacing macronutrient fertilization.
- **Label Verification & Regulatory Screening:**
  - **Quantis® (Syngenta India):** Vinasse/fermentation organic carbon (`~13–15%`) + potassium (`K2O ~8%`) + amino acids/betaines; Indian foliar dosage schedule: `1000 ml/ha` (Cotton/Wheat), `1500 ml/ha` (Sugarcane/pulses), `2000 ml/ha` (Soybean/Rice).
  - **Isabion® (Syngenta):** Free amino acids & short-chain peptides (`62.5% w/w`), Indian rate `1.0–2.0 L/ha` (`2 ml/L`). Explicit compliance flag for recent Indian **Fertiliser Control Order (FCO 1985) Schedule VI (2021–2025)** biostimulant specifications regarding protein hydrolysate origin.
  - **Epivio® Energy:** Pre-sowing seed dressing (`10–20 ml slurry/kg seed` per bundled insert leaflet).
  - **Taegro® 370g:** **UK MAPP No. 19204** (`130 g/kg Bacillus amyloliquefaciens strain FZB24, >=1e13 CFU/kg`); flagged explicitly as UK/EU organic biofungicide reference (**not CIBRC India registered**).
  - **CIBRC Antimicrobial Compliance:** Removed Streptocycline from Cotton Bacterial Blight advisory in `data/tnau/diseases.json` following India's CIBRC antibiotic phase-out/prohibition.

## 3. Causal Inference & Explainability Literature Alignment

- **Shapley Feature Attribution vs. Causal Inference (Lundberg et al., 2020, *Nature Machine Intelligence*):** `TreeSHAP` explains conditional associative predictions of $\hat{f}(x)$ (correlation structure in observational/simulated covariates) and does **not** by itself identify interventional causal treatment effects. AgriAttribute AI therefore keeps `decompose_yield` separate from `services/causal_engine.py`.
- **Cross-Fitted Doubly Robust Estimation & Heterogeneous CATE (Chernozhukov et al., 2018 *The Econometrics Journal*; Künzel et al., 2019 *PNAS*; Athey, Tibshirani & Wager, 2019 *Annals of Statistics*):** Modeling $Y$ in `log(1 + y)` space stabilizes variance across crops (`7.8 q/ac` to `380 q/ac`) while 5-fold cross-fitting (`GroupKFold` by `experiment_id`), cluster-robust SEs, propensity positivity bounds (`[0.10, 0.90]`), and **VanderWeele & Ding (2017, *Annals of Internal Medicine*) E-Value sensitivity analysis** (`E = 2.57`) govern treatment confidence.

## 4. Plant Pathology Computer Vision Evidence & Limitations

- **Domain Shift & Dataset Bias (Mohanty et al., 2016 *Frontiers in Plant Science*; Barbedo, 2018 *Biosystems Engineering*; Han et al., 2026 *EAAI*):** Laboratory leaf classifiers suffer steep field accuracy drop under complex backgrounds, mixed stress, and unseen classes. Accordingly, `LeafVisionFoundationModel` was refactored to run real `MobileNetV3-Small` backbone inference with an explicit **Out-of-Distribution (OOD) rejection gate** rejecting product packshots (`quantis_packshot_clean.png`, `isabion_packshot_01.jpg`) and blank inputs instead of silently misclassifying non-leaves at `99%` confidence.

## 5. Soil Chemistry & Indian Agricultural Policy Sources

- **DAC&FW Soil Health Card Manual (`soilhealth.dac.gov.in`):** Unified **elemental Olsen Available P** (`<10` Low, `10–25` Medium, `>25 kg/ha` High, `P2O5 = 2.291 * P`) and **NH4OAc Available K** (`<110`, `110–280`, `>280 kg/ha`) across `field_context.py`, `decision_simulator.py`, `pricing_and_soil_engine.py`, `soil_reference_resolver.py`, and `leafvision_engine.py`.
- **CCEA 2026-27 Statutory Price Policy (PIB / CACP):** Aligned Soybean (`₹5,708/q`), Cotton Medium (`₹8,267/q`), Paddy Common (`₹2,441/q`), Wheat (`₹2,585/q`), Maize (`₹2,410/q`), Groundnut (`₹7,517/q`), Mustard (`₹6,200/q`), Gram (`₹5,875/q`), Tur (`₹8,450/q`), and Sugarcane FRP (`₹365/q`).
