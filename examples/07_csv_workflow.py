#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# stx-allow-file: STX-S001 (reason: this standalone core-package demo uses synthetic inputs and no session dependency)
"""Plot synthetic signal data from CSV using a named-column spec and Python.

Run with `python examples/07_csv_workflow.py`. The output directory contains
the CSV, an editable plot spec, and two figures with replayable recipes.
"""

import json
import subprocess
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

import figrecipe as fr


def write_sample_data(output_dir):
    """Write a fixed synthetic input table."""
    rng = np.random.default_rng(42)
    time = np.linspace(0, 10, 50)
    fitted = np.sin(time) * np.exp(-time / 5)
    signal = fitted + rng.normal(0, 0.1, len(time))
    table = pd.DataFrame(
        {"time_sec": time, "measured_signal": signal, "fitted_curve": fitted}
    )
    csv_path = output_dir / "experiment_data.csv"
    table.to_csv(csv_path, index=False)
    return csv_path


def write_plot_spec(csv_path):
    """Write a spec with relative CSV paths and named columns."""
    spec = {
        "figure": {"width_mm": 80, "height_mm": 60, "style": "SCITEX"},
        "plots": [
            {
                "type": "scatter",
                "data_file": csv_path.name,
                "x": "time_sec",
                "y": "measured_signal",
                "color": "blue",
                "alpha": 0.6,
                "label": "Measured",
            },
            {
                "type": "line",
                "data_file": csv_path.name,
                "x": "time_sec",
                "y": "fitted_curve",
                "color": "red",
                "label": "Fitted",
            },
        ],
        "xlabel": "Time (s)",
        "ylabel": "Signal (mV)",
        "title": "Synthetic damped oscillation",
        "legend": True,
    }
    spec_path = csv_path.with_name("csv_workflow_spec.json")
    spec_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    return spec_path


def plot_with_python(csv_path):
    """Read the same CSV directly in Python and save a recipe."""
    table = pd.read_csv(csv_path)
    fig, ax = fr.subplots(axes_width_mm=80, axes_height_mm=60)
    ax.scatter(
        table["time_sec"],
        table["measured_signal"],
        color="blue",
        alpha=0.6,
        label="Measured",
    )
    ax.plot(table["time_sec"], table["fitted_curve"], color="red", label="Fitted")
    ax.set_xyt("Time (s)", "Signal (mV)", "Synthetic damped oscillation")
    ax.legend()
    fr.save(fig, csv_path.with_name("python_api_demo.png"))


def main():
    """Generate both versions using the installed FigRecipe package."""
    matplotlib.use("Agg")
    output = Path("07_csv_workflow_out")
    output.mkdir(exist_ok=True)
    csv_path = write_sample_data(output)
    spec_path = write_plot_spec(csv_path)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "figrecipe",
            "plot",
            spec_path.name,
            "--output",
            "csv_workflow_demo.png",
            "--save-recipe",
        ],
        cwd=output,
        check=True,
    )
    plot_with_python(csv_path)


if __name__ == "__main__":
    main()

# EOF
