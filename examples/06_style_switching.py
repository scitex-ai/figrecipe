#!/usr/bin/env python3
# stx-allow-file: STX-S001 (reason: this standalone core-package demo uses synthetic inputs and no session dependency)
"""Save the same synthetic data with the SCITEX and MATPLOTLIB presets."""

from pathlib import Path

import matplotlib
import numpy as np

import figrecipe as fr


def main():
    """Write each preset at its own native size with a recipe."""
    matplotlib.use("Agg")
    output = Path("06_style_switching_out")
    output.mkdir(exist_ok=True)
    time = np.linspace(0, 4, 81)
    signal = 1 + 0.6 * np.sin(time * np.pi / 2)

    for preset in ("SCITEX", "MATPLOTLIB"):
        fr.load_style(preset)
        fig, ax = fr.subplots(panel_labels=False)
        ax.plot(time, signal, label="Signal")
        ax.scatter(time[::20], signal[::20], label="Sample")
        ax.set(
            xlim=(-0.15, 4.15), ylim=(0, 2.25), xlabel="Time (s)", ylabel="Amplitude"
        )
        ax.set_title(preset)
        ax.legend(loc="upper right")
        fr.save(fig, output / f"plot_{preset.lower()}.png")


if __name__ == "__main__":
    main()
