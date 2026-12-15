#!/usr/bin/env python3
"""A recipe opened through a symlink still finds its data files.

A pipeline often saves a figure inside a run's output folder and then links a
stable name to it (``figures/sample_plot.yaml`` -> ``../run_out/figures/
sample_plot.yaml``), so a manuscript can cite one path while each run keeps its
own outputs. The recipe's data folder stays next to the real file, so the
loader must look there, not only beside the link.
"""

import os

import matplotlib

matplotlib.use("Agg")


def _save_linked_recipe(root):
    import figrecipe as fr

    out = root / "run_out" / "figures"
    out.mkdir(parents=True)
    fig, ax = fr.subplots()
    ax.plot([0, 1, 2], [0, 1, 4], id="line")
    fr.save(  # stx-allow: STX-FM019
        fig, out / "sample_plot.png", validate=False, verbose=False
    )
    link_dir = root / "figures"
    link_dir.mkdir()
    link = link_dir / "sample_plot.yaml"
    link.symlink_to(os.path.relpath(out / "sample_plot.yaml", link_dir))
    return link, out


def test_recipe_opened_through_a_symlink_loads_its_data(tmp_path):
    # Arrange
    from figrecipe._serializer._load import load_recipe

    link, _ = _save_linked_recipe(tmp_path)
    # Act
    record = load_recipe(link)
    # Assert
    calls = [c for ax in record.axes.values() for c in ax.calls]
    assert [c.id for c in calls] == ["line"]


def test_missing_data_still_fails_loudly(tmp_path):
    # Arrange
    from figrecipe._serializer._load import load_recipe

    link, out = _save_linked_recipe(tmp_path)
    for csv in (out / "sample_plot_data").glob("*.csv"):
        csv.unlink()
    # Act
    try:
        load_recipe(link)
        error = None
    except FileNotFoundError as exc:
        error = str(exc)
    # Assert
    assert error is not None and "sample_plot_data" in error
