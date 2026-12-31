#!/usr/bin/env python3
# stx-allow-file: STX-S001 (reason: standalone core-package demo with illustrative diagram labels)
"""Draw and replay box-and-arrow diagrams with fr.Diagram().

Demonstrates box-and-arrow diagrams with mm-based coordinates:
1. Left-to-right pipeline layout
2. Top-to-bottom architecture layout
3. Serialization roundtrip (to_dict / from_dict)
4. Recipe replay (fr.save + fr.reproduce)

Outputs:
    ./09_diagram_out/diagram_lr.{png,yaml}
    ./09_diagram_out/diagram_tb.{png,yaml}
    ./09_diagram_out/roundtrip.{png,yaml}
    ./09_diagram_out/recipe.{png,yaml}
    ./09_diagram_out/reproduced.{png,yaml}
"""

from pathlib import Path

import matplotlib

import figrecipe as fr


def main():
    """Run diagram demos."""
    matplotlib.use("Agg")
    output = Path("09_diagram_out")
    output.mkdir(exist_ok=True)

    # --- 1. Left-to-Right pipeline ---
    s = fr.Diagram(title="EEG Analysis Pipeline", width_mm=350, height_mm=100)
    s.add_box("raw", "Raw EEG", subtitle="64 channels", emphasis="muted")
    s.add_box("filter", "Bandpass Filter", subtitle="0.5-45 Hz", emphasis="primary")
    s.add_box("ica", "ICA", subtitle="Artifact removal", emphasis="primary")
    s.add_box("epoch", "Epoching", subtitle="-0.2 to 0.8s", emphasis="success")
    s.add_box("classify", "Classification", subtitle="SVM / CNN", emphasis="warning")
    s.add_arrow("raw", "filter")
    s.add_arrow("filter", "ica")
    s.add_arrow("ica", "epoch")
    s.add_arrow("epoch", "classify")
    s.auto_layout(layout="lr", gap_mm=15)
    fig1, ax1 = fr.subplots()
    ax1.diagram(s, id="eeg_pipeline")
    fr.save(fig1, output / "diagram_lr.png")

    # --- 2. Top-to-Bottom architecture ---
    s2 = fr.Diagram(title="Neural Network", width_mm=150, height_mm=250)
    s2.add_box("input", "Input Layer", subtitle="784 neurons", emphasis="muted")
    s2.add_box("conv1", "Conv2D", subtitle="32 filters", emphasis="primary")
    s2.add_box("pool1", "MaxPool", subtitle="2x2", emphasis="normal")
    s2.add_box("fc", "Dense", subtitle="128 neurons", emphasis="success")
    s2.add_box("out", "Output", subtitle="10 classes", emphasis="warning")
    s2.add_arrow("input", "conv1")
    s2.add_arrow("conv1", "pool1")
    s2.add_arrow("pool1", "fc")
    s2.add_arrow("fc", "out")
    s2.auto_layout(layout="tb", gap_mm=10)
    fig2, ax2 = fr.subplots()
    ax2.diagram(s2, id="neural_net")
    fr.save(fig2, output / "diagram_tb.png")

    # --- 3. Serialization roundtrip ---
    data = s.to_dict()
    s_loaded = fr.Diagram.from_dict(data)
    fig3, ax3 = fr.subplots()
    ax3.diagram(s_loaded, id="roundtrip")
    fr.save(fig3, output / "roundtrip.png")

    # --- 4. Reproduction validation ---
    fig4, ax4 = fr.subplots()
    s4 = fr.Diagram(title="Simple Flow")
    s4.add_box("a", "Step A", emphasis="primary")
    s4.add_box("b", "Step B", emphasis="success")
    s4.add_arrow("a", "b")
    s4.auto_layout(layout="lr")
    ax4.diagram(s4, id="my_diagram")
    fr.save(fig4, output / "recipe.yaml")

    fig5, _ = fr.reproduce(output / "recipe.yaml")
    fr.save(fig5, output / "reproduced.png")


if __name__ == "__main__":
    main()

# EOF
