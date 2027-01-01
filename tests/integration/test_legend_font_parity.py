"""Preserve the legend's rendered font through save and replay."""

import matplotlib as mpl
import numpy as np
import yaml
from PIL import Image

import figrecipe as fr
from figrecipe._quality._validator import validate_recipe


def test_replay_keeps_legend_font_outside_recipe_rc_context(tmp_path):
    # Arrange
    fig, ax = fr.subplots(style={"font_family": "DejaVu Serif"})
    ax.scatter([0, 1], [0, 1], label="Chinstrap")
    ax.legend(title="Species")
    original, recipe, _ = fr.save(fig, tmp_path / "source.png", verbose=False)
    replay_path = tmp_path / "replayed.png"

    # Act
    with mpl.rc_context({"font.sans-serif": ["DejaVu Sans"]}):
        replay, _ = fr.reproduce(recipe)
        fr.save(replay, replay_path, save_recipe=False, verbose=False)

    # Assert
    with Image.open(original) as before, Image.open(replay_path) as after:
        assert np.array_equal(np.asarray(after), np.asarray(before))


def test_validator_rejects_wrong_legend_font_below_pixel_threshold(tmp_path):
    # Arrange
    fig, ax = fr.subplots(figsize=(5, 3))
    ax.plot([0, 1], [0, 1], label="Gentoo")
    ax.legend(prop={"family": "DejaVu Serif", "size": 6})
    _, recipe, _ = fr.save(fig, tmp_path / "source.png", validate=False, verbose=False)
    data = yaml.safe_load(recipe.read_text())
    decorations = next(iter(data["axes"].values()))["decorations"]
    legend = next(call for call in decorations if call["function"] == "legend")
    legend["kwargs"]["prop"]["family"] = "DejaVu Sans"
    recipe.write_text(yaml.safe_dump(data))

    # Act
    result = validate_recipe(fig, recipe)

    # Assert
    assert (
        0 < result.mse < 100,
        result.valid,
        "legend font" in result.message.lower(),
    ) == (
        True,
        False,
        True,
    )


def test_validator_summary_distinguishes_tolerated_change_from_exact_match(tmp_path):
    # Arrange
    fig, ax = fr.subplots(figsize=(5, 3))
    ax.plot([0, 1], [0, 1], color="black")
    _, recipe, _ = fr.save(fig, tmp_path / "source.png", validate=False, verbose=False)
    data = yaml.safe_load(recipe.read_text())
    axis = next(iter(data["axes"].values()))
    plot = next(call for call in axis["calls"] if call["function"] == "plot")
    plot["kwargs"]["color"] = "#111111"
    recipe.write_text(yaml.safe_dump(data))

    # Act
    result = validate_recipe(fig, recipe)

    # Assert
    assert (
        0 < result.mse < 100,
        result.valid,
        "Reproducibility Validation: WITHIN TOLERANCE (PIXELS DIFFER)"
        in result.summary(),
    ) == (True, True, True)
