"""Animate why AgriAttribute selects models on within-crop R2, not pooled R2.

Uses the repository's own data and model, nothing new:
  data/field_trials.csv  (synthetic benchmark plots; 2021-2024 train, 2025 held out, as in the pipeline)
  models/model.pkl       (the shipped yield-ml-v2.2 Random Forest, features from models/feature_schema.json)
The crop-mean baseline is the pipeline's CropMeanBaseline: each 2025 plot gets its crop's 2021-2024 mean.

Run from the repository root:
    python tools/within_crop_gif.py --check   # recompute the scores and match them to models/model_metrics.json
    python tools/within_crop_gif.py           # also writes docs/assets/within_crop_r2.gif
"""
import argparse
import json
import os

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))


def load():
    df = pd.read_csv(os.path.join(ROOT, "data", "field_trials.csv"))
    cols = json.load(open(os.path.join(ROOT, "models", "feature_schema.json"), encoding="utf-8"))["encoded_columns"]
    enc = pd.get_dummies(df, columns=["crop_type", "region"], drop_first=False)
    for c in cols:
        if c not in enc:
            enc[c] = 0
    test = (df["year"] == 2025).values
    y = df["yield"].values[test]
    crops = df["crop"].values[test]
    base = df.loc[test, "crop"].map(df[df["year"] < 2025].groupby("crop")["yield"].mean()).values
    rf = joblib.load(os.path.join(ROOT, "models", "model.pkl")).predict(enc.loc[test, cols].astype(float))
    return y, crops, base, rf


def scores(y, p, crops):
    per = {c: r2_score(y[crops == c], p[crops == c]) for c in np.unique(crops)}
    return r2_score(y, p), float(np.mean(list(per.values()))), per


def check(y, crops, base, rf):
    bp, bw, _ = scores(y, base, crops)
    rp, rw, per = scores(y, rf, crops)
    m = json.load(open(os.path.join(ROOT, "models", "model_metrics.json"), encoding="utf-8"))
    assert round(rw, 4) == m["mean_within_crop_r2"], (rw, m["mean_within_crop_r2"])
    assert bp > 0.99 and bw < 0, (bp, bw)           # the illusion: near-perfect pooled, no skill inside a crop
    return {"baseline": (round(bp, 4), round(bw, 4)), "random_forest": (round(rp, 4), round(rw, 4))}


def make_gif(y, crops, base, rf, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    bp, bw, bper = scores(y, base, crops)
    rp, rw, rper = scores(y, rf, crops)
    focus = min(rper, key=lambda c: abs(rper[c] - rw))       # the crop closest to the average
    names = sorted(np.unique(crops), key=lambda c: np.mean(y[crops == c]))
    cmap = plt.get_cmap("viridis")
    colour = {c: cmap(i / (len(names) - 1)) for i, c in enumerate(names)}
    cols = np.array([colour[c] for c in crops])
    infocus = crops == focus
    full = (np.log10(y.min() * 0.7), np.log10(y.max() * 1.4))
    fy = y[infocus]
    pad = (fy.max() - fy.min()) * 0.25
    zoom = (np.log10(fy.min() - pad), np.log10(fy.max() + pad))

    # (frames, zoom 0 -> 1, model mix 0 baseline -> 1 forest, caption)
    plan = [(14, 0, 0, "Predict each crop's average yield: the points hug the diagonal."),
            (20, "in", 0, f"Now look inside one crop: {focus}."),
            (14, 1, 0, "Inside the crop the baseline predicts one number for every field."),
            (20, 1, "in", "The shipped Random Forest uses soil, weather and treatment."),
            (14, 1, 1, "Its predictions now follow the real field-to-field differences."),
            (20, "out", 1, "Back to all crops."),
            (16, 0, 1, "Pooled R² barely moved; within-crop R² is what changed.")]
    seq = []
    for n, z, mx, cap in plan:
        for i in range(n):
            t = (i + 1) / n
            t = 3 * t * t - 2 * t * t * t
            zz = t if z == "in" else (1 - t if z == "out" else z)
            mm = t if mx == "in" else mx
            seq.append((zz, mm, cap))

    plt.style.use("dark_background")
    fig = plt.figure(figsize=(9.6, 4.8), dpi=80)
    ax = fig.add_axes([0.08, 0.13, 0.48, 0.72])
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("actual yield 2025 (q/acre)", fontsize=8); ax.set_ylabel("predicted (q/acre)", fontsize=8)
    ax.tick_params(labelsize=7)
    from matplotlib.ticker import FuncFormatter, LogLocator, MultipleLocator, NullFormatter
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(LogLocator(base=10, subs=(1.0, 1.5, 2.0, 3.0, 5.0, 7.0)))
        axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        axis.set_minor_formatter(NullFormatter())
    diag, = ax.plot([1, 1000], [1, 1000], color="#94a3b8", lw=0.8, ls="--")
    sc = ax.scatter(y, base, s=9, c=cols, lw=0)
    title = fig.text(0.08, 0.92, "", fontsize=11, color="white")
    side = fig.add_axes([0.62, 0.13, 0.36, 0.72]); side.axis("off"); side.set_xlim(0, 1); side.set_ylim(0, 1)
    side.text(0, 0.95, "held-out 2025 plots", fontsize=9, color="#94a3b8")
    rows = {}
    for k, (lab, yy) in enumerate([("Crop-mean baseline", 0.78), ("Random Forest (shipped)", 0.46)]):
        side.text(0, yy, lab, fontsize=10, color="white", fontweight="bold")
        rows[k] = [side.text(0, yy - 0.08, "", fontsize=9, color="#cbd5e1"),
                   side.text(0, yy - 0.16, "", fontsize=9, color="#cbd5e1")]
    marker = side.text(-0.06, 0.78, "▶", fontsize=10, color="#facc15")
    fig.text(0.08, 0.02, "Data: the repo's synthetic benchmark (data/field_trials.csv). Model: models/model.pkl. "
             "Split as in the pipeline: 2021-24 train, 2025 test.", fontsize=7, color="#94a3b8")
    for k, (p, w, per) in enumerate([(bp, bw, bper), (rp, rw, rper)]):
        rows[k][0].set_text(f"pooled R² {p:.3f}   ·   mean within-crop R² {w:+.3f}")
        rows[k][1].set_text(f"{focus} alone: R² {per[focus]:+.3f}")

    def frame(i):
        zz, mm, cap = seq[i]
        lo = full[0] + (zoom[0] - full[0]) * zz
        hi = full[1] + (zoom[1] - full[1]) * zz
        ax.set_xlim(10 ** lo, 10 ** hi); ax.set_ylim(10 ** lo, 10 ** hi)
        for axis in (ax.xaxis, ax.yaxis):               # whole-number ticks once zoomed into one crop
            axis.set_major_locator(MultipleLocator(1) if hi - lo < 0.4 else
                                   LogLocator(base=10, subs=(1.0, 1.5, 2.0, 3.0, 5.0, 7.0)))
        p = base * (1 - mm) + rf * mm
        sc.set_offsets(np.c_[y, p])
        alpha = np.where(infocus, 1.0, 1.0 - 0.85 * zz)
        c = cols.copy(); c[:, 3] = alpha
        sc.set_facecolors(c)
        sc.set_sizes(np.where(infocus, 9 + 16 * zz, 9))
        title.set_text(cap)
        marker.set_y(0.78 if mm < 0.5 else 0.46)
        return []

    anim = FuncAnimation(fig, frame, frames=len(seq), blit=False)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    anim.save(out, writer=PillowWriter(fps=10))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    data = load()
    print(check(*data))
    if not a.check:
        out = os.path.join(ROOT, "docs", "assets", "within_crop_r2.gif")
        make_gif(*data, out)
        print("wrote", out)
