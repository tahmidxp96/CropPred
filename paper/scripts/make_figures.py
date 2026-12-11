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


def fig3_skill(t):
    preds = [("district_season_average", "District-season average"), ("trend_only", "Trend only"),
             ("last_year", "Last year's yield"), ("model", "Persistence + weather")]
    groups = ["All"] + SEASONS
    rmse = {}
    for col, _ in preds:
        for g in groups:
            d = t if g == "All" else t[t["season"] == g]
            d = d[d["last_year"].notna()] if col == "last_year" else d
            rmse[(col, g)] = float(np.sqrt(((d["yield_mtha"] - d[col]) ** 2).mean()))
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    w, gap = 0.19, 0.012
    x = np.arange(len(groups))
    for i, (col, label) in enumerate(preds):
        vals = [rmse[(col, g)] for g in groups]
        pos = x + (i - 1.5) * (w + gap)
        ax.bar(pos, vals, width=w, color=CAT[i], label=label, zorder=2)
        if col in ("last_year", "model"):
            for p, v in zip(pos, vals):
                ax.text(p, v + 0.006, f"{v:.3f}", ha="center", va="bottom", fontsize=6.3, color=INK, rotation=90)
    ax.set_xticks(x, ["All seasons", "Aus", "Aman", "Boro"])
    ax.set_ylabel("Test RMSE, 2022–2025 (t/ha)")
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_ylim(0, max(rmse.values()) * 1.12)
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.13), fontsize=7.8, handlelength=1.2,
              columnspacing=1.0)
    save(fig, "fig3_skill_by_season")
    return rmse


def fig4_obs_pred(t):
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.7), sharex=False, sharey=False)
    for ax, s, letter in zip(axes, SEASONS, "abc"):
        d = t[t["season"] == s]
        lo = min(d["yield_mtha"].min(), d["model"].min()) - 0.1
        hi = max(d["yield_mtha"].max(), d["model"].max()) + 0.1
        ax.plot([lo, hi], [lo, hi], color=MUTED, lw=0.8, ls="--", zorder=1)
        ax.scatter(d["model"], d["yield_mtha"], s=12, color=SEASON_COLOR[s], edgecolor="white",
                   linewidth=0.4, alpha=0.85, zorder=2)
        err = d["yield_mtha"] - d["model"]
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


def fig5_weather_gain(t, paths):
    per = t.groupby("district")[["se_base", "se_model"]].mean()
    pct = ((per["se_model"] / per["se_base"] - 1) * 100).to_dict()
    fig = plt.figure(figsize=(7.0, 4.4))
    ax_map = fig.add_axes([0.0, 0.08, 0.46, 0.88])
    ax_bar = fig.add_axes([0.58, 0.14, 0.40, 0.78])
    lim = 16
    norm = TwoSlopeNorm(vmin=-lim, vcenter=0, vmax=lim)
    draw_map(ax_map, paths, pct, DIVERGING, norm, edge="#9a9a9a")
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=DIVERGING), ax=ax_map, orientation="horizontal",
                      fraction=0.045, pad=0.01, aspect=28)
    cb.set_label("Change in district test MSE from weather (%)\nblue = weather lowers the error")
    cb.outline.set_visible(False)
    panel_label(ax_map, "a")

    rows = []
    for s in SEASONS:
        d = t[t["season"] == s]
        rows.append((s, d))
    for y in sorted(t["year"].unique()):
        d = t[t["year"] == y]
        rows.append((f"{y}" + (" (Boro)" if y == 2025 else ""), d))
    rows.append(("All", t))
    labels = [r[0] for r in rows]
    vals = [(np.sqrt(d["se_model"].mean()) / np.sqrt(d["se_base"].mean()) - 1) * 100 for _, d in rows]
    ypos = np.arange(len(rows))[::-1].astype(float)
    ypos[:3] += 1.0  # gap between season and year blocks
    ypos[-1] -= 1.0
    colors = ["#257de0" if v < 0 else "#ec4647" for v in vals]
    ax_bar.barh(ypos, vals, height=0.7, color=colors, zorder=2)
    for yp, v in zip(ypos, vals):
        ax_bar.text(v - 0.12, yp, f"{v:.1f}%", va="center", ha="right", fontsize=7.5, color=INK)
    ax_bar.set_yticks(ypos, labels)
    ax_bar.axvline(0, color=INK, lw=0.8)
    ax_bar.set_xlim(min(vals) * 1.45, 0.4)
    ax_bar.xaxis.grid(True, color=GRID, lw=0.6)
    ax_bar.set_axisbelow(True)
    ax_bar.set_xlabel("Change in test RMSE from weather (%)")
    ax_bar.tick_params(axis="y", length=0)
    ax_bar.spines["left"].set_visible(False)
    ax_bar.text(min(vals) * 1.43, ypos[0] + 0.75, "By season", fontsize=7.5, color=MUTED)
    ax_bar.text(min(vals) * 1.43, ypos[3] + 0.75, "By test year", fontsize=7.5, color=MUTED)
    panel_label(ax_bar, "b")
    save(fig, "fig5_weather_gain")


def main():
    t = pd.read_csv(f"{RES}/test_predictions.csv")
    paths, attribution = load_shapes()
    fig1_study_area(paths, attribution)
    fig2_national_yield()
    rmse = fig3_skill(t)
    fig4_obs_pred(t)
    fig5_weather_gain(t, paths)
    pd.Series({f"{k[0]}|{k[1]}": round(v, 4) for k, v in rmse.items()}).to_csv(f"{RES}/rmse_by_predictor_season.csv",
                                                                               header=["rmse"])
    print("Wrote figures to", FIG)


if __name__ == "__main__":
    main()
