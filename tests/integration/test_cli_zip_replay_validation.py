"""Exercise ZIP recipe reproduction and validation through the CLI."""

import pytest


def test_reproduce_zip_help_example_writes_the_documented_default(tmp_path):
    # Arrange
    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [1, 3])
        bundle = fr.save_bundle(fig, tmp_path / "figure.plt.zip")
    finally:
        plt.close(fig.fig)
    runner = CliRunner()
    expected = tmp_path / "figure.plt.reproduced.png"

    # Act
    help_result = runner.invoke(main, ["reproduce", "--help"])
    result = runner.invoke(main, ["reproduce", str(bundle)])

    # Assert
    assert (
        result.exit_code,
        f"Saved: {expected}" in result.output,
        expected.is_file() and expected.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
        help_result.exit_code,
        "figrecipe reproduce figure.plt.zip" in help_result.output,
        expected.name in help_result.output,
    ) == (0, True, True, 0, True, True), (result.output, help_result.output)


@pytest.mark.parametrize("data", [1, [[0], [1], [2]], [b"aa", b"bc", b"cd"]])
def test_reproduce_zip_preserves_arrays(tmp_path, data):
    # Arrange
    from zipfile import ZipFile

    import matplotlib.pyplot as plt
    import numpy as np
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main
    from figrecipe._serializer import load_recipe

    values = np.asarray(data)
    fig, ax = fr.subplots()
    ax.plot(values, values, id="line")
    call = next(iter(fig.record.axes.values())).calls[0]
    for arg in call.args:
        arg["_array"] = values
    try:
        recipe = fig.save_recipe(tmp_path / "recipe.yaml", data_format="npz")
    finally:
        plt.close(fig.fig)
    bundle = tmp_path / "figure.zip"
    with ZipFile(bundle, "w") as archive:
        archive.write(recipe, recipe.name)
        for path in (tmp_path / "recipe_data").glob("*.npz"):
            archive.write(path, path.relative_to(tmp_path))
    output = tmp_path / "received.png"
    # Act
    result = CliRunner().invoke(main, ["reproduce", str(bundle), "-o", str(output)])
    output_recipe = output.with_suffix(".yaml")
    loaded = load_recipe(output_recipe) if result.exit_code == 0 else None
    saved_arrays = (
        [arg["_loaded_array"] for arg in next(iter(loaded.axes.values())).calls[0].args]
        if loaded
        else []
    )
    # Assert
    assert (
        result.exit_code,
        [(array.shape, array.dtype, array.tobytes()) for array in saved_arrays],
    ) == (0, [(values.shape, values.dtype, values.tobytes())] * 2), result.output


def _create_recorded_bundle(tmp_path, ncols=1):
    from zipfile import ZipFile

    import matplotlib.pyplot as plt

    import figrecipe as fr

    fig, ax = fr.subplots(ncols=ncols, panel_labels=False)
    try:
        for index, panel in enumerate(ax if ncols > 1 else [ax]):
            panel.plot([0, 1], [1, 3 + index], id=f"line{index}")
        bundle = fr.save_bundle(fig, tmp_path / "figure.zip")
    finally:
        plt.close(fig.fig)
    with ZipFile(bundle) as archive:
        has_recipe = any(
            name.rsplit("/", 1)[-1] == "recipe.yaml" for name in archive.namelist()
        )
    return bundle, has_recipe


def _write_legacy_bundle(bundle, tmp_path, omission=None):
    import json
    from pathlib import Path
    from zipfile import ZipFile

    legacy = tmp_path / "legacy.zip"
    with ZipFile(bundle) as original, ZipFile(legacy, "w") as archive:
        members = {Path(name).name: name for name in original.namelist()}
        spec = json.loads(original.read(members["spec.json"]))
        axes = next(iter(spec["axes"].values()))
        if omission == "trace":
            axes["traces"][0]["function"] = "unavailable_plot_tool"
        elif omission == "decoration":
            axes["decorations"] = [{"function": "unavailable_plot_tool"}]
        elif omission == "colorbars":
            spec["recipe_only"] = ["colorbars"]
        archive.writestr("spec.json", json.dumps(spec))
        for name in ("style.json", "data.csv"):
            archive.writestr(name, original.read(members[name]))
        archive.writestr("exports/figure.png", original.read(members["figure.png"]))
    return legacy


def _validate_bundle_strictly(bundle):
    from click.testing import CliRunner

    from figrecipe._cli import main

    return CliRunner().invoke(main, ["validate", str(bundle), "--strict"])


def test_validate_accepts_current_zip_bundle(tmp_path):
    # Arrange
    bundle, has_recipe = _create_recorded_bundle(tmp_path)
    # Act
    result = _validate_bundle_strictly(bundle)
    # Assert
    assert (has_recipe, result.exit_code, "Validation: PASS" in result.output) == (
        True,
        0,
        True,
    ), result.output


def test_validate_accepts_legacy_zip_bundle(tmp_path):
    # Arrange
    bundle, has_recipe = _create_recorded_bundle(tmp_path)
    legacy = _write_legacy_bundle(bundle, tmp_path)
    # Act
    result = _validate_bundle_strictly(legacy)
    # Assert
    assert (has_recipe, result.exit_code, "Validation: PASS" in result.output) == (
        True,
        0,
        True,
    ), result.output


@pytest.mark.parametrize(
    "omission, ncols, details",
    [
        ("trace", 1, ("unavailable_plot_tool",)),
        ("decoration", 1, ("unavailable_plot_tool",)),
        ("colorbars", 1, ("colorbars",)),
        ("panels", 2, ("export under exports/", "bundle containing recipe.yaml")),
    ],
    ids=["trace", "decoration", "colorbars", "panels"],
)
def test_validate_rejects_incomplete_legacy_zip_bundle(
    tmp_path, omission, ncols, details
):
    # Arrange
    bundle, has_recipe = _create_recorded_bundle(tmp_path, ncols=ncols)
    legacy = _write_legacy_bundle(bundle, tmp_path, omission)
    # Act
    result = _validate_bundle_strictly(legacy)
    # Assert
    messages = ("Replay was incomplete", *details)
    assert (
        has_recipe,
        result.exit_code,
        all(message in result.output for message in messages),
    ) == (True, 1, True), result.output


@pytest.mark.parametrize("attachment", ["draft-recipe.yaml", "draft-spec.json"])
def test_validate_shared_zip_ignores_attachment_name_suffixes(tmp_path, attachment):
    # Arrange
    from pathlib import Path
    from zipfile import ZipFile

    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [1, 3], id="line")
        source = fr.save_bundle(fig, tmp_path / "original.zip")
    finally:
        plt.close(fig.fig)

    bundle = tmp_path / "received.zip"
    with ZipFile(source) as original, ZipFile(bundle, "w") as archive:
        archive.writestr(f"attachments/{attachment}", "draft notes")
        members = {Path(name).name: name for name in original.namelist()}
        for name in ("spec.json", "style.json", "data.csv"):
            archive.writestr(f"original/{name}", original.read(members[name]))

    # Act
    result = CliRunner().invoke(main, ["validate", str(bundle), "--strict", "--quiet"])

    # Assert
    assert (result.exit_code, result.stdout.strip()) == (0, "PASS"), result.output
