"""``figrecipe compose`` with real panels: each keeps the size it was saved with."""

import pytest
from click.testing import CliRunner

import figrecipe as fr
from figrecipe._cli import main
from figrecipe._utils._dimension_info import get_dimension_info


@pytest.fixture
def panels(tmp_path):
    """Three saved panels with axes of 30 x 20, 45 x 20 and 30 x 25 mm."""
    fr.load_style("SCITEX")
    for name, width, height in (("a", 30, 20), ("b", 45, 20), ("c", 30, 25)):
        fig, ax = fr.subplots(axes_width_mm=width, axes_height_mm=height)
        ax.plot([1, 2, 3], [1, 4, 9], id=name)
        fr.save(fig, tmp_path / f"{name}.png", validate=False, verbose=False)
    return tmp_path


def _compose(folder, names, *options):
    """Run the command; the axes of the composed figure, drawn from its recipe."""
    result = CliRunner().invoke(
        main,
        ["compose", *(str(folder / n) for n in names), "-o", str(folder / "o.png")]
        + list(options),
    )
    assert result.exit_code == 0, result.output
    fig, _ = fr.reproduce(folder / "o.yaml")
    infos = [get_dimension_info(fig.fig, ax) for ax in fig.fig.axes]
    return infos


def test_each_panel_keeps_its_size(panels):
    # Arrange
    names = ["a.yaml", "b.yaml"]
    # Act
    sizes = [info["axes_size_mm"] for info in _compose(panels, names)]
    # Assert
    assert [v for size in sizes for v in size] == pytest.approx(
        [30, 20, 45, 20], abs=0.2
    )


@pytest.mark.parametrize("recipe_name", ["figure.yaml", "recipe.yml"])
def test_compose_accepts_the_same_recipe_directory_as_replay(panels, recipe_name):
    # Arrange
    import matplotlib.pyplot as plt

    folder = panels / "first-figure"
    folder.mkdir()
    fig, ax = fr.subplots(axes_width_mm=30, axes_height_mm=20)
    ax.plot([0, 1, 2], [3, 1, 2], id="first")
    try:
        fr.save(fig, folder / recipe_name, validate=False, verbose=False)
    finally:
        plt.close(fig.fig)
    # Act
    sizes = [info["axes_size_mm"] for info in _compose(panels, [folder, "b.yaml"])]
    # Assert
    assert [value for size in sizes for value in size] == pytest.approx(
        [30, 20, 45, 20], abs=0.2
    )


def test_compose_names_an_ambiguous_source_directory(panels):
    # Arrange
    output = panels / "combined.png"
    # Act
    result = CliRunner().invoke(
        main, ["compose", str(panels), str(panels / "b.yaml"), "-o", str(output)]
    )
    # Assert
    assert (
        result.exit_code,
        "Multiple YAML files" in result.output,
        "Pass the recipe file directly" in result.output,
        str(panels) in result.output,
        output.exists(),
    ) == (1, True, True, True, False), result.output


def test_compose_keeps_lines_from_an_image_with_a_yml_recipe(panels):
    # Arrange
    import shutil

    folder = panels / "shared-panel"
    folder.mkdir()
    image = folder / "a.png"
    shutil.copyfile(panels / "a.png", image)
    shutil.copyfile(panels / "a.yaml", image.with_suffix(".yml"))
    shutil.copytree(panels / "a_data", folder / "a_data")
    output = panels / "combined.png"

    # Act
    result = CliRunner().invoke(
        main, ["compose", str(image), str(panels / "b.yaml"), "-o", str(output)]
    )
    fig, _ = fr.reproduce(output.with_suffix(".yaml"))
    lines = [[list(line.get_ydata()) for line in ax.lines] for ax in fig.fig.axes]

    # Assert
    assert (result.exit_code, lines) == (0, [[[1, 4, 9]], [[1, 4, 9]]]), result.output


@pytest.mark.parametrize("suffix", [".svg", ".tif", ".pdf", ".eps"])
def test_compose_accepts_exported_figure_paths(panels, suffix):
    # Arrange
    image = panels / f"export{suffix}"
    fig, _ = fr.reproduce(panels / "a.yaml")
    fr.save(fig, image, validate=False, verbose=False)
    output = panels / "combined.png"

    # Act
    result = CliRunner().invoke(
        main, ["compose", str(image), str(panels / "b.yaml"), "-o", str(output)]
    )
    reproduced = (
        fr.reproduce(output.with_suffix(".yaml"))[0] if result.exit_code == 0 else None
    )
    lines = [len(ax.lines) for ax in reproduced.fig.axes] if reproduced else []

    # Assert
    assert (result.exit_code, lines) == (0, [1, 1]), result.output


def test_compose_explains_a_missing_pdf_recipe(panels):
    # Arrange
    fig, _ = fr.reproduce(panels / "a.yaml")
    fr.save(fig, panels / "saved.pdf", validate=False, verbose=False)
    image = panels / "shared.pdf"
    image.write_bytes((panels / "saved.pdf").read_bytes())
    output = panels / "combined.png"

    # Act
    result = CliRunner().invoke(
        main, ["compose", str(image), str(panels / "b.yaml"), "-o", str(output)]
    )

    # Assert
    assert (
        result.exit_code,
        "Recipe file not found for shared.pdf" in result.output,
        "shared.yaml or shared.yml" in result.output,
        output.exists(),
    ) == (1, True, True, False), result.output


def test_compose_preserves_the_pdf_input_when_output_is_a_hard_link(panels):
    # Arrange
    fig, _ = fr.reproduce(panels / "a.yaml")
    source = panels / "saved.pdf"
    fr.save(fig, source, validate=False, verbose=False)
    output = panels / "alias.pdf"
    output.hardlink_to(source)
    before = source.read_bytes()

    # Act
    result = CliRunner().invoke(
        main, ["compose", str(source), str(panels / "b.yaml"), "-o", str(output)]
    )

    # Assert
    assert (
        result.exit_code,
        "overwrite a source file" in result.output,
        source.read_bytes() == before,
        output.samefile(source),
    ) == (2, True, True, True), result.output


@pytest.mark.parametrize(
    "options,columns,rows",
    [
        (("--layout", "horizontal"), 3, 1),
        (("--layout", "vertical"), 1, 3),
        (("--layout", "grid", "--cols", "2"), 2, 2),
    ],
)
def test_the_layout_places_the_panels(panels, options, columns, rows):
    # Arrange
    names = ["a.yaml", "b.yaml", "c.yaml"]
    # Act
    boxes = [i["axes_bbox_px"] for i in _compose(panels, names, *options)]
    places = (
        len({round(b["x0"], -1) for b in boxes}),
        len({round(b["y0"], -1) for b in boxes}),
    )
    # Assert
    assert places == (columns, rows)


@pytest.mark.parametrize(
    "options,columns,rows",
    [
        (("--layout", "horizontal"), 3, 1),
        (("--layout", "vertical"), 1, 3),
        (("--layout", "grid", "--cols", "2"), 2, 2),
    ],
)
def test_compose_places_every_repeat_of_a_recipe(panels, options, columns, rows):
    # Arrange
    names = ["a.yaml", "b.yaml", "a.yaml"]

    # Act
    boxes = [info["axes_bbox_px"] for info in _compose(panels, names, *options)]

    # Assert
    assert (
        len(boxes),
        len({round(box["x0"], -1) for box in boxes}),
        len({round(box["y0"], -1) for box in boxes}),
    ) == (3, columns, rows)


def test_a_file_that_is_no_figure_is_an_error(panels):
    # Arrange
    (panels / "x.yaml").write_text("a: [1", encoding="utf-8")
    # Act
    result = CliRunner().invoke(
        main,
        [
            "compose",
            str(panels / "a.yaml"),
            str(panels / "x.yaml"),
            "-o",
            str(panels / "o.png"),
        ],
    )
    # Assert
    assert (result.exit_code, "Composition failed" in result.output) == (1, True)


@pytest.mark.parametrize(
    ("output_name", "written_name"),
    [
        ("combined", "combined.png"),
        ("combined.png", "combined.png"),
        ("combined.yml", "combined.png"),
        ("combined.plt.zip", "combined.plt.zip"),
        ("combined.fig.zip", "combined.fig.zip"),
    ],
)
def test_reports_the_written_output_path(panels, output_name, written_name):
    # Arrange
    output = panels / output_name
    written_path = panels / written_name

    # Act
    result = CliRunner().invoke(
        main,
        ["compose", str(panels / "a.yaml"), str(panels / "b.yaml"), "-o", str(output)],
    )

    # Assert
    assert (
        result.exit_code,
        written_path.is_file(),
        result.output.splitlines()[-1],
    ) == (
        0,
        True,
        f"Composed 2 figures: {written_path}",
    )


@pytest.mark.parametrize("suffix", [".pgn", ".zip"])
def test_compose_rejects_unsupported_output_extensions_before_writing(panels, suffix):
    # Arrange
    output = panels / f"combined{suffix}"

    # Act
    result = CliRunner().invoke(
        main,
        ["compose", str(panels / "a.yaml"), str(panels / "b.yaml"), "-o", str(output)],
    )

    # Assert
    assert (
        result.exit_code,
        f"Unsupported output extension {suffix!r}" in result.output,
        list(panels.glob("combined*")),
    ) == (2, True, []), result.output


@pytest.mark.parametrize("output_name", ["a.png", "a.pdf"])
def test_compose_keeps_its_input_image_and_recipe(panels, output_name):
    # Arrange
    sources = [panels / "a.png", panels / "a.yaml"]
    before = [path.read_bytes() for path in sources]

    # Act
    result = CliRunner().invoke(
        main,
        [
            "compose",
            str(sources[0]),
            str(panels / "b.yaml"),
            "-o",
            str(panels / output_name),
        ],
    )

    # Assert
    assert (
        result.exit_code,
        "overwrite a source file" in result.output,
        [path.read_bytes() for path in sources] == before,
    ) == (2, True, True)


@pytest.mark.parametrize("alias_path", ["alias.png", "alias_data/a_x.csv"])
def test_compose_preserves_inputs_aliased_by_an_output_data_file(panels, alias_path):
    # Arrange
    source = panels / "a_data" / "a_x.csv"
    destination = panels / alias_path
    destination.parent.mkdir(exist_ok=True)
    destination.hardlink_to(source)
    before = source.read_bytes()
    output = panels / "alias.png"

    # Act
    result = CliRunner().invoke(
        main,
        ["compose", str(panels / "a.yaml"), str(panels / "b.yaml"), "-o", str(output)],
    )

    # Assert
    assert (
        result.exit_code,
        "overwrite a source file" in result.output,
        source.read_bytes() == before,
        destination.samefile(source),
        (panels / "alias.yaml").exists(),
    ) == (2, True, True, True, False), result.output


def test_compose_keeps_yml_source_data_separate(panels):
    # Arrange
    source = panels / "alternate.yml"
    fig, ax = fr.subplots()
    ax.plot([1, 2, 3], [1, 4, 9], id="b")
    fr.save(fig, source, validate=False, verbose=False)
    data_dir = panels / "alternate_data"
    before = {path.name: path.read_bytes() for path in data_dir.iterdir()}

    # Act
    result = CliRunner().invoke(
        main,
        [
            "compose",
            str(source),
            str(panels / "b.yaml"),
            "-o",
            str(panels / "alternate.svg"),
        ],
    )

    # Assert
    assert (
        result.exit_code,
        "source data directory" in result.output,
        {path.name: path.read_bytes() for path in data_dir.iterdir()} == before,
    ) == (2, True, True)


@pytest.mark.parametrize("dpi", ["0", "-10"])
def test_compose_rejects_non_positive_dpi(panels, dpi):
    # Arrange
    output = panels / "combined.png"

    # Act
    result = CliRunner().invoke(
        main,
        [
            "compose",
            str(panels / "a.yaml"),
            str(panels / "b.yaml"),
            "-o",
            str(output),
            "--dpi",
            dpi,
        ],
    )

    # Assert
    assert (
        result.exit_code,
        "Invalid value for '--dpi'" in result.output,
        output.exists(),
    ) == (
        2,
        True,
        False,
    )


def test_compose_rejects_an_incomplete_panel_replay(panels):
    # Arrange
    import matplotlib.pyplot as plt

    source = panels / "b.yaml"
    recipe = source.read_text(encoding="utf-8")
    source.write_text(
        recipe.replace("function: plot", "function: unavailable_plot_tool", 1),
        encoding="utf-8",
    )
    output = panels / "combined.png"
    open_figures = plt.get_fignums()

    # Act
    result = CliRunner().invoke(
        main, ["compose", str(panels / "a.yaml"), str(source), "-o", str(output)]
    )

    # Assert
    assert (
        result.exit_code,
        "Replay was incomplete" in result.output,
        "unavailable_plot_tool" in result.output,
        output.exists(),
        output.with_suffix(".yaml").exists(),
        plt.get_fignums(),
    ) == (1, True, True, False, False, open_figures), result.output


# EOF
