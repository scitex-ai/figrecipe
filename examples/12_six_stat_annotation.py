#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# stx-allow-file: STX-S001 (reason: this standalone gallery demo uses synthetic inputs)
"""Render six-field statistical annotations from synthetic data.

Install the figrecipe[scitex] extra for the standalone scitex-stats producer.
Each row is one independent simulated observation.
"""

from pathlib import Path

import matplotlib
import numpy as np

import figrecipe as fr


def main():
    """Save a synthetic annotation demo and its replay recipe."""
    try:
        import scitex_stats as stats
    except ModuleNotFoundError as error:
        if error.name != "scitex_stats":
            raise
        raise SystemExit(
            "Install the statistics extra: pip install 'figrecipe[scitex]'"
        ) from None

    matplotlib.use("Agg")
    rng = np.random.default_rng(42)
    output = Path("12_six_stat_annotation_out")
    output.mkdir(exist_ok=True)
    fig, axes = fr.subplots(
        1,
        3,
        axes_width_mm=44,
        axes_height_mm=43,
        space_w_mm=15,
        style={"imshow_show_axes": True},
        panel_labels=True,
    )

    # A: independent two-group comparison. The interval describes Cohen's d.
    control = rng.normal(2.1, 0.8, 30)
    treated = rng.normal(3.0, 0.9, 30)
    welch = stats.run_test("ttest_welch", data=treated, data2=control)
    result = fr.StatResult(
        p_value=welch["p_value"],
        method="Welch's t-test",
        statistic=welch["statistic"],
        statistic_name="t",
        dof=welch["df"],
        effect_size=welch["effect_size"],
        effect_name="d",
        ci=(welch["effect_size_ci_lower"], welch["effect_size_ci_upper"]),
        n=welch["n_x"] + welch["n_y"],
        n_unit="observations",
    )
    ax = axes[0]
    groups = (control, treated)
    ax.bar(
        [0, 1],
        [group.mean() for group in groups],
        yerr=[group.std(ddof=1) for group in groups],
        capsize=2.3,
        id="bars_a",
    )
    ax.set_xticks([0, 1], ["Control", "Treated"])
    ax.set_title("Synthetic two-group comparison")
    ax.set_ylabel("Simulated rate [Hz]")
    ax.set_ylim(0, 8.4)
    ax.set_yticks([0, 2.5, 5, 7.5])
    for position, group in enumerate(groups):
        ax.text(position, 0.5, rf"$n={len(group)}$", color="white", ha="center")
    ax.add_stat_annotation(0, 1, stat=result, y=4.6, sep=",\n", stars=True, id="stat_a")
    ax.set_caption("Bars show means and error bars show one sample standard deviation.")

    # B: each simulation draw provides one bivariate observation.
    intensity = rng.standard_normal(600)
    x = 12_000 + 4_000 * intensity
    y = 0.42 * intensity + rng.standard_normal(intensity.size)
    pearson = stats.run_test("pearson", data=x, data2=y)
    r = pearson["statistic"]
    df = pearson["df"]
    correlation = fr.StatResult(
        p_value=pearson["p_value"],
        method="Pearson correlation",
        statistic=r * np.sqrt(df / (1 - r**2)),
        statistic_name="t",
        dof=df,
        effect_size=pearson["effect_size"],
        effect_name="r",
        ci=(pearson["ci_lower"], pearson["ci_upper"]),
        n=pearson["n"],
        n_unit="paired observations",
    )
    ax = axes[1]
    ax.scatter(x, y, s=3, alpha=0.45, id="scatter_b")
    ax.set_title("Synthetic correlation")
    ax.set_xlabel("Simulated intensity [a.u.]")
    ax.set_ylabel("Simulated response [a.u.]")
    ax.set_ylim(-8.0, 4.0)
    ax.set_yticks([-8, -4, 0, 4])
    ticks = [0, 10_000, 20_000]
    ax.set_xticks(ticks, [f"{tick:,}" for tick in ticks])
    ax.text(0.04, 0.025, correlation.annotation(sep="\n"), transform=ax.transAxes)
    ax.set_caption("Each point is one independent simulated pair.")

    # C: a synthetic time-frequency map with physical axis scales.
    ax = axes[2]
    time = np.linspace(0, 1, 60)
    freq = np.linspace(4, 80, 40)
    power = np.exp(-((freq[:, None] - 40) ** 2) / 300) * np.exp(
        -((time[None, :] - 0.5) ** 2) / 0.05
    )
    image = ax.imshow(
        power,
        aspect="auto",
        origin="lower",
        extent=[time[0], time[-1], freq[0], freq[-1]],
        cmap="viridis",
        id="heatmap_c",
    )
    ax.set_xticks([0.0, 0.5, 1.0])
    ax.set_yticks([20, 40, 60, 80])
    ax.set_title("Synthetic heatmap")
    ax.set_xlabel("Time [s]")
    ax.set_ylabel("Frequency [Hz]")
    fig.colorbar(image, ax=ax, label="Relative power [a.u.]")
    ax.set_caption("A synthetic time-frequency map illustrates a labeled color scale.")

    fig.set_title_metadata("Synthetic data for a statistical annotation demo")
    fig.set_caption(fig.generate_caption())
    path = output / "synthetic_six_stat_annotation.png"
    fr.save(fig, path)
    print(f"Saved {path} and its YAML replay recipe.")


if __name__ == "__main__":
    main()
