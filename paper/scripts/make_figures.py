"""Figures for the paper, drawn from paper/results/ (run paper_analysis first).

    python -m paper.scripts.make_figures

Writes paper/figures/fig1..fig5 (PNG at 300 dpi and PDF).
Palette: categorical order blue, orange, aqua, yellow; sequential blue (second
sequential context orange); diverging blue <-> red around a neutral gray.
"""
import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402
from matplotlib.patches import PathPatch  # noqa: E402
from matplotlib.path import Path  # noqa: E402

from src.features import division_of  # noqa: E402

RES, FIG = "paper/results", "paper/figures"
TRAIN_END = 2021
SEASONS = ["Aus", "Aman", "Boro"]
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600"]
SEASON_COLOR = dict(zip(SEASONS, CAT))
INK, MUTED, GRID = "#1f1f1f", "#5c5c5c", "#e3e3e3"
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
ORANGE_RAMP = ["#fde4d6", "#f9b994", "#f68f5c", "#f47230", "#c85a22", "#8f3e14"]
DIVERGING = LinearSegmentedColormap.from_list(
    "bluered", ["#0e3d7e", "#257de0", "#9dc8f7", "#efefef", "#f6a3a3", "#ec4647", "#8e1f20"])

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9, "axes.edgecolor": MUTED,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "savefig.dpi": 300, "savefig.bbox": "tight",
})


def save(fig, name):
    os.makedirs(FIG, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(f"{FIG}/{name}.{ext}")
    plt.close(fig)


def panel_label(ax, letter):
    ax.text(-0.02, 1.02, f"({letter})", transform=ax.transAxes, fontweight="bold", ha="right", va="bottom")


# ----------------------------------------------------------------- map helpers

def load_shapes():
    with open("public/data/district_shapes.json") as f:
        d = json.load(f)
    paths = {}
    for name, svg in d["districts"].items():
        verts, codes = [], []
        for cmd, nums in re.findall(r"([MLZ])([^MLZ]*)", svg):
            if cmd == "Z":
                if verts:
                    verts.append(verts[-1]); codes.append(Path.CLOSEPOLY)
                continue
            xy = [float(v) for v in re.findall(r"-?\d+\.?\d*", nums)]
            for i in range(0, len(xy), 2):
                verts.append((xy[i], -xy[i + 1]))
                codes.append(Path.MOVETO if (cmd == "M" and i == 0) else Path.LINETO)
        paths[name] = Path(verts, codes)
    return paths, d["attribution"]


def draw_map(ax, paths, values, cmap, norm, edge="#ffffff"):
    for name, p in paths.items():
        v = values.get(name, np.nan)
        face = "#d9d9d9" if np.isnan(v) else cmap(norm(v))
        ax.add_patch(PathPatch(p, facecolor=face, edgecolor=edge, lw=0.35))
    allv = np.vstack([p.vertices for p in paths.values()])
    ax.set_xlim(allv[:, 0].min() - 5, allv[:, 0].max() + 5)
    ax.set_ylim(allv[:, 1].min() - 5, allv[:, 1].max() + 5)
    ax.set_aspect("equal")
    ax.axis("off")


def division_outlines(ax, paths):
    """Thicker outline per division: draw each district edge in division color-free ink, then
    overlay the union outline by drawing district edges only where the neighbour differs is
    costly; instead label division centroids."""
    cents = {}
    for name, p in paths.items():
        div = division_of(name)
        cents.setdefault(div, []).append(p.vertices.mean(0))
    for div, pts in cents.items():
        x, y = np.mean(pts, 0)
        ax.text(x, y, div, ha="center", va="center", fontsize=7, color=INK, alpha=0.85,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.7))


# ----------------------------------------------------------------- figures

def fig1_study_area(paths, attribution):
    raw = pd.read_csv("data/raw/bbs_crop_yield.csv")
    tr = raw[raw["year"].between(2011, TRAIN_END)]  # years with all three seasons
    tot = tr.groupby(["district", "year"])["area_ha"].sum().groupby("district").mean() / 1000
    boro = tr[tr["season"] == "Boro"].groupby(["district", "year"])["area_ha"].sum().groupby("district").mean() / 1000
    share = (boro / tot * 100)

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 4.6))
    bounds = [0, 50, 100, 150, 200, 250, 300, 400]
    cmap = LinearSegmentedColormap.from_list("b", BLUE_RAMP)
    norm = BoundaryNorm(bounds, cmap.N)
    draw_map(axes[0], paths, tot.to_dict(), cmap, norm)
    division_outlines(axes[0], paths)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=axes[0], orientation="horizontal",
                      fraction=0.05, pad=0.02, aspect=30)
    cb.set_label("Rice area, all seasons (thousand ha, mean 2011–2021)")
    cb.outline.set_visible(False)
    panel_label(axes[0], "a")

    b2 = [0, 20, 35, 50, 65, 80, 100]
    cmap2 = LinearSegmentedColormap.from_list("o", ORANGE_RAMP)
    norm2 = BoundaryNorm(b2, cmap2.N)
    draw_map(axes[1], paths, share.to_dict(), cmap2, norm2)
    cb2 = fig.colorbar(plt.cm.ScalarMappable(norm=norm2, cmap=cmap2), ax=axes[1], orientation="horizontal",
                       fraction=0.05, pad=0.02, aspect=30)
    cb2.set_label("Boro share of rice area (%)")
    cb2.outline.set_visible(False)
    panel_label(axes[1], "b")
    fig.text(0.5, 0.0, attribution, ha="center", fontsize=6.5, color=MUTED)
    save(fig, "fig1_study_area")


def fig2_national_yield():
    raw = pd.read_csv("data/raw/bbs_crop_yield.csv")
    nat = (raw.groupby(["season", "year"])[["production_mt", "area_ha"]].sum()
           .assign(y=lambda d: d["production_mt"] / d["area_ha"]).reset_index())
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    ax.axvspan(TRAIN_END + 0.5, 2025.5, color="#f2f2f2", zorder=0, lw=0)
    for s in SEASONS:
        g = nat[nat["season"] == s]
        ax.plot(g["year"], g["y"], marker="o", ms=4, lw=2, color=SEASON_COLOR[s])
        nudge = {"Aus": -0.08, "Aman": 0.08, "Boro": 0.0}[s]
        ax.text(g["year"].iloc[-1] + 0.25, g["y"].iloc[-1] + nudge, s, color=INK, va="center", fontsize=9)
    ax.text(2023.5, 1.95, "Test period", ha="center", color=MUTED, fontsize=8)
    ax.text(2015.5, 1.95, "Training period", ha="center", color=MUTED, fontsize=8)
    ax.set_ylim(1.85, 4.55)
    ax.set_xlim(2009.5, 2026.4)
    ax.set_xticks(range(2010, 2026, 2))
    ax.set_xlabel("Harvest year")
    ax.set_ylabel("National yield (t/ha)")
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    save(fig, "fig2_national_yield")


def fig3_skill(r):
    preds = [("trend", "Trend only"), ("persistence", "Persistence"), ("persistence_drift", "Persistence + drift"),
             ("blend_0.75", "Blend (selected)"), ("selected_plus_weather_w_chosen", "Blend + weather")]
    groups = ["All"] + SEASONS
    rm = {}
    for col, _ in preds:
        for g in groups:
            d = r if g == "All" else r[r["season"] == g]
            rm[(col, g)] = float(np.sqrt(((d["yield_mtha"] - d[col]) ** 2).mean()))
    fig, ax = plt.subplots(figsize=(6.8, 3.5))
    w, gap = 0.155, 0.01
    x = np.arange(len(groups))
    palette = CAT + ["#ee7fac"]
    for i, (col, label) in enumerate(preds):
        vals = [rm[(col, g)] for g in groups]
        pos = x + (i - 2) * (w + gap)
        ax.bar(pos, vals, width=w, color=palette[i], label=label, zorder=2)
        if col in ("blend_0.75", "selected_plus_weather_w_chosen"):
            for p_, v in zip(pos, vals):
                ax.text(p_, v + 0.006, f"{v:.3f}", ha="center", va="bottom", fontsize=6, color=INK, rotation=90)
    ax.set_xticks(x, ["All seasons", "Aus", "Aman", "Boro"])
    ax.set_ylabel("Test RMSE, 2022–2025 (t/ha)")
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_ylim(0, max(rm.values()) * 1.15)
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.13), fontsize=7.2, handlelength=1.1,
              columnspacing=0.8)
    save(fig, "fig3_skill_by_season")
    return rm


def fig4_obs_pred(t, col="blend_0.75"):
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.7), sharex=False, sharey=False)
    for ax, s, letter in zip(axes, SEASONS, "abc"):
        d = t[t["season"] == s]
        lo = min(d["yield_mtha"].min(), d[col].min()) - 0.1
        hi = max(d["yield_mtha"].max(), d[col].max()) + 0.1
        ax.plot([lo, hi], [lo, hi], color=MUTED, lw=0.8, ls="--", zorder=1)
        ax.scatter(d[col], d["yield_mtha"], s=12, color=SEASON_COLOR[s], edgecolor="white",
                   linewidth=0.4, alpha=0.85, zorder=2)
        err = d["yield_mtha"] - d[col]
        r2 = 1 - (err ** 2).sum() / ((d["yield_mtha"] - d["yield_mtha"].mean()) ** 2).sum()
        ax.text(0.04, 0.96, f"{s}\nR² = {r2 * 100:.2f}%\nRMSE = {np.sqrt((err ** 2).mean()):.3f}\nn = {len(d)}",
                transform=ax.transAxes, va="top", fontsize=7.5)
        ax.set_xlim(lo, hi); ax.set_ylim(lo, hi); ax.set_aspect("equal")
        ax.set_xlabel("Predicted (t/ha)")
        if letter == "a":
            ax.set_ylabel("Observed (t/ha)")
        panel_label(ax, letter)
    fig.tight_layout()
    save(fig, "fig4_observed_vs_predicted")


def fig5_weather_test(t_old, r, drift):
    """(a) On the original persistence base: test RMSE against the weight for the original
    weather term, for the season drift alone, and for the part of the weather term that
    varies within a season-year. (b) Change in RMSE from adding the de-meaned weather term
    (full weight) to the selected base, per season-year."""
    t = t_old.copy()
    eff = (t["model"] - t["base"]) / 0.25
    within = eff - eff.groupby([t["season"], t["year"]]).transform("mean")
    dr = t["season"].map(drift)
    ws = np.linspace(0, 1, 21)
    rm = lambda p: float(np.sqrt(((t["yield_mtha"] - p) ** 2).mean()))
    curves = {"Original weather term": [rm(t["base"] + w * eff) for w in ws],
              "Season drift only (no weather)": [rm(t["base"] + w * dr) for w in ws],
              "Weather term, within-season-year part": [rm(t["base"] + w * within) for w in ws]}
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(7.0, 3.3), gridspec_kw={"width_ratios": [1.1, 1]})
    for (name, ys), c in zip(curves.items(), [CAT[0], CAT[1], CAT[2]]):
        ax.plot(ws, ys, color=c, lw=2)
        ax.text(1.02, ys[-1], name.replace(", ", ",\n"), color=INK, fontsize=6.8, va="center")
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("Weight on the added term")
    ax.set_ylabel("Test RMSE on persistence base (t/ha)")
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    panel_label(ax, "a")

    cells = []
    for (s_, y), d in r.groupby(["season", "year"]):
        b = np.sqrt(((d["yield_mtha"] - d["blend_0.75"]) ** 2).mean())
        wv = np.sqrt(((d["yield_mtha"] - d["blend_0.75"] - d["weather_effect"]) ** 2).mean())
        cells.append((f"{s_} {y}", (wv / b - 1) * 100))
    labels, vals = zip(*cells)
    yp = np.arange(len(vals))[::-1]
    ax2.barh(yp, vals, color=["#257de0" if v < 0 else "#ec4647" for v in vals], height=0.7, zorder=2)
    ax2.axvline(0, color=INK, lw=0.8)
    ax2.set_yticks(yp, labels, fontsize=7.5)
    ax2.tick_params(axis="y", length=0)
    ax2.spines["left"].set_visible(False)
    ax2.xaxis.grid(True, color=GRID, lw=0.6)
    ax2.set_axisbelow(True)
    ax2.set_xlabel("Change in RMSE from weather (%)\nblue = weather helps")
    lim = max(abs(v) for v in vals) * 1.25
    ax2.set_xlim(-lim, lim)
    panel_label(ax2, "b")
    fig.tight_layout(w_pad=6)
    save(fig, "fig5_weather_test")


def main():
    t = pd.read_csv(f"{RES}/test_predictions.csv")
    r = pd.read_csv(f"{RES}/revision/test_predictions_revision.csv")
    with open(f"{RES}/revision/revision_numbers.json") as f:
        drift = json.load(f)["drift_by_season"]
    paths, attribution = load_shapes()
    fig1_study_area(paths, attribution)
    fig2_national_yield()
    rm = fig3_skill(r)
    fig4_obs_pred(r)
    fig5_weather_test(t, r, drift)
    pd.Series({f"{k[0]}|{k[1]}": round(v, 4) for k, v in rm.items()}).to_csv(
        f"{RES}/revision/rmse_by_predictor_season.csv", header=["rmse"])
    print("Wrote figures to", FIG)


if __name__ == "__main__":
    main()
