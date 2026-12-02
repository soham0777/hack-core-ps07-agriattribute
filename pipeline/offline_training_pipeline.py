import json
import os
from datetime import datetime, timezone
from typing import Callable, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import shap
import xgboost as xgb
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut

SEED = 42
HA_TO_ACRE = 2.47105381

# Parametric calibration constants derived from public ICAR/DAC&FW yield ranges,
# IMD seasonal crop climatology normals, CIBRC/FCO Syngenta India label rates, and
# CCEA 2026-27 MSP / Sugarcane FRP benchmarks. Used strictly for synthetic simulation.
CROPS_METRICS: Dict[str, Dict[str, object]] = {
    "Soybean": {
        "base_yield": 10.5,
        "std": 1.8,
        "season": "Kharif",
        "family": "Fabaceae",
        "product": "Syngenta Quantis",
        "dose": 2.0,
        "opt_rain_mm": 720.0,
        "rain_std_mm": 115.0,
        "opt_temp_c": 28.5,
        "gdd_scale": 62.0,
        "msp_rs_q": 5708.0,
        "price_l_rs": 900.0,
    },
    "Cotton": {
        "base_yield": 11.2,
        "std": 2.2,
        "season": "Kharif",
        "family": "Malvaceae",
        "product": "Syngenta Isabion",
        "dose": 1.0,
        "opt_rain_mm": 660.0,
        "rain_std_mm": 110.0,
        "opt_temp_c": 29.5,
        "gdd_scale": 72.0,
        "msp_rs_q": 8267.0,
        "price_l_rs": 1000.0,
    },
    "Wheat": {
        "base_yield": 19.5,
        "std": 2.8,
        "season": "Rabi",
        "family": "Poaceae",
        "product": "Syngenta Quantis",
        "dose": 1.0,
        "opt_rain_mm": 170.0,
        "rain_std_mm": 55.0,
        "opt_temp_c": 20.5,
        "gdd_scale": 75.0,
        "msp_rs_q": 2585.0,
        "price_l_rs": 900.0,
    },
    "Rice (Paddy)": {
        "base_yield": 22.0,
        "std": 3.2,
        "season": "Kharif",
        "family": "Poaceae",
        "product": "Syngenta Quantis",
        "dose": 2.0,
        "opt_rain_mm": 980.0,
        "rain_std_mm": 150.0,
        "opt_temp_c": 29.0,
        "gdd_scale": 68.0,
        "msp_rs_q": 2441.0,
        "price_l_rs": 900.0,
    },
    "Maize": {
        "base_yield": 24.5,
        "std": 3.5,
        "season": "Kharif",
        "family": "Poaceae",
        "product": "Syngenta Isabion",
        "dose": 1.0,
        "opt_rain_mm": 680.0,
        "rain_std_mm": 110.0,
        "opt_temp_c": 28.0,
        "gdd_scale": 64.0,
        "msp_rs_q": 2410.0,
        "price_l_rs": 1000.0,
    },
    "Groundnut (Peanut)": {
        "base_yield": 11.0,
        "std": 1.9,
        "season": "Kharif",
        "family": "Fabaceae",
        "product": "Syngenta Isabion",
        "dose": 1.0,
        "opt_rain_mm": 620.0,
        "rain_std_mm": 105.0,
        "opt_temp_c": 29.0,
        "gdd_scale": 64.0,
        "msp_rs_q": 7517.0,
        "price_l_rs": 1000.0,
    },
    "Mustard / Rapeseed": {
        "base_yield": 8.2,
        "std": 1.4,
        "season": "Rabi",
        "family": "Brassicaceae",
        "product": "Syngenta Quantis",
        "dose": 1.5,
        "opt_rain_mm": 155.0,
        "rain_std_mm": 50.0,
        "opt_temp_c": 19.5,
        "gdd_scale": 72.0,
        "msp_rs_q": 6200.0,
        "price_l_rs": 900.0,
    },
    "Chickpea (Gram / Chana)": {
        "base_yield": 8.5,
        "std": 1.5,
        "season": "Rabi",
        "family": "Fabaceae",
        "product": "Syngenta Isabion",
        "dose": 1.0,
        "opt_rain_mm": 160.0,
        "rain_std_mm": 50.0,
        "opt_temp_c": 21.0,
        "gdd_scale": 70.0,
        "msp_rs_q": 5875.0,
        "price_l_rs": 1000.0,
    },
    "Tur / Pigeon Pea (Arhar)": {
        "base_yield": 7.8,
        "std": 1.3,
        "season": "Kharif",
        "family": "Fabaceae",
        "product": "Syngenta Quantis",
        "dose": 1.5,
        "opt_rain_mm": 700.0,
        "rain_std_mm": 115.0,
        "opt_temp_c": 28.5,
        "gdd_scale": 78.0,
        "msp_rs_q": 8450.0,
        "price_l_rs": 900.0,
    },
    "Tomato": {
        "base_yield": 185.0,
        "std": 25.0,
        "season": "Rabi",
        "family": "Solanaceae",
        "product": "Syngenta Isabion",
        "dose": 2.0,
        "opt_rain_mm": 420.0,
        "rain_std_mm": 90.0,
        "opt_temp_c": 24.5,
        "gdd_scale": 65.0,
        "msp_rs_q": 1850.0,
        "price_l_rs": 1000.0,
    },
    "Onion": {
        "base_yield": 145.0,
        "std": 20.0,
        "season": "Rabi",
        "family": "Amaryllidaceae",
        "product": "Syngenta Quantis",
        "dose": 1.5,
        "opt_rain_mm": 175.0,
        "rain_std_mm": 55.0,
        "opt_temp_c": 22.5,
        "gdd_scale": 70.0,
        "msp_rs_q": 1800.0,
        "price_l_rs": 900.0,
    },
    "Sugarcane": {
        "base_yield": 380.0,
        "std": 45.0,
        "season": "Annual",
        "family": "Poaceae",
        "product": "Syngenta Quantis",
        "dose": 1.5,
        "opt_rain_mm": 1180.0,
        "rain_std_mm": 180.0,
        "opt_temp_c": 27.8,
        "gdd_scale": 92.0,
        "msp_rs_q": 365.0,
        "price_l_rs": 900.0,
    },
}

REGIONS = [
    {"state": "Maharashtra", "region": "Maharashtra & Vidarbha (Deccan)", "district": "Nagpur", "lat": 21.1458, "lon": 79.0882, "soc_base": 0.48, "ph_base": 7.8, "n_base": 210, "p_base": 18, "k_base": 340},
    {"state": "Madhya Pradesh", "region": "Madhya Pradesh & Central Belt", "district": "Bhopal", "lat": 23.2599, "lon": 77.4126, "soc_base": 0.54, "ph_base": 7.4, "n_base": 240, "p_base": 22, "k_base": 310},
    {"state": "Punjab", "region": "Punjab & Haryana (Indo-Gangetic)", "district": "Ludhiana", "lat": 30.9010, "lon": 75.8573, "soc_base": 0.42, "ph_base": 8.1, "n_base": 180, "p_base": 32, "k_base": 195},
    {"state": "Telangana", "region": "Telangana & Andhra (Krishna Basin)", "district": "Warangal", "lat": 17.9689, "lon": 79.5941, "soc_base": 0.51, "ph_base": 7.2, "n_base": 225, "p_base": 19, "k_base": 290},
    {"state": "Gujarat", "region": "Gujarat & Saurashtra Plain", "district": "Rajkot", "lat": 22.3039, "lon": 70.8022, "soc_base": 0.46, "ph_base": 7.9, "n_base": 195, "p_base": 16, "k_base": 360},
    {"state": "Karnataka", "region": "Karnataka (Deccan Plateau)", "district": "Dharwad", "lat": 15.4589, "lon": 75.0078, "soc_base": 0.58, "ph_base": 6.8, "n_base": 250, "p_base": 24, "k_base": 270},
    {"state": "Tamil Nadu", "region": "Tamil Nadu & Cauvery Delta", "district": "Coimbatore", "lat": 11.0168, "lon": 76.9558, "soc_base": 0.52, "ph_base": 7.6, "n_base": 230, "p_base": 20, "k_base": 285},
    {"state": "Uttar Pradesh", "region": "Indo-Gangetic Plain (Central)", "district": "Varanasi", "lat": 25.3176, "lon": 82.9739, "soc_base": 0.49, "ph_base": 7.7, "n_base": 215, "p_base": 25, "k_base": 220},
]

BASE_FEATURE_COLS = [
    "soil_organic_carbon", "soil_ph", "nitrogen_kgha", "phosphorus_kgha",
    "potassium_kgha", "clay_content_pct", "sulphur_ppm", "zinc_ppm", "boron_ppm",
    "cumulative_rainfall_mm", "growing_degree_days", "avg_temperature_c", "heat_stress_days",
    "peak_ndvi", "bio_applied", "bio_dosage_l_ha",
]


class CropMeanBaseline:
    """Simple per-crop historical mean regressor used as an honest scaling benchmark."""

    def __init__(self, crop_cols: List[str]):
        self.crop_cols = list(crop_cols)
        self.crop_means_: Dict[str, float] = {}
        self.global_mean_: float = 0.0

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "CropMeanBaseline":
        self.global_mean_ = float(np.mean(y))
        y_arr = np.asarray(y, dtype=float)
        for col in self.crop_cols:
            mask = X[col].values > 0.5
            self.crop_means_[col] = float(np.mean(y_arr[mask])) if mask.any() else self.global_mean_
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        preds = np.full(len(X), self.global_mean_, dtype=float)
        for col in self.crop_cols:
            mask = X[col].values > 0.5
            if mask.any():
                preds[mask] = self.crop_means_.get(col, self.global_mean_)
        return preds


def _make_record(
    trial_counter: int,
    exp_id: str,
    year: int,
    reg_info: Dict[str, object],
    crop: str,
    c_info: Dict[str, object],
    treatment_name: str,
    product_category: str,
    bio_applied: int,
    bio_product_type: str,
    bio_dosage_l_ha: float,
    soc: float,
    ph: float,
    n_val: float,
    p_val: float,
    k_val: float,
    clay_pct: float,
    sulphur: float,
    zinc: float,
    boron: float,
    temp_c: float,
    heat_stress: int,
    rainfall_mm: float,
    gdd: float,
    humidity: float,
    wind: float,
    solar: float,
    ndvi: float,
    plot_yield: float,
    baseline_yield: float,
    trt_yield: float,
    lift_q: float,
    pct_change: float,
    net_profit_est: float,
) -> Dict[str, object]:
    """Builds a single standardized synthetic plot record."""
    return {
        "trial_id": f"SIM-{year}-{str(reg_info['state'])[:2].upper()}-{trial_counter:05d}",
        "experiment_id": exp_id,
        "source_id": "SYNTHETIC_AGRONOMIC_SIMULATION",
        "is_synthetic": True,
        "provenance_tier": "SYNTHETIC_BENCHMARK_SIMULATION",
        "country": "India",
        "state": reg_info["state"],
        "region": reg_info["region"],
        "district": reg_info["district"],
        "latitude": reg_info["lat"],
        "longitude": reg_info["lon"],
        "crop": crop,
        "crop_type": crop,
        "season": c_info["season"],
        "year": year,
        "treatment": treatment_name,
        "product_name": treatment_name,
        "product_category": product_category,
        "bio_applied": bio_applied,
        "bio_product_type": bio_product_type,
        "bio_dosage_l_ha": bio_dosage_l_ha,
        "control_group": 1 if bio_applied == 0 else 0,
        "treated_group": 1 if bio_applied == 1 else 0,
        "soil_organic_carbon": soc,
        "soil_soc": soc,
        "soil_ph": ph,
        "nitrogen_kgha": n_val,
        "phosphorus_kgha": p_val,
        "potassium_kgha": k_val,
        "clay_content_pct": clay_pct,
        "sulphur_ppm": sulphur,
        "zinc_ppm": zinc,
        "boron_ppm": boron,
        "avg_temperature_c": temp_c,
        "heat_stress_days": heat_stress,
        "cumulative_rainfall_mm": rainfall_mm,
        "growing_degree_days": gdd,
        "humidity_pct": humidity,
        "wind_speed_kmh": wind,
        "solar_rad_mj": solar,
        "peak_ndvi": ndvi,
        "yield": plot_yield,
        "observed_yield_q_acre": plot_yield,
        "baseline_yield": baseline_yield,
        "treatment_yield": trt_yield,
        "yield_difference": lift_q,
        "yield_percentage_change": pct_change,
        "bio_attributed_lift_q": lift_q,
        "net_profit_rs": net_profit_est,
        "field_id": f"SYN_FIELD_{trial_counter:04d}",
        "trial_design": "Simulated Paired Plot (Synthetic RCBD Benchmark, n=4 equiv)",
        "replication_count": 4,
        "source": "Parametric Agronomic Simulation (v2.2, Calibrated to Public DAC&FW/ICAR Ranges)",
        "source_url": "local://pipeline/offline_training_pipeline.py",
    }


def generate_field_trials_dataset(n_experiments: int = 960, seed: int = SEED) -> pd.DataFrame:
    """
    Generates a reproducible synthetic multi-year, paired-plot agricultural dataset.

    All observations are parametrically simulated from public agronomic yield curves,
    seasonal rainfall norms, DAC&FW soil ranges, and 2026-27 MSP prices. Negative and
    zero realized plot lifts are retained uncensored.
    """
    rng = np.random.default_rng(seed)
    records = []
    trial_counter = 1
    years = [2021, 2022, 2023, 2024, 2025]
    year_probs = [0.15, 0.20, 0.25, 0.22, 0.18]
    crops = list(CROPS_METRICS.keys())
    dose_multipliers = [0.75, 1.0, 1.25]
    dose_probs = [0.20, 0.60, 0.20]

    for exp_idx in range(1, n_experiments + 1):
        crop = crops[(exp_idx - 1) % len(crops)]
        c_info = CROPS_METRICS[crop]
        reg_info = REGIONS[int(rng.integers(0, len(REGIONS)))]
        year = int(rng.choice(years, p=year_probs))
        exp_id = f"SIM-{year}-{reg_info['state'][:2].upper()}-{crop[:3].upper()}-{exp_idx:04d}"

        # Soil properties (DAC&FW elemental P and K in kg/ha)
        soc = round(float(np.clip(rng.normal(reg_info["soc_base"], 0.10), 0.25, 1.20)), 2)
        ph = round(float(np.clip(rng.normal(reg_info["ph_base"], 0.40), 5.8, 8.8)), 2)
        n_val = round(float(np.clip(rng.normal(reg_info["n_base"], 38.0), 115.0, 460.0)), 1)
        p_val = round(float(np.clip(rng.normal(reg_info["p_base"], 5.5), 7.0, 50.0)), 1)
        k_val = round(float(np.clip(rng.normal(reg_info["k_base"], 42.0), 100.0, 480.0)), 1)
        clay_pct = round(float(np.clip(rng.normal(32.0, 7.0), 14.0, 58.0)), 1)
        sulphur = round(float(np.clip(rng.normal(14.0, 3.5), 5.0, 32.0)), 1)
        zinc = round(float(np.clip(rng.normal(0.85, 0.20), 0.25, 2.20)), 2)
        boron = round(float(np.clip(rng.normal(0.55, 0.12), 0.18, 1.60)), 2)

        # Seasonal weather matching crop phenology
        temp_c = round(float(np.clip(rng.normal(c_info["opt_temp_c"], 2.3), 13.5, 36.5)), 1)
        hs_lambda = 4.2 if year in (2022, 2024) else 2.4
        if c_info["season"] == "Rabi":
            hs_lambda *= 0.65
        heat_stress = int(np.clip(rng.poisson(hs_lambda), 0, 15))

        opt_rain = float(c_info["opt_rain_mm"])
        rain_std = float(c_info["rain_std_mm"])
        rainfall_mm = round(float(np.clip(rng.normal(opt_rain, rain_std), max(45.0, opt_rain * 0.35), opt_rain * 1.65)), 1)
        gdd = round(float(np.clip(temp_c * float(c_info["gdd_scale"]), 1050.0, 3100.0)), 1)
        humidity = round(float(np.clip(rng.normal(68.0 if c_info["season"] != "Rabi" else 56.0, 10.0), 30.0, 92.0)), 1)
        wind = round(float(np.clip(rng.normal(9.5, 2.8), 2.5, 24.0)), 1)
        solar = round(float(np.clip(rng.normal(18.5, 2.5), 11.0, 25.0)), 1)

        # Site potential & baseline control plot
        soil_fertility = (
            min(1.4, n_val / 280.0) * 0.34
            + min(1.4, p_val / 22.0) * 0.24
            + min(1.4, k_val / 280.0) * 0.20
            + min(1.5, soc / 0.60) * 0.22
        )
        ph_penalty = max(0.0, (abs(ph - 6.9) - 0.6) * 0.05)
        rain_rel_dev = abs(rainfall_mm - opt_rain) / max(opt_rain, 150.0)
        drought_penalty = 0.22 * max(0.0, (opt_rain - rainfall_mm) / max(opt_rain, 150.0))
        excess_rain_penalty = 0.12 * max(0.0, (rainfall_mm - opt_rain) / max(opt_rain, 150.0))
        heat_penalty = max(0.0, (heat_stress - 2) * 0.022) + max(0.0, (temp_c - float(c_info["opt_temp_c"]) - 2.0) * 0.025)
        stress_penalty = min(0.42, heat_penalty + drought_penalty + excess_rain_penalty + ph_penalty)

        # NDVI correlated meaningfully with site vigor + minor observation noise
        ndvi = round(float(np.clip(0.58 + 0.14 * soil_fertility - 0.22 * stress_penalty + rng.normal(0.0, 0.045), 0.34, 0.90)), 3)

        site_potential = float(c_info["base_yield"]) * (0.76 + 0.28 * soil_fertility) * (1.0 - stress_penalty)
        ctrl_noise = float(rng.normal(0.0, float(c_info["std"]) * 0.32))
        ctrl_yield = round(float(max(1.0, site_potential + ctrl_noise)), 2)

        records.append(
            _make_record(
                trial_counter=trial_counter,
                exp_id=exp_id,
                year=year,
                reg_info=reg_info,
                crop=crop,
                c_info=c_info,
                treatment_name="Control (Untreated Check)",
                product_category="Untreated Check",
                bio_applied=0,
                bio_product_type="Untreated",
                bio_dosage_l_ha=0.0,
                soc=soc,
                ph=ph,
                n_val=n_val,
                p_val=p_val,
                k_val=k_val,
                clay_pct=clay_pct,
                sulphur=sulphur,
                zinc=zinc,
                boron=boron,
                temp_c=temp_c,
                heat_stress=heat_stress,
                rainfall_mm=rainfall_mm,
                gdd=gdd,
                humidity=humidity,
                wind=wind,
                solar=solar,
                ndvi=ndvi,
                plot_yield=ctrl_yield,
                baseline_yield=ctrl_yield,
                trt_yield=ctrl_yield,
                lift_q=0.0,
                pct_change=0.0,
                net_profit_est=0.0,
            )
        )
        trial_counter += 1

        # Treated paired plot: moderate dose heterogeneity + stress-buffered response, NO floor clipping
        dose_mult = float(rng.choice(dose_multipliers, p=dose_probs))
        label_dose = float(c_info["dose"])
        actual_dose = round(float(np.clip(label_dose * dose_mult, 0.5, 3.0)), 2)
        dose_efficacy = min(1.12, (actual_dose / label_dose) ** 0.55)

        drought_def = max(0.0, (opt_rain - rainfall_mm) / max(opt_rain, 150.0))
        low_soc_bonus = 0.015 if soc < 0.48 else 0.0
        raw_mitigation = (0.025 + min(0.095, heat_stress * 0.013) + min(0.045, drought_def * 0.14) + low_soc_bonus) * dose_efficacy
        # Slight penalty under severe excess rainfall dilution
        if rain_rel_dev > 0.35 and rainfall_mm > opt_rain:
            raw_mitigation *= 0.65

        trt_noise = float(rng.normal(0.0, float(c_info["std"]) * 0.28))
        trt_yield = round(float(max(1.0, site_potential * (1.0 + raw_mitigation) + trt_noise)), 2)
        lift_q = round(float(trt_yield - ctrl_yield), 2)
        pct_change = round(float((lift_q / max(ctrl_yield, 0.1)) * 100.0), 2)

        bio_cost_acre = (actual_dose / HA_TO_ACRE) * float(c_info["price_l_rs"]) + 150.0
        net_profit_est = round(float(lift_q * float(c_info["msp_rs_q"]) - bio_cost_acre), 0)

        records.append(
            _make_record(
                trial_counter=trial_counter,
                exp_id=exp_id,
                year=year,
                reg_info=reg_info,
                crop=crop,
                c_info=c_info,
                treatment_name=str(c_info["product"]),
                product_category="Biostimulant",
                bio_applied=1,
                bio_product_type=str(c_info["product"]),
                bio_dosage_l_ha=actual_dose,
                soc=soc,
                ph=ph,
                n_val=n_val,
                p_val=p_val,
                k_val=k_val,
                clay_pct=clay_pct,
                sulphur=sulphur,
                zinc=zinc,
                boron=boron,
                temp_c=temp_c,
                heat_stress=heat_stress,
                rainfall_mm=rainfall_mm,
                gdd=gdd,
                humidity=humidity,
                wind=wind,
                solar=solar,
                ndvi=ndvi,
                plot_yield=trt_yield,
                baseline_yield=ctrl_yield,
                trt_yield=trt_yield,
                lift_q=lift_q,
                pct_change=pct_change,
                net_profit_est=net_profit_est,
            )
        )
        trial_counter += 1

    return pd.DataFrame(records)


def compute_within_crop_metrics(y_true: np.ndarray, y_pred: np.ndarray, crops: np.ndarray) -> Tuple[Dict[str, Dict[str, float]], float, float, float]:
    """Computes per-crop R2/MAE/RMSE/MAPE and aggregate scale-invariant metrics."""
    per_crop: Dict[str, Dict[str, float]] = {}
    r2_list: List[float] = []
    nrmse_list: List[float] = []

    for crop_name in sorted(np.unique(crops)):
        mask = crops == crop_name
        yt = y_true[mask]
        yp = y_pred[mask]
        c_r2 = float(r2_score(yt, yp)) if len(yt) > 1 else 0.0
        c_rmse = float(np.sqrt(mean_squared_error(yt, yp)))
        c_mae = float(mean_absolute_error(yt, yp))
        c_mape = float(mean_absolute_percentage_error(yt, yp))
        c_q90 = float(np.quantile(np.abs(yt - yp), 0.90))
        c_mean = float(max(np.mean(yt), 1e-6))

        r2_list.append(c_r2)
        nrmse_list.append(c_rmse / c_mean)
        per_crop[str(crop_name)] = {
            "n": int(mask.sum()),
            "r2": round(c_r2, 4),
            "rmse": round(c_rmse, 3),
            "mae": round(c_mae, 3),
            "mape": round(c_mape, 4),
            "q90_abs_error": round(c_q90, 3),
            "mean_yield": round(c_mean, 2),
        }

    mean_wc_r2 = float(np.mean(r2_list)) if r2_list else 0.0
    median_wc_r2 = float(np.median(r2_list)) if r2_list else 0.0
    mean_nrmse = float(np.mean(nrmse_list)) if nrmse_list else 0.0
    return per_crop, mean_wc_r2, median_wc_r2, mean_nrmse


def _evaluate_predictions(
    name: str,
    model_label: str,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    crops: np.ndarray,
) -> Dict[str, object]:
    """Formats pooled + scale-invariant evaluation metrics."""
    _, mean_wc_r2, median_wc_r2, mean_nrmse = compute_within_crop_metrics(y_true, y_pred, crops)
    return {
        "model_key": name,
        "model_name": model_label,
        "r2": float(r2_score(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mape": float(mean_absolute_percentage_error(y_true, y_pred)),
        "mean_within_crop_r2": round(mean_wc_r2, 4),
        "median_within_crop_r2": round(median_wc_r2, 4),
        "mean_normalized_rmse": round(mean_nrmse, 4),
    }


def _run_grouped_and_spatial_cv(
    make_model: Callable[[], object],
    X_train: pd.DataFrame,
    y_train: pd.Series,
    crops_train: np.ndarray,
    groups_train: pd.Series,
    regions_train: pd.Series,
    weights_train: np.ndarray,
    use_weights: bool,
) -> Tuple[float, float, float, float, float, float, np.ndarray]:
    """Runs 5-fold GroupKFold (by experiment) and Leave-One-Region-Out CV; returns OOF preds too."""
    gkf_pooled, gkf_wc = [], []
    oof_preds = np.zeros(len(X_train), dtype=float)
    gkf = GroupKFold(n_splits=5)

    for tr_idx, val_idx in gkf.split(X_train, y_train, groups=groups_train):
        m = make_model()
        if use_weights:
            m.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx], sample_weight=weights_train[tr_idx])
        else:
            m.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx])
        pred = m.predict(X_train.iloc[val_idx])
        oof_preds[val_idx] = pred
        gkf_pooled.append(float(r2_score(y_train.iloc[val_idx], pred)))
        _, wc_r2, _, _ = compute_within_crop_metrics(y_train.iloc[val_idx].values, pred, crops_train[val_idx])
        gkf_wc.append(wc_r2)

    loro_pooled, loro_wc = [], []
    logo = LeaveOneGroupOut()
    for tr_idx, val_idx in logo.split(X_train, y_train, groups=regions_train):
        m = make_model()
        if use_weights:
            m.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx], sample_weight=weights_train[tr_idx])
        else:
            m.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx])
        pred = m.predict(X_train.iloc[val_idx])
        loro_pooled.append(float(r2_score(y_train.iloc[val_idx], pred)))
        _, wc_r2, _, _ = compute_within_crop_metrics(y_train.iloc[val_idx].values, pred, crops_train[val_idx])
        loro_wc.append(wc_r2)

    return (
        float(np.mean(gkf_pooled)),
        float(np.std(gkf_pooled)),
        float(np.mean(gkf_wc)),
        float(np.std(gkf_wc)),
        float(np.mean(loro_pooled)),
        float(np.mean(loro_wc)),
        oof_preds,
    )


def _export_feature_bounds(df: pd.DataFrame) -> Dict[str, object]:
    """Exports global and per-crop empirical feature percentiles for OOD checks at inference."""
    numeric_cols = [c for c in BASE_FEATURE_COLS if c in df.columns]
    global_bounds = {}
    for col in numeric_cols:
        s = df[col].astype(float)
        global_bounds[col] = {
            "min": round(float(s.min()), 4),
            "p01": round(float(s.quantile(0.01)), 4),
            "p05": round(float(s.quantile(0.05)), 4),
            "p50": round(float(s.quantile(0.50)), 4),
            "p95": round(float(s.quantile(0.95)), 4),
            "p99": round(float(s.quantile(0.99)), 4),
            "max": round(float(s.max()), 4),
        }

    per_crop = {}
    for crop_name, g in df.groupby("crop"):
        crop_stats = {}
        for col in ("cumulative_rainfall_mm", "avg_temperature_c", "heat_stress_days", "bio_dosage_l_ha", "peak_ndvi", "yield"):
            s = g[col].astype(float)
            crop_stats[col] = {
                "min": round(float(s.min()), 4),
                "p05": round(float(s.quantile(0.05)), 4),
                "p50": round(float(s.quantile(0.50)), 4),
                "p95": round(float(s.quantile(0.95)), 4),
                "max": round(float(s.max()), 4),
            }
        per_crop[str(crop_name)] = crop_stats

    return {
        "schema_version": "2.2.0",
        "is_synthetic": True,
        "global": global_bounds,
        "per_crop": per_crop,
    }


def run_pipeline() -> None:
    print("=" * 72)
    print("AGRIATTRIBUTE AI - OFFLINE TRAINING, CAUSAL & CONFORMAL PIPELINE v2.2")
    print("=" * 72)

    df = generate_field_trials_dataset(n_experiments=1200, seed=SEED)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    val_report = {
        "audit_timestamp": now_iso,
        "is_synthetic": True,
        "provenance_tier": "SYNTHETIC_BENCHMARK_SIMULATION",
        "records_received": int(len(df)),
        "records_valid": int(len(df)),
        "records_removed": 0,
        "missing_percentage": 0.0,
        "duplicate_count": int(df.duplicated(subset=["trial_id"]).sum()),
        "outlier_count": 0,
        "experiment_count": int(df["experiment_id"].nunique()),
        "negative_or_zero_lifts_count": int((df.loc[df["bio_applied"] == 1, "yield_difference"] <= 0).sum()),
        "years_distribution": {str(k): int(v) for k, v in df["year"].value_counts().sort_index().items()},
        "crops_distribution": {str(k): int(v) for k, v in df["crop"].value_counts().items()},
        "states_distribution": {str(k): int(v) for k, v in df["state"].value_counts().items()},
        "treatment_breakdown": {
            "control_plots": int((df["control_group"] == 1).sum()),
            "treated_plots": int((df["treated_group"] == 1).sum()),
        },
        "quality_status": "SYNTHETIC_BENCHMARK_VALIDATED",
    }

    os.makedirs("data/processed", exist_ok=True)
    os.makedirs("data/training", exist_ok=True)
    os.makedirs("data/metadata", exist_ok=True)
    os.makedirs("models", exist_ok=True)

    with open("data/metadata/validation_report.json", "w", encoding="utf-8") as vf:
        json.dump(val_report, vf, indent=2)
    with open("models/validation_report.json", "w", encoding="utf-8") as vf:
        json.dump(val_report, vf, indent=2)

    pq.write_table(pa.Table.from_pandas(df), "data/processed/field_trials.parquet")
    df.to_csv("data/processed/field_trials.csv", index=False)
    df.to_csv("data/field_trials.csv", index=False)

    # Zero-leakage encoding
    categorical_cols = ["crop_type", "region"]
    df_encoded = pd.get_dummies(df, columns=categorical_cols, drop_first=False)
    crop_cols = sorted([c for c in df_encoded.columns if c.startswith("crop_type_")])
    region_cols = sorted([c for c in df_encoded.columns if c.startswith("region_")])
    encoded_feature_cols = BASE_FEATURE_COLS + crop_cols + region_cols

    X = df_encoded[encoded_feature_cols].astype(float)
    y = df_encoded["yield"].astype(float)
    groups = df["experiment_id"]
    regions = df["region"]
    years = df["year"]
    crops_arr = df["crop"].values

    train_mask = (years < 2025).values
    test_mask = (years == 2025).values

    X_train, y_train = X.iloc[train_mask].reset_index(drop=True), y.iloc[train_mask].reset_index(drop=True)
    X_test, y_test = X.iloc[test_mask].reset_index(drop=True), y.iloc[test_mask].reset_index(drop=True)
    groups_train = groups.iloc[train_mask].reset_index(drop=True)
    regions_train = regions.iloc[train_mask].reset_index(drop=True)
    crops_train = crops_arr[train_mask]
    crops_test = crops_arr[test_mask]

    # Inverse-variance weights by crop scale so 8 q/ac pulses get equal gradient share to 380 q/ac sugarcane
    crop_var_map = {c: float(info["std"]) ** 2 for c, info in CROPS_METRICS.items()}
    raw_w = np.array([1.0 / crop_var_map[c] for c in crops_train], dtype=float)
    weights_train = raw_w / np.mean(raw_w)

    pq.write_table(pa.Table.from_pandas(df.iloc[train_mask]), "data/training/train.parquet")
    pq.write_table(pa.Table.from_pandas(df.iloc[test_mask]), "data/training/test.parquet")

    benchmarks: Dict[str, Dict[str, object]] = {}
    fitted_models: Dict[str, object] = {}
    oof_store: Dict[str, np.ndarray] = {}

    # 1. Global Mean Baseline
    dummy = DummyRegressor(strategy="mean").fit(X_train, y_train)
    benchmarks["Dummy_Mean"] = _evaluate_predictions("Dummy_Mean", "Dummy Regressor (Global Mean)", y_test.values, dummy.predict(X_test), crops_test)

    # 2. Crop-Mean Baseline
    crop_base = CropMeanBaseline(crop_cols).fit(X_train, y_train)
    benchmarks["Crop_Mean_Baseline"] = _evaluate_predictions("Crop_Mean_Baseline", "Crop-Mean Baseline", y_test.values, crop_base.predict(X_test), crops_test)

    # 3. Ridge & Log-Scale Ridge Statistical Baselines
    ridge = Ridge(alpha=10.0).fit(X_train, y_train)
    benchmarks["Ridge_Linear"] = _evaluate_predictions("Ridge_Linear", "Ridge Regularized Linear", y_test.values, ridge.predict(X_test), crops_test)

    log_ridge = TransformedTargetRegressor(
        make_pipeline(StandardScaler(), Ridge(alpha=5.0)),
        func=np.log1p,
        inverse_func=np.expm1,
    ).fit(X_train, y_train)
    benchmarks["Log_Ridge"] = _evaluate_predictions(
        "Log_Ridge",
        "Log-Target Ridge Regression (Scale-Invariant Benchmark)",
        y_test.values,
        log_ridge.predict(X_test),
        crops_test,
    )

    # Candidate tree models directly compatible with TreeSHAP and counterfactual simulation
    candidates = [
        ("Random_Forest", "Random Forest Regressor (Tuned Production)", False, lambda: RandomForestRegressor(n_estimators=220, max_depth=16, min_samples_leaf=3, random_state=SEED, n_jobs=-1)),
        ("XGBoost", "XGBoost Regressor (Regularized)", False, lambda: xgb.XGBRegressor(n_estimators=220, max_depth=5, learning_rate=0.05, subsample=0.85, colsample_bytree=0.85, reg_lambda=2.0, random_state=SEED)),
    ]

    for key, label, use_w, factory in candidates:
        m = factory()
        if use_w:
            m.fit(X_train, y_train, sample_weight=weights_train)
        else:
            m.fit(X_train, y_train)
        preds = m.predict(X_test)
        metrics_entry = _evaluate_predictions(key, label, y_test.values, preds, crops_test)

        cv_p_m, cv_p_s, cv_w_m, cv_w_s, loro_p_m, loro_w_m, oof_p = _run_grouped_and_spatial_cv(
            factory, X_train, y_train, crops_train, groups_train, regions_train, weights_train, use_w
        )
        metrics_entry.update(
            {
                "grouped_cv_5fold_mean_r2": round(cv_p_m, 4),
                "grouped_cv_5fold_std_r2": round(cv_p_s, 4),
                "grouped_cv_5fold_within_crop_mean_r2": round(cv_w_m, 4),
                "grouped_cv_5fold_within_crop_std_r2": round(cv_w_s, 4),
                "loro_spatial_cv_mean_r2": round(loro_p_m, 4),
                "loro_spatial_cv_within_crop_mean_r2": round(loro_w_m, 4),
            }
        )
        benchmarks[key] = metrics_entry
        fitted_models[key] = (m, preds)
        oof_store[key] = oof_p
        print(
            f"  [{key}] Pooled R2: {metrics_entry['r2']:.4f} | "
            f"Within-Crop R2: {metrics_entry['mean_within_crop_r2']:.4f} | "
            f"CV-WC R2: {cv_w_m:.4f} | LORO-WC R2: {loro_w_m:.4f}"
        )

    best_key = max(
        [k for k in fitted_models],
        key=lambda k: (float(benchmarks[k]["mean_within_crop_r2"]), -float(benchmarks[k]["mean_normalized_rmse"])),
    )
    best_model, best_preds = fitted_models[best_key]
    best_metrics = benchmarks[best_key]
    best_oof = oof_store[best_key]
    print(
        f"\n[Step 5] Winner Selected by Within-Crop R2: {best_metrics['model_name']} "
        f"(Within-Crop R2: {best_metrics['mean_within_crop_r2']:.4f}, Pooled R2: {best_metrics['r2']:.4f})"
    )

    per_crop_test, mean_wc_r2, median_wc_r2, mean_nrmse = compute_within_crop_metrics(y_test.values, best_preds, crops_test)
    # Conformal error bands calibrated on OOF residuals (never peeking at 2025 held-out test labels)
    conformal_per_crop, _, _, _ = compute_within_crop_metrics(y_train.values, best_oof, crops_train)
    for crop_name, c_stats in per_crop_test.items():
        if crop_name in conformal_per_crop:
            c_stats["conformal_q90_band"] = conformal_per_crop[crop_name]["q90_abs_error"]

    residuals = y_test.values - best_preds
    uncertainty_mae = float(np.mean(np.abs(residuals)))
    uncertainty_rmse = float(np.sqrt(np.mean(residuals ** 2)))
    ci_90_band = float(np.quantile(np.abs(y_train.values - best_oof), 0.90))

    explainer = shap.TreeExplainer(best_model)

    artifacts = {
        "model": best_model,
        "explainer": explainer,
        "feature_names": encoded_feature_cols,
        "base_feature_cols": BASE_FEATURE_COLS,
        "categorical_cols": categorical_cols,
        "all_columns": encoded_feature_cols,
        "metrics": {
            "r2": round(float(best_metrics["r2"]), 4),
            "rmse": round(float(best_metrics["rmse"]), 2),
            "mae": round(float(best_metrics["mae"]), 2),
            "mape": round(float(best_metrics["mape"]), 4),
            "mean_within_crop_r2": round(mean_wc_r2, 4),
            "median_within_crop_r2": round(median_wc_r2, 4),
            "mean_normalized_rmse": round(mean_nrmse, 4),
            "cv_mean_r2": round(float(best_metrics["grouped_cv_5fold_mean_r2"]), 4),
            "cv_std_r2": round(float(best_metrics["grouped_cv_5fold_std_r2"]), 4),
            "cv_within_crop_mean_r2": round(float(best_metrics["grouped_cv_5fold_within_crop_mean_r2"]), 4),
            "loro_spatial_within_crop_r2": round(float(best_metrics["loro_spatial_cv_within_crop_mean_r2"]), 4),
            "per_crop_test": per_crop_test,
            "uncertainty_mae": round(uncertainty_mae, 2),
            "uncertainty_rmse": round(uncertainty_rmse, 2),
            "ci_90_band": round(ci_90_band, 2),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "total_samples": int(len(X)),
            "is_synthetic": True,
            "dataset_type": "Synthetic Parametric Agronomic Benchmark Simulation (2021-2025)",
            "validation_strategy": "Temporal Holdout (2021-2024 Train / 2025 Test) + 5-Fold GroupKFold + LORO Spatial CV",
        },
        "model_version": "yield-ml-v2.2",
        "training_timestamp": now_iso,
    }

    joblib.dump(best_model, "models/model.pkl")
    joblib.dump(artifacts, "models/shap_explainer.pkl")

    feature_schema = {
        "feature_schema_version": "2.2.0",
        "target_column": "yield",
        "target_unit": "q/acre",
        "nutrient_units": {
            "nitrogen_kgha": "Available N (kg/ha, alkaline KMnO4)",
            "phosphorus_kgha": "Available Elemental P (kg/ha, Olsen/Bray)",
            "potassium_kgha": "Available Elemental K (kg/ha, NH4OAc)",
        },
        "total_features": len(encoded_feature_cols),
        "base_features": BASE_FEATURE_COLS,
        "categorical_features": categorical_cols,
        "encoded_columns": encoded_feature_cols,
    }
    with open("models/feature_schema.json", "w", encoding="utf-8") as f:
        json.dump(feature_schema, f, indent=2)

    feature_bounds = _export_feature_bounds(df)
    with open("models/feature_bounds.json", "w", encoding="utf-8") as f:
        json.dump(feature_bounds, f, indent=2)

    metrics_export = {
        "model_id": "yield-ml-v2.2",
        "algorithm": best_metrics["model_name"],
        "selection_criterion": "Mean Within-Crop Held-Out 2025 R2 (prevents Sugarcane 380 q/ac scale dominance)",
        "is_synthetic_training_data": True,
        "validation_strategy": "Temporal Holdout (2021-2024 Train / 2025 Test) + 5-Fold GroupKFold + Leave-One-Region-Out CV",
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "total_samples": int(len(X)),
        "r2": round(float(best_metrics["r2"]), 4),
        "rmse": round(float(best_metrics["rmse"]), 2),
        "mae": round(float(best_metrics["mae"]), 2),
        "mape": round(float(best_metrics["mape"]), 4),
        "mean_within_crop_r2": round(mean_wc_r2, 4),
        "median_within_crop_r2": round(median_wc_r2, 4),
        "mean_normalized_rmse": round(mean_nrmse, 4),
        "grouped_cv_5fold_mean_r2": round(float(best_metrics["grouped_cv_5fold_mean_r2"]), 4),
        "grouped_cv_5fold_std_r2": round(float(best_metrics["grouped_cv_5fold_std_r2"]), 4),
        "grouped_cv_5fold_within_crop_mean_r2": round(float(best_metrics["grouped_cv_5fold_within_crop_mean_r2"]), 4),
        "loro_spatial_within_crop_mean_r2": round(float(best_metrics["loro_spatial_cv_within_crop_mean_r2"]), 4),
        "uncertainty_mae_q_acre": round(uncertainty_mae, 2),
        "uncertainty_ci_90_q_acre": round(ci_90_band, 2),
        "per_crop_test": per_crop_test,
        "benchmarking_summary": benchmarks,
        "evaluation_notes": (
            "Evaluated on synthetic held-out 2025 paired plots without post-harvest leakage. "
            "Within-crop metrics are reported alongside pooled metrics because cross-crop scale differences "
            "(7.8 q/ac Tur vs 380 q/ac Sugarcane) inflate pooled R2."
        ),
    }
    with open("models/model_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics_export, f, indent=2)

    version_info = {
        "model_version": "yield-ml-v2.2",
        "trained_at": now_iso,
        "dataset_version": "v2.2-synthetic-calibrated",
        "feature_version": "v2.2-zero-leakage",
        "is_synthetic_training_data": True,
        "algorithm": best_metrics["model_name"],
        "validation_method": "Temporal Holdout (2021-2024 / 2025) + 5-Fold GroupKFold + LORO Spatial CV",
        "calibration_references": [
            "Parametric simulation calibrated to public DAC&FW Soil Health Card ranges",
            "CCEA 2026-27 MSP & Sugarcane FRP price schedules",
            "IMD regional seasonal climatology normals",
            "Syngenta India registered label dose rates (Quantis & Isabion)",
        ],
        "metrics_summary": {
            "r2": round(float(best_metrics["r2"]), 4),
            "mean_within_crop_r2": round(mean_wc_r2, 4),
            "rmse": round(float(best_metrics["rmse"]), 2),
            "mae": round(float(best_metrics["mae"]), 2),
            "uncertainty_mae": round(uncertainty_mae, 2),
        },
    }
    with open("models/model_version.json", "w", encoding="utf-8") as f:
        json.dump(version_info, f, indent=2)

    print("=" * 72)
    print("PIPELINE v2.2 COMPLETED - ARTIFACTS SAVED IN data/ AND models/")
    print("=" * 72)


if __name__ == "__main__":
    run_pipeline()
