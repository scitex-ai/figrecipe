#!/usr/bin/env python3
# stx-allow-file: STX-S001 (reason: this standalone core-package demo uses synthetic inputs and no session dependency)
"""Label the parts of a figure drawn with the SCITEX preset."""

from pathlib import Path

import matplotlib
import numpy as np

import figrecipe as fr


def main():
    """Save an annotated synthetic signal and its replay recipe."""
    matplotlib.use("Agg")
    fr.load_style("SCITEX")
    fig, ax = fr.subplots(axes_width_mm=58, axes_height_mm=40, panel_labels=False)

    time = np.linspace(0, 4, 81)
    signal = 1 + 0.6 * np.sin(time * np.pi / 2)
    ax.plot(time, signal, label="Signal")
    ax.scatter(time[::20], signal[::20], label="Sample")
    ax.set(xlim=(-0.15, 4.15), ylim=(0, 2.25), xlabel="Time (s)", ylabel="Amplitude")
    ax.set_title("SCITEX figure anatomy")
    ax.legend(loc="upper right")

    ax.annotate(
        "Trace",
        (0.55, 1.46),
        xytext=(0.35, 1.92),
        arrowprops={"arrowstyle": "->"},
    )
    ax.annotate(
        "Marker",
        (3, 0.4),
        xytext=(2.65, 0.93),
        arrowprops={"arrowstyle": "->"},
    )
    fig.set_caption("Synthetic signal with callouts for the line and sampled markers.")

    output = Path("05_style_anatomy_out")
    output.mkdir(exist_ok=True)
    fr.save(fig, output / "scitex_anatomy.png")


if __name__ == "__main__":
    main()
