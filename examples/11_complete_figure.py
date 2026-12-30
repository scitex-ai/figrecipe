#!/usr/bin/env python3
# stx-allow-file: STX-S001 (reason: this standalone core-package demo uses synthetic inputs and no session dependency)
"""Compose two synthetic plots and a pipeline diagram into a 180 mm figure."""

from pathlib import Path

import matplotlib
import numpy as np

import figrecipe as fr

CANVAS_MM = (180, 105)


def create_panel_a(output_dir: Path):
    """Record two synthetic event-related potential waveforms."""
    time = np.linspace(-0.2, 0.8, 250)
    control = -2 * np.exp(-((time - 0.1) ** 2) / 0.002) + 3 * np.exp(
        -((time - 0.35) ** 2) / 0.01
    )
    task = -3 * np.exp(-((time - 0.1) ** 2) / 0.002) + 5 * np.exp(
        -((time - 0.30) ** 2) / 0.008
    )
    control += np.random.default_rng(42).normal(0, 0.3, len(time))
    task += np.random.default_rng(43).normal(0, 0.3, len(time))

    fig, ax = fr.subplots(axes_width_mm=68, axes_height_mm=38, panel_labels=False)
    ax.plot(time, control, label="Control", id="erp_ctrl")
    ax.plot(time, task, label="Task", id="erp_task")
    ax.set_xyt("Time (s)", "Amplitude (µV)", "Simulated ERP waveforms")
    ax.set_xlim(-0.22, 0.82)
    ax.set_ylim(-4, 6.5)
    ax.set_xticks([0, 0.4, 0.8])
    ax.set_yticks([-3, 0, 3, 6])
    ax.legend(loc="upper right")

    path = output_dir / "panel_a.yaml"
    fr.save(fig, path)
    return path


def create_panel_b(output_dir: Path):
    """Record a bar chart with illustrative scores and error bars."""
    groups = ["Control", "Mild", "Moderate", "Severe"]
    scores = [85, 72, 58, 41]
    errors = [4, 5, 6, 7]

    fig, ax = fr.subplots(axes_width_mm=68, axes_height_mm=38, panel_labels=False)
    ax.bar(groups, scores, yerr=errors, id="comparison")
    ax.set_xyt("Group", "Score", "Illustrative group scores")
    ax.set_ylim(0, 100)

    path = output_dir / "panel_b.yaml"
    fr.save(fig, path)
    return path


def create_panel_c(output_dir: Path):
    """Record the example pipeline at the size used in the final figure."""
    pipeline = fr.Diagram(
        title="Example processing pipeline", width_mm=154, height_mm=25
    )
    stages = [
        ("raw", "Raw EEG", "muted"),
        ("clean", "Clean", "primary"),
        ("feature", "Features", "primary"),
        ("model", "Classify", "success"),
        ("result", "Results", "warning"),
    ]
    for index, (stage, label, emphasis) in enumerate(stages):
        pipeline.add_box(
            stage,
            label,
            emphasis=emphasis,
            x_mm=15 + 31 * index,
            y_mm=10,
            width_mm=25,
            height_mm=9,
            padding_mm=2,
        )
    for source, target in zip(stages, stages[1:]):
        pipeline.add_arrow(source[0], target[0])

    fig, ax = fr.subplots(panel_labels=False)
    ax.diagram(pipeline, id="pipeline")
    ax.set_xticks([])
    ax.set_yticks([])

    path = output_dir / "panel_c.yaml"
    fr.save(fig, path)
    return path


def main():
    """Export the assembled PDF, preview PNG, and replay recipe."""
    matplotlib.use("Agg")
    output = Path("11_complete_figure_out")
    output.mkdir(exist_ok=True)

    panel_a = create_panel_a(output)
    panel_b = create_panel_b(output)
    panel_c = create_panel_c(output)
    fig, _ = fr.compose(
        canvas_size_mm=CANVAS_MM,
        sources={
            panel_a: {"xy_mm": (15, 13), "size_mm": (68, 38)},
            panel_b: {"xy_mm": (102, 13), "size_mm": (68, 38)},
            panel_c: {"xy_mm": (13, 68), "size_mm": (154, 25)},
        },
        panel_labels=True,
    )
    fig.set_caption(
        "Synthetic example. (A) Simulated control and task waveforms. "
        "(B) Illustrative group scores and error bars. "
        "(C) Example steps in an EEG processing pipeline."
    )
    fr.save(fig, output / "complete_figure.pdf")
    fr.save(fig, output / "complete_figure.png", save_recipe=False)


if __name__ == "__main__":
    main()
