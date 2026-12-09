"""
causal_engine.py - Cross-Fitted Doubly Robust (AIPW) & Log-Scale T-Learner Causal Engine
AgriAttribute AI — Syngenta Biologicals × ANNAM.AI Hack Core 2026 (PS-07)

Design principles:
1. Separates associative feature attribution (TreeSHAP on yield model) from counterfactual
   treatment effect estimation (T-Learner & cross-fitted AIPW CATE).
2. Models treated mu_1(x) and control mu_0(x) outcomes in log(1 + yield) space so
   380 q/ac Sugarcane does not dominate gradients over 8-11 q/ac pulses & oilseeds.
3. Evaluates cluster-robust standard errors grouped by `experiment_id`, propensity overlap
   / covariate balance (SMD), VanderWeele-Ding E-value sensitivity, and feature OOD checks.
4. Explicitly flags when inference rests on synthetic benchmark simulations rather than
   independently randomized commercial farmer trials.
"""

from __future__ import annotations

import json
import os
import warnings
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

try:
    from services.field_context import ENCODED_COLUMNS, FieldContext
except (ImportError, ModuleNotFoundError):
    from field_context import ENCODED_COLUMNS, FieldContext


ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_TRIALS_CSV = os.path.join(ROOT_DIR, "data", "field_trials.csv")
DEFAULT_CAUSAL_PKL = os.path.join(ROOT_DIR, "models", "causal_artifacts.pkl")
DEFAULT_BOUNDS_JSON = os.path.join(ROOT_DIR, "models", "feature_bounds.json")

SEED = 42

CONFOUNDER_BASE_COLS = [
    "soil_organic_carbon",
    "soil_ph",
    "nitrogen_kgha",
    "phosphorus_kgha",
    "potassium_kgha",
    "clay_content_pct",
    "sulphur_ppm",
    "zinc_ppm",
    "boron_ppm",
    "cumulative_rainfall_mm",
    "growing_degree_days",
    "avg_temperature_c",
    "heat_stress_days",
    "peak_ndvi",
]


def _build_confounder_matrix(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """Builds exact confounder matrix X_c without treatment leakage columns."""
    df_enc = pd.get_dummies(df, columns=["crop_type", "region"], drop_first=False)
    expected_cat = [
        c for c in ENCODED_COLUMNS if c.startswith("crop_type_") or c.startswith("region_")
    ]
    conf_cols = CONFOUNDER_BASE_COLS + expected_cat
    X_c = df_enc.reindex(columns=conf_cols, fill_value=0.0).astype(float)
    return X_c, conf_cols


def _make_log_outcome_learner(seed: int = SEED) -> GradientBoostingRegressor:
    """Smooth regularized GBDT in log(1+y) space that transfers stress slopes across crops."""
    return GradientBoostingRegressor(
        n_estimators=180,
        max_depth=3,
        learning_rate=0.045,
        subsample=0.85,
        min_samples_leaf=8,
        random_state=seed,
    )


def _compute_smd(
    X: pd.DataFrame,
    t: np.ndarray,
    weights: Optional[np.ndarray] = None,
    cols: Optional[List[str]] = None,
) -> Dict[str, float]:
    """Computes absolute Standardized Mean Difference (SMD) across pre-treatment covariates."""
    cols = cols or CONFOUNDER_BASE_COLS
    smds: Dict[str, float] = {}
    t_mask = t == 1
    c_mask = t == 0
    if not t_mask.any() or not c_mask.any():
        return smds

    for col in cols:
        vals = X[col].values.astype(float)
        if weights is None:
            m1, v1 = np.mean(vals[t_mask]), np.var(vals[t_mask], ddof=1)
            m0, v0 = np.mean(vals[c_mask]), np.var(vals[c_mask], ddof=1)
        else:
            w1 = weights[t_mask]
            w0 = weights[c_mask]
            m1 = np.average(vals[t_mask], weights=w1)
            m0 = np.average(vals[c_mask], weights=w0)
            v1 = np.average((vals[t_mask] - m1) ** 2, weights=w1)
            v0 = np.average((vals[c_mask] - m0) ** 2, weights=w0)
        pooled = np.sqrt(max(1e-8, 0.5 * (v1 + v0)))
        smds[col] = round(float(abs(m1 - m0) / pooled), 4)
    return smds


def _vanderweele_e_value(pct_lift: float, baseline_cv: float = 0.14) -> float:
    """
    Approximates the VanderWeele & Ding (2017) E-value for unmeasured confounding sensitivity.
    Converts standardized mean shift d = pct_lift / cv into approximate risk ratio via Chinn (2000).
    """
    if pct_lift <= 0:
        return 1.0
    d = abs(pct_lift) / max(0.05, baseline_cv)
    rr = float(np.exp(0.91 * d))
    if rr <= 1.0:
        return 1.0
    return round(float(rr + np.sqrt(rr * (rr - 1.0))), 2)


def fit_causal_artifacts(
    trials_csv: str = DEFAULT_TRIALS_CSV,
    n_bootstrap: int = 24,
    seed: int = SEED,
) -> Dict[str, Any]:
    """
    Fits cross-fitted AIPW ATE, cluster-robust SEs, propensity model, and
    log-scale T-learner ensembles with cluster bootstrap over experiment_id.
    """
    df = pd.read_csv(trials_csv)
    X_c, conf_cols = _build_confounder_matrix(df)
    y = df["yield"].values.astype(float)
    z = np.log1p(y)
    t = df["bio_applied"].values.astype(int)
    groups = df["experiment_id"].values
    crops = df["crop"].values

    # Cross-fitted AIPW nuisances grouped by experiment_id (5 folds)
    n = len(df)
    mu0_hat = np.zeros(n, dtype=float)
    mu1_hat = np.zeros(n, dtype=float)
    rel_mu0_log = np.zeros(n, dtype=float)
    rel_mu1_log = np.zeros(n, dtype=float)
    e_hat = np.full(n, 0.5, dtype=float)

    gkf = GroupKFold(n_splits=5)
    for fold_idx, (tr_idx, val_idx) in enumerate(gkf.split(X_c, y, groups=groups)):
        X_tr, X_val = X_c.iloc[tr_idx], X_c.iloc[val_idx]
        t_tr = t[tr_idx]
        z_tr = z[tr_idx]

        # Propensity model e(x) = P(T=1|X)
        prop_clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
        prop_clf.fit(X_tr, t_tr)
        e_val = np.clip(prop_clf.predict_proba(X_val)[:, 1], 0.05, 0.95)
        e_hat[val_idx] = e_val

        # Log-scale T-learner outcomes
        m0 = _make_log_outcome_learner(seed + fold_idx).fit(X_tr[t_tr == 0], z_tr[t_tr == 0])
        m1 = _make_log_outcome_learner(seed + 100 + fold_idx).fit(X_tr[t_tr == 1], z_tr[t_tr == 1])
        z0_val = m0.predict(X_val)
        z1_val = m1.predict(X_val)

        rel_mu0_log[val_idx] = z0_val
        rel_mu1_log[val_idx] = z1_val
        mu0_hat[val_idx] = np.expm1(z0_val)
        mu1_hat[val_idx] = np.expm1(z1_val)

    # AIPW doubly robust influence function in q/acre and relative log-lift
    psi_q = (
        (mu1_hat - mu0_hat)
        + (t * (y - mu1_hat) / e_hat)
        - ((1 - t) * (y - mu0_hat) / (1.0 - e_hat))
    )
    psi_rel = (
        (rel_mu1_log - rel_mu0_log)
        + (t * (z - rel_mu1_log) / e_hat)
        - ((1 - t) * (z - rel_mu0_log) / (1.0 - e_hat))
    )

    # Cluster-robust aggregation by experiment_id
    eval_df = pd.DataFrame(
        {
            "experiment_id": groups,
            "crop": crops,
            "psi_q": psi_q,
            "psi_rel": psi_rel,
            "pred_cate_q": mu1_hat - mu0_hat,
            "t": t,
            "y": y,
        }
    )
    cluster_df = eval_df.groupby("experiment_id", as_index=False).agg(
        crop=("crop", "first"),
        psi_q=("psi_q", "mean"),
        psi_rel=("psi_rel", "mean"),
    )

    ate_q = float(cluster_df["psi_q"].mean())
    ate_se_q = float(cluster_df["psi_q"].std(ddof=1) / np.sqrt(len(cluster_df)))
    ate_rel = float(np.expm1(cluster_df["psi_rel"].mean()))
    ate_rel_se = float(cluster_df["psi_rel"].std(ddof=1) / np.sqrt(len(cluster_df)))

    # Per-crop doubly robust AIPW ATE & cluster-robust 95% CIs
    per_crop_aipw: Dict[str, Dict[str, float]] = {}
    for crop_name, cg in cluster_df.groupby("crop"):
        m_q = float(cg["psi_q"].mean())
        se_q = float(cg["psi_q"].std(ddof=1) / np.sqrt(max(1, len(cg))))
        m_rel = float(np.expm1(cg["psi_rel"].mean()))
        se_rel = float(cg["psi_rel"].std(ddof=1) / np.sqrt(max(1, len(cg))))
        per_crop_aipw[str(crop_name)] = {
            "n_experiments": int(len(cg)),
            "aipw_ate_q_acre": round(m_q, 3),
            "cluster_se_q_acre": round(se_q, 3),
            "ci95_low_q_acre": round(m_q - 1.96 * se_q, 3),
            "ci95_high_q_acre": round(m_q + 1.96 * se_q, 3),
            "aipw_rel_lift_pct": round(m_rel * 100.0, 2),
            "e_value": _vanderweele_e_value(m_rel),
        }

    # Covariate balance (pre & IPW-weighted SMD) and overlap stats
    ipw = np.where(t == 1, 1.0 / e_hat, 1.0 / (1.0 - e_hat))
    smd_unweighted = _compute_smd(X_c, t, weights=None)
    smd_ipw = _compute_smd(X_c, t, weights=ipw)
    overlap_frac = float(np.mean((e_hat >= 0.10) & (e_hat <= 0.90)))

    # Counterfactual validation against paired truth (when paired experiment differences exist)
    paired_validation = {}
    treated_sub = df[df["bio_applied"] == 1]
    if "yield_difference" in df.columns and len(treated_sub) > 10:
        tr_idx_mask = (df["bio_applied"] == 1).values
        pred_cate_tr = (mu1_hat - mu0_hat)[tr_idx_mask]
        true_lift_tr = df.loc[tr_idx_mask, "yield_difference"].values
        base_tr = np.maximum(1.0, df.loc[tr_idx_mask, "baseline_yield"].values)
        rel_pred = pred_cate_tr / base_tr
        rel_true = true_lift_tr / base_tr
        paired_corr_rel = float(np.corrcoef(rel_pred, rel_true)[0, 1]) if np.std(rel_pred) > 1e-8 else 0.0
        paired_validation = {
            "paired_mean_true_lift_q": round(float(np.mean(true_lift_tr)), 3),
            "paired_mean_pred_cate_q": round(float(np.mean(pred_cate_tr)), 3),
            "relative_lift_correlation": round(paired_corr_rel, 4),
            "absolute_cate_rmse_q": round(float(np.sqrt(np.mean((pred_cate_tr - true_lift_tr) ** 2))), 3),
        }

    # Production full-sample log-scale T-learner + cluster bootstrap ensemble for individual CATE CIs
    full_m0 = _make_log_outcome_learner(seed).fit(X_c[t == 0], z[t == 0])
    full_m1 = _make_log_outcome_learner(seed + 1).fit(X_c[t == 1], z[t == 1])
    full_prop = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500)).fit(X_c, t)

    rng = np.random.default_rng(seed)
    unique_clusters = np.unique(groups)
    cluster_to_rows: Dict[str, np.ndarray] = {
        c_id: np.where(groups == c_id)[0] for c_id in unique_clusters
    }

    boot_models: List[Tuple[Ridge, Ridge]] = []
    # Fast regularized Ridge in log-space for cluster-bootstrap dispersion of tau(x)
    # Using feature standardization + ridge gives fast (<10ms) cluster-bootstrap uncertainty without heavy tree bloat
    for b in range(n_bootstrap):
        sampled_clusters = rng.choice(unique_clusters, size=len(unique_clusters), replace=True)
        boot_idx = np.concatenate([cluster_to_rows[c_id] for c_id in sampled_clusters])
        X_b = X_c.iloc[boot_idx]
        z_b = z[boot_idx]
        t_b = t[boot_idx]
        b_m0 = make_pipeline(StandardScaler(), Ridge(alpha=6.0)).fit(X_b[t_b == 0], z_b[t_b == 0])
        b_m1 = make_pipeline(StandardScaler(), Ridge(alpha=6.0)).fit(X_b[t_b == 1], z_b[t_b == 1])
        boot_models.append((b_m0, b_m1))

    is_synth = bool(df["is_synthetic"].iloc[0]) if "is_synthetic" in df.columns else True

    return {
        "version": "causal-aipw-v2.2",
        "is_synthetic": is_synth,
        "confounder_cols": conf_cols,
        "full_m0": full_m0,
        "full_m1": full_m1,
        "propensity_model": full_prop,
        "boot_models": boot_models,
        "global_summary": {
            "n_observations": int(n),
            "n_experiments_clusters": int(len(cluster_df)),
            "aipw_ate_q_acre": round(ate_q, 3),
            "cluster_se_q_acre": round(ate_se_q, 3),
            "aipw_ate_ci95": [round(ate_q - 1.96 * ate_se_q, 3), round(ate_q + 1.96 * ate_se_q, 3)],
            "aipw_rel_ate_pct": round(ate_rel * 100.0, 2),
            "aipw_rel_se_pct": round(ate_rel_se * 100.0, 2),
            "overall_e_value": _vanderweele_e_value(ate_rel),
            "propensity_min": round(float(np.min(e_hat)), 4),
            "propensity_max": round(float(np.max(e_hat)), 4),
            "overlap_fraction_01_09": round(overlap_frac, 4),
            "max_unweighted_smd": round(max(smd_unweighted.values()) if smd_unweighted else 0.0, 4),
            "max_ipw_smd": round(max(smd_ipw.values()) if smd_ipw else 0.0, 4),
            "smd_unweighted": smd_unweighted,
            "smd_ipw": smd_ipw,
            "paired_validation": paired_validation,
        },
        "per_crop_aipw": per_crop_aipw,
    }


def save_causal_artifacts(
    output_path: str = DEFAULT_CAUSAL_PKL,
    trials_csv: str = DEFAULT_TRIALS_CSV,
) -> Dict[str, Any]:
    """Fits and persists serialized causal engine artifacts to models/causal_artifacts.pkl."""
    artifacts = fit_causal_artifacts(trials_csv=trials_csv)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    joblib.dump(artifacts, output_path)
    return artifacts


def safe_joblib_load(path: str) -> Any:
    """Loads a joblib artifact only if present and free of sklearn ABI mismatch warnings/errors."""
    if not path or not os.path.exists(path):
        return None
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            obj = joblib.load(path)
        for w in caught:
            if "InconsistentVersionWarning" in type(w.message).__name__:
                return None
        return obj
    except Exception:
        return None


@lru_cache(maxsize=1)
def load_causal_artifacts(path: str = DEFAULT_CAUSAL_PKL) -> Dict[str, Any]:
    """Loads persisted causal engine artifacts or refits cleanly on ABI mismatch/absence."""
    loaded = safe_joblib_load(path)
    if loaded is not None:
        return loaded
    return fit_causal_artifacts()


@lru_cache(maxsize=1)
def _load_feature_bounds(path: str = DEFAULT_BOUNDS_JSON) -> Dict[str, Any]:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def check_field_ood(field_ctx: FieldContext) -> List[Dict[str, Any]]:
    """Checks current field telemetry against empirical training percentile bounds."""
    bounds = _load_feature_bounds()
    if not bounds:
        return []

    crop_bounds = bounds.get("per_crop", {}).get(field_ctx.proxy_crop, {})
    global_bounds = bounds.get("global", {})
    warnings: List[Dict[str, Any]] = []

    checks = [
        ("cumulative_rainfall_mm", field_ctx.cumulative_rainfall_mm, "Seasonal Rainfall (mm)"),
        ("avg_temperature_c", field_ctx.temp_c, "Temperature (°C)"),
        ("heat_stress_days", field_ctx.heat_stress_days, "Heat Stress Days"),
        ("soil_organic_carbon", field_ctx.soc, "Soil Organic Carbon (%)"),
        ("soil_ph", field_ctx.ph, "Soil pH"),
        ("nitrogen_kgha", field_ctx.nitrogen, "Available Nitrogen (kg/ha)"),
        ("phosphorus_kgha", field_ctx.phosphorus, "Available P (kg/ha)"),
    ]

    for col, val, label in checks:
        b = crop_bounds.get(col) or global_bounds.get(col)
        if not b:
            continue
        low = float(b.get("p01", b.get("min", -1e9)))
        high = float(b.get("p99", b.get("max", 1e9)))
        if val < low or val > high:
            warnings.append(
                {
                    "feature": col,
                    "label": label,
                    "observed_value": round(float(val), 2),
                    "expected_range": f"{low:.1f} – {high:.1f}",
                    "severity": "OOD_EXTRAPOLATION",
                    "message": f"{label} ({val:.1f}) falls outside the calibrated range [{low:.1f}, {high:.1f}] for {field_ctx.proxy_crop}; uncertainty is elevated.",
                }
            )
    return warnings


def estimate_field_cate(
    field_ctx: FieldContext,
    artifacts: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Computes counterfactual causal CATE estimate tau(x) = E[Y(1)-Y(0)|X=x]
    with cluster-bootstrap 95% CI, propensity positivity check, OOD checks, and crop AIPW baseline.
    """
    art = artifacts or load_causal_artifacts()
    conf_cols: List[str] = art["confounder_cols"]
    df_feat = field_ctx.to_feature_dataframe()
    X_row = df_feat.reindex(columns=conf_cols, fill_value=0.0).astype(float)

    z0 = float(art["full_m0"].predict(X_row)[0])
    z1 = float(art["full_m1"].predict(X_row)[0])
    y0_hat = float(max(0.5, np.expm1(z0)))
    y1_hat = float(max(0.5, np.expm1(z1)))
    cate_q = y1_hat - y0_hat
    cate_pct = ((y1_hat / max(0.5, y0_hat)) - 1.0) * 100.0

    # Propensity & positivity diagnostic
    e_x = float(np.clip(art["propensity_model"].predict_proba(X_row)[0, 1], 0.01, 0.99))
    positivity_ok = 0.10 <= e_x <= 0.90

    # Cluster-bootstrap dispersion around point CATE (centered cleanly on point estimate)
    boot_deltas = []
    for b_m0, b_m1 in art.get("boot_models", []):
        bz0 = float(b_m0.predict(X_row)[0])
        bz1 = float(b_m1.predict(X_row)[0])
        boot_deltas.append(float(np.expm1(bz1) - np.expm1(bz0)))

    if boot_deltas:
        se_boot = float(np.std(boot_deltas, ddof=1))
        rel_spread = abs(float(np.percentile(boot_deltas, 97.5)) - float(np.percentile(boot_deltas, 2.5))) * 0.5
        half_width = max(0.05 * y0_hat, min(0.30 * y0_hat, max(1.96 * se_boot, rel_spread)))
    else:
        half_width = 0.05 * y0_hat

    crop_aipw = art.get("per_crop_aipw", {}).get(field_ctx.proxy_crop, {})
    ood_warnings = check_field_ood(field_ctx)

    # Widen CI conservatively when inputs fall out-of-distribution
    if ood_warnings:
        half_width *= 1.35

    is_synthetic = bool(art.get("is_synthetic", True))
    return {
        "method": "Cross-Fitted AIPW + Log-Scale T-Learner (Cluster Bootstrap SE)",
        "is_synthetic_benchmark": is_synthetic,
        "untreated_counterfactual_q_acre": round(y0_hat, 2),
        "treated_counterfactual_q_acre": round(y1_hat, 2),
        "cate_q_acre": round(cate_q, 2),
        "cate_ci95_low_q_acre": round(cate_q - half_width, 2),
        "cate_ci95_high_q_acre": round(cate_q + half_width, 2),
        "cate_pct_lift": round(cate_pct, 2),
        "propensity_score": round(e_x, 3),
        "positivity_status": "STRONG_OVERLAP" if positivity_ok else "LOW_OVERLAP_WARNING",
        "crop_aipw_summary": crop_aipw,
        "global_diagnostics": art.get("global_summary", {}),
        "ood_warnings": ood_warnings,
        "identifiability_caveat": (
            "Estimated from synthetic parametric RCBD simulations calibrated to ICAR/DAC&FW benchmarks; "
            "represents conditional stress-response model behavior, not verified farmer RCT trials."
            if is_synthetic
            else "Estimated from empirical field trials with cluster-robust standard errors."
        ),
    }


if __name__ == "__main__":
    summary_art = save_causal_artifacts()
    gs = summary_art["global_summary"]
    print("=" * 72)
    print("CAUSAL ENGINE v2.2 (AIPW + LOG-SCALE T-LEARNER) SUMMARY")
    print("=" * 72)
    print(f"Experiments (clusters): {gs['n_experiments_clusters']} ({gs['n_observations']} plots)")
    print(f"Global AIPW ATE: {gs['aipw_ate_q_acre']:+.3f} q/ac (95% CI: {gs['aipw_ate_ci95']})")
    print(f"Global Relative ATE: {gs['aipw_rel_ate_pct']:+.2f}% | Overall E-value: {gs['overall_e_value']}")
    print(f"Overlap (0.10 <= e(x) <= 0.90): {gs['overlap_fraction_01_09']*100:.1f}% | Max SMD: {gs['max_unweighted_smd']} -> IPW {gs['max_ipw_smd']}")
    print(f"Paired CATE validation: {gs['paired_validation']}")
    print(f"Saved causal artifacts to {DEFAULT_CAUSAL_PKL}")
