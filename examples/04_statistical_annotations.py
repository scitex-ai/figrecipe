#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# stx-allow-file: STX-S001 (reason: this standalone core-package demo uses synthetic inputs and no session dependency)
"""Demonstrate three significance-bracket styles with synthetic values.

The bars and p-values are display fixtures. For reporting computed statistics,
see `12_six_stat_annotation.py` and `figrecipe.StatResult`.
"""

from pathlib import Path

import matplotlib
import numpy as np

import figrecipe as fr


def main():
    """Demonstrate statistical annotations and captions."""
    matplotlib.use("Agg")
    output = Path("04_statistical_annotations_out")
    output.mkdir(exist_ok=True)

    fig, axes = fr.subplots(
        1, 3, axes_width_mm=44, axes_height_mm=41, space_w_mm=12, panel_labels=True
    )
    for ax in axes:
        ax.set_ylim(0, 7.5)

    # === Panel A: Basic statistical annotation ===
    ax = axes[0]
    groups = ["Control", "Group 1", "Group 2"]
    means = [2.1, 3.5, 4.2]
    stds = [0.8, 1.0, 0.9]
    x = np.arange(len(groups))

    # Plot bars (SCITEX: cap=0.8mm, line=0.12mm)
    ax.bar(
        x,
        means,
        yerr=stds,
        capsize=0.8 * 72 / 25.4,  # 0.8mm cap
        error_kw={"elinewidth": 0.12 * 72 / 25.4, "capthick": 0.12 * 72 / 25.4},
        id="bars_a",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(groups)
    ax.set_ylabel("Response")
    ax.set_title("Stars only")

    # Add statistical annotation brackets
    ax.add_stat_annotation(0, 1, y=5.0, p_value=0.032, style="stars", id="stat_0_1")
    ax.add_stat_annotation(1, 2, y=5.8, p_value=0.008, style="stars", id="stat_1_2")
    ax.add_stat_annotation(0, 2, y=6.6, p_value=0.001, style="stars", id="stat_0_2")

    ax.set_caption("(A) Stars only.")

    # === Panel B: P-value style annotation ===
    ax = axes[1]
    means = [3.2, 4.1, 3.8]
    stds = [0.7, 0.9, 0.8]

    ax.bar(
        x,
        means,
        yerr=stds,
        capsize=0.8 * 72 / 25.4,
        error_kw={"elinewidth": 0.12 * 72 / 25.4, "capthick": 0.12 * 72 / 25.4},
        id="bars_b",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(groups)
    ax.set_ylabel("Score")
    ax.set_title("P-values")

    # P-value style annotations
    ax.add_stat_annotation(0, 1, y=5.5, p_value=0.023, style="p_value", id="pval_0_1")
    ax.add_stat_annotation(0, 2, y=6.3, p_value=0.156, style="p_value", id="pval_0_2")
    ax.set_caption("(B) P-values.")

    # === Panel C: Both stars and p-values ===
    ax = axes[2]
    means = [1.8, 2.9, 4.5]
    stds = [0.6, 0.8, 1.1]

    ax.bar(
        x,
        means,
        yerr=stds,
        capsize=0.8 * 72 / 25.4,
        error_kw={"elinewidth": 0.12 * 72 / 25.4, "capthick": 0.12 * 72 / 25.4},
        id="bars_c",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(groups)
    ax.set_ylabel("Level")
    ax.set_title("Stars + p-values")

    # Combined style
    ax.add_stat_annotation(0, 2, y=6.2, p_value=0.0003, style="both", id="both_0_2")
    ax.set_caption("(C) Stars and p-values.")

    fig.set_title_metadata("Synthetic examples of statistical annotation styles")
    fig.set_caption(fig.generate_caption())
    fr.save(fig, output / "stat_annotations.png")
    print(
        f"{fig.caption}\n"
        "The caption is stored in the YAML recipe. Bars and p-values are illustrative."
    )


if __name__ == "__main__":
    main()
