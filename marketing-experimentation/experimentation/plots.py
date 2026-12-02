"""Write portfolio figures from the same tables used in the analysis."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter
import numpy as np

from .data import ARMS

NAVY = "#142d46"
MUTED = "#45617a"
GRID = "#dbe4ec"
TEAL = "#00776a"
BLUE = "#3065a0"
ORANGE = "#a75018"
PALETTE = {"ad": TEAL, "psa": BLUE}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10.5, "text.color": NAVY,
    "axes.labelcolor": NAVY, "axes.edgecolor": GRID, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "axes.axisbelow": True, "figure.dpi": 130,
})


def heading(fig, title, subtitle):
    fig.text(.08, .94, title, fontsize=19, weight="bold")
    fig.text(.08, .89, subtitle, fontsize=10, color=MUTED)


def save(fig, folder: Path, name: str):
    fig.savefig(folder / f"{name}.png", dpi=170, facecolor="white")
    plt.close(fig)


def errorbars(ax, x, y, lows, highs, colors):
    for estimate, position, low, high, color in zip(x, y, lows, highs, colors, strict=True):
        ax.errorbar(estimate, position, xerr=[[estimate - low], [high - estimate]],
                    color=color, marker="o", markersize=6.5, capsize=4, lw=2, zorder=3)


def exposure_plot(users, folder):
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.2, 4.4))
    heading(fig, "Impression patterns by recorded group",
            "Within-group distributions of campaign fields reported in the extract")
    fig.subplots_adjust(left=.08, right=.97, bottom=.18, top=.78, wspace=.29)
    impression_support = range(users["total_ads"].max() + 1)
    for arm in ARMS:
        subset = users.loc[users["group"].eq(arm)]
        counts = subset["total_ads"].value_counts().reindex(impression_support, fill_value=0)
        left.step(counts.index + 1, counts.cumsum() / counts.sum(), where="post",
                  label=arm.upper(), color=PALETTE[arm], lw=2)
        hours = subset["peak_hour"].value_counts(normalize=True).reindex(range(24), fill_value=0)
        right.plot(hours.index, hours, color=PALETTE[arm], lw=2, marker="o", ms=2.5,
                   label=arm.upper())
    left.set_xscale("log")
    exposure_ticks = [0, 1, 5, 20, 100, 500, 2000]
    left.set_xticks(np.array(exposure_ticks) + 1, [f"{value:,}" for value in exposure_ticks])
    left.minorticks_off()
    left.set(xlabel="Impression count (log-spaced axis)",
             ylabel="Share of users at or below count", ylim=(0, 1.02))
    left.yaxis.set_major_formatter(PercentFormatter(1))
    right.set(xlabel="Hour with the most impressions", ylabel="Share of group",
              xticks=[0, 4, 8, 12, 16, 20, 23], ylim=(0, None))
    right.yaxis.set_major_formatter(PercentFormatter(1))
    for ax in (left, right):
        ax.grid(axis="y", color=GRID)
    right.legend(frameon=False, loc="upper right")
    save(fig, folder, "exposure_patterns")


def primary_plot(arms, results, folder):
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.2, 4.3))
    heading(fig, "Purchase conversion by recorded group",
            "Group conversion rates and the absolute ad − PSA difference")
    fig.subplots_adjust(left=.11, right=.97, bottom=.20, top=.73, wspace=.46)
    y = [1, 0]
    rate = arms["conversion_rate"].to_numpy() * 100
    errorbars(left, rate, y, arms["wilson_low"] * 100, arms["wilson_high"] * 100, [TEAL, BLUE])
    left.set(yticks=y, yticklabels=["Ad", "PSA"], ylim=(-.5, 1.5),
             xlim=(0, max(3.15, 1.25 * max(rate))), xlabel="Conversion rate (%)",
             title="Group rates · 95% Wilson intervals")
    for estimate, up, position in zip(rate, arms["wilson_high"] * 100, y, strict=True):
        left.text(up + .07, position, f"{estimate:.2f}%", va="center", color=NAVY)
    rd = results["ad_minus_psa"] * 100
    analytic = np.array(results["newcombe_rd_ci"]) * 100
    bootstrap = np.array(results["bootstrap"]["percentile_rd_ci"]) * 100
    errorbars(right, [rd, rd], y, [analytic[0], bootstrap[0]], [analytic[1], bootstrap[1]],
              [TEAL, BLUE])
    right.axvline(0, color=MUTED, linestyle="--", lw=1)
    right.set(yticks=y, yticklabels=["Newcombe", "Bootstrap"], ylim=(-.5, 1.5),
              xlim=(min(-.05, min(analytic[0], bootstrap[0]) - .10),
                    max(.05, max(analytic[1], bootstrap[1]) + .10)),
              xlabel="Ad minus PSA (percentage points)",
              title=f"Difference {rd:+.3f} pp · 95% intervals")
    for ax in (left, right):
        ax.grid(axis="x", color=GRID)
    save(fig, folder, "primary_conversion")


def segment_plot(segments, folder):
    fig, ax = plt.subplots(figsize=(10.6, 6.7))
    heading(fig, "Conversion gaps by observed campaign behavior",
            "Approximate simultaneous 95% intervals across 11 contrasts (Bonferroni)")
    fig.subplots_adjust(left=.20, right=.94, bottom=.15, top=.82)
    y = np.arange(len(segments))[::-1].astype(float)
    is_weekday = segments["dimension"].eq("Peak weekday").to_numpy()
    y[is_weekday] += .7
    colors = np.where(is_weekday, BLUE, ORANGE)
    errorbars(ax, segments["ad_minus_psa"] * 100, y, segments["bonferroni_low"] * 100,
              segments["bonferroni_high"] * 100, colors)
    ax.axvline(0, color=MUTED, linestyle="--", lw=1)
    ax.grid(axis="x", color=GRID)
    labels = segments["segment"].where(is_weekday, segments["segment"] + " impressions")
    ax.set(yticks=y, yticklabels=labels, ylim=(min(y) - .6, max(y) + .6),
           xlabel="Ad minus PSA conversion (percentage points)")
    fig.text(.20, .044, "Campaign-derived segments are exploratory and can reflect selection after assignment.",
             color=MUTED, fontsize=9.5)
    save(fig, folder, "segment_contrasts")


def power_plot(curve, mde, folder):
    fig, ax = plt.subplots(figsize=(10.6, 4.8))
    heading(fig, "A larger PSA group improves sensitivity",
            "Prospective two-sided power at the observed PSA rate and total sample size")
    fig.subplots_adjust(left=.10, right=.96, bottom=.19, top=.80)
    for (label, group), color in zip(curve.groupby("design", sort=False), [BLUE, TEAL], strict=True):
        ax.plot(group["ad_minus_psa"] * 100, group["power"], color=color, lw=2.5, label=label)
        point = mde.loc[(mde["design"] == label) & (mde["target_power"] == .8)].iloc[0]
        x = point["positive_mde"] * 100
        ax.scatter(x, .8, s=38, color=color, zorder=4)
        ax.annotate(f"{x:.3f} pp", (x, .8), xytext=(8, -19), textcoords="offset points",
                    color=color, fontsize=9.5)
    ax.axhline(.8, color=MUTED, linestyle="--", lw=1)
    ax.set(xlim=(0, .65), ylim=(0, 1.03), xlabel="Assumed positive lift (percentage points)",
           ylabel="Probability of rejection", yticks=[0, .2, .4, .6, .8, 1])
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.1f}"))
    ax.grid(axis="y", color=GRID)
    ax.legend(frameon=False, loc="lower right")
    save(fig, folder, "power_and_mde")
