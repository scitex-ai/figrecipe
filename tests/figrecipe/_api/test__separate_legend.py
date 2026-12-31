"""Tests for figrecipe._api._separate_legend.

Single-source filename policy for ``ax.legend(loc='separate')`` save-time
extraction. Each test follows Arrange / Act / Assert with one assertion.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

from figrecipe._api._separate_legend import (  # noqa: E402
    legend_paths_for_figure,
    save_separate_legends,
)


def test_legend_paths_match_figure_stem_plus_suffix():
    # Arrange
    fig_img = Path("/tmp/fig01_traces.png")

    # Act
    legend_img, legend_yml = legend_paths_for_figure(fig_img)

    # Assert
    assert legend_img.name == "fig01_traces_legend.png"


def test_legend_recipe_path_matches_yaml_extension():
    # Arrange
    fig_img = Path("/tmp/fig01_traces.png")

    # Act
    _, legend_yml = legend_paths_for_figure(fig_img)

    # Assert
    assert legend_yml.name == "fig01_traces_legend.yaml"


def test_legend_filename_preserves_pdf_suffix():
    # Arrange
    fig_img = Path("/tmp/fig01_traces.pdf")

    # Act
    legend_img, _ = legend_paths_for_figure(fig_img)

    # Assert
    assert legend_img.suffix == ".pdf"


def test_save_separate_legends_returns_empty_when_no_params(tmp_path):
    # Arrange — plain matplotlib figure without _separate_legend_params.
    fig = plt.figure()
    image_path = tmp_path / "fig.png"

    # Act
    written = save_separate_legends(fig, image_path, save_recipe=False)

    # Assert
    assert written == []
    plt.close(fig)


def test_save_separate_legends_writes_file_with_legend_suffix(tmp_path):
    # Arrange — a single separate-legend request on a matplotlib fig.
    fig, ax = plt.subplots()
    (line,) = ax.plot([1, 2, 3], [1, 4, 9], label="x²")
    fig._separate_legend_params = [
        {
            "handles": [line],
            "labels": ["x²"],
            "axis_id": 0,
            "figsize": (3, 1),
            "frameon": True,
            "fancybox": False,
            "shadow": False,
            "kwargs": {},
        }
    ]
    image_path = tmp_path / "myfig.png"

    # Act
    written = save_separate_legends(fig, image_path, save_recipe=False)

    # Assert
    assert written[0][0].name == "myfig_legend.png"
    plt.close(fig)


def test_save_separate_legends_writes_recipe_companion(tmp_path):
    # Arrange — same as above but save_recipe=True.
    fig, ax = plt.subplots()
    (line,) = ax.plot([1, 2, 3], [1, 4, 9], label="x²")
    fig._separate_legend_params = [
        {
            "handles": [line],
            "labels": ["x²"],
            "axis_id": 0,
            "figsize": (3, 1),
            "frameon": True,
            "fancybox": False,
            "shadow": False,
            "kwargs": {},
        }
    ]
    image_path = tmp_path / "myfig.png"

    # Act
    written = save_separate_legends(fig, image_path, save_recipe=True)

    # Assert
    assert written[0][1] is not None and written[0][1].name == "myfig_legend.yaml"
    plt.close(fig)


def test_multiple_separate_legends_get_numeric_disambiguation(tmp_path):
    # Arrange — two separate legends on the same figure.
    fig, ax = plt.subplots()
    (l1,) = ax.plot([0, 1], [0, 1], label="A")
    (l2,) = ax.plot([0, 1], [1, 0], label="B")
    base = {
        "axis_id": 0,
        "figsize": (3, 1),
        "frameon": True,
        "fancybox": False,
        "shadow": False,
        "kwargs": {},
    }
    fig._separate_legend_params = [
        {"handles": [l1], "labels": ["A"], **base},
        {"handles": [l2], "labels": ["B"], **base},
    ]
    image_path = tmp_path / "myfig.png"

    # Act
    written = save_separate_legends(fig, image_path, save_recipe=False)

    # Assert
    assert [w[0].name for w in written] == [
        "myfig_legend.png",
        "myfig_legend_1.png",
    ]
    plt.close(fig)


@pytest.fixture
def series_image(tmp_path):
    import figrecipe as fr

    fig, ax = fr.subplots()
    ax.plot([0, 1, 2], [1, 3, 2], label="Control")
    ax.plot([0, 1, 2], [3, 1, 5], label="Treatment")
    ax.legend(loc="separate", title="Study groups", ncols=2)
    path = tmp_path / "series_legend.png"
    try:
        fr.save(fig, path)
    finally:
        plt.close(fig.fig)
    return path


def test_separate_legend_is_regenerated_from_the_main_recipe(series_image):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    replay = series_image.with_name("replay.png")
    original_legend, _ = legend_paths_for_figure(series_image)
    replay_legend, replay_recipe = legend_paths_for_figure(replay)

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(series_image.with_suffix(".yaml")), "-o", str(replay)]
    )

    # Assert
    assert (
        result.exit_code,
        replay.exists() and replay.read_bytes(),
        replay_legend.exists() and replay_legend.read_bytes(),
        replay_recipe.exists(),
    ) == (
        0,
        series_image.read_bytes(),
        original_legend.read_bytes(),
        True,
    ), result.output


def test_reproduction_preserves_recipe_if_legend_destination_overlaps(series_image):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    source_recipe = series_image.with_suffix(".yaml")
    before = source_recipe.read_bytes()
    replay = series_image.with_name("series.png")

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(source_recipe), "-o", str(replay)]
    )

    # Assert
    assert (
        result.exit_code,
        "overwrite a source file" in result.output,
        source_recipe.read_bytes(),
        replay.exists(),
    ) == (2, True, before, False), result.output


def _reproduce_series(series_image, output):
    from click.testing import CliRunner

    from figrecipe._cli import main

    return CliRunner().invoke(
        main, ["reproduce", str(series_image.with_suffix(".yaml")), "-o", str(output)]
    )


def test_reproduction_rejects_legend_output_directory(series_image):
    # Arrange
    output = series_image.with_name("replay.png")
    legend, _ = legend_paths_for_figure(output)
    legend.mkdir()
    # Act
    result = _reproduce_series(series_image, output)

    # Assert
    assert (result.exit_code, "Legend output" in result.output, output.exists()) == (
        2,
        True,
        False,
    ), result.output


def test_reproduction_rejects_legend_output_alias(series_image):
    # Arrange
    output = series_image.with_name("replay.png")
    legend, _ = legend_paths_for_figure(output)
    legend.symlink_to(output)
    # Act
    result = _reproduce_series(series_image, output)

    # Assert
    assert (result.exit_code, "Legend output" in result.output, output.exists()) == (
        2,
        True,
        False,
    ), result.output


def test_reproduction_preserves_output_data_hardlinked_to_legend(series_image):
    # Arrange
    output = series_image.with_name("replay.png")
    data_dir = output.with_name("replay_data")
    data_dir.mkdir()
    existing_data = data_dir / "measurements.csv"
    before = b"x,y\n0,5\n"
    existing_data.write_bytes(before)
    legend, _ = legend_paths_for_figure(output)
    legend.hardlink_to(existing_data)

    # Act
    result = _reproduce_series(series_image, output)

    # Assert
    assert (
        result.exit_code,
        "Legend output" in result.output,
        output.exists(),
        existing_data.read_bytes(),
    ) == (2, True, False, before), result.output


def test_reproduction_rejects_new_legend_path_inside_output_data(series_image):
    # Arrange
    output = series_image.with_name("replay.png")
    target = output.with_name("replay_data") / "sidecar.csv"
    legend, _ = legend_paths_for_figure(output)
    legend.symlink_to(target)

    # Act
    result = _reproduce_series(series_image, output)

    # Assert
    assert (
        result.exit_code,
        "Legend output" in result.output,
        output.exists(),
        target.exists(),
    ) == (2, True, False, False), result.output


# EOF
