"""Figure-wide titles, labels and annotations survive CLI replay."""

import re
from xml.etree import ElementTree

import matplotlib as mpl
import pytest
from click.testing import CliRunner
from matplotlib import pyplot as plt
from matplotlib.transforms import Bbox

import figrecipe as fr
from figrecipe._cli import main


@pytest.fixture
def panel_recipes(tmp_path):
    sources = {}
    for name, y in [("A", [0, 1, 0]), ("B", [1, 0, 1])]:
        path = tmp_path / f"{name}.yaml"
        fig, ax = fr.subplots()
        try:
            ax.plot([0, 1, 2], y)
            fr.save(fig, path)
        finally:
            plt.close(fig.fig)
        sources[name] = path
    return sources


@pytest.fixture
def fixed_grid():
    fig, axes = fr.subplots(1, 2)
    for axis in axes:
        axis.plot([0, 1, 2], [0, 1, 0])
    fig.set_layout_engine(None)
    yield fig
    plt.close(fig.fig)


@pytest.fixture
def mm_compose(panel_recipes):
    fig, _ = fr.compose(
        layout=[["A"], ["B"]],
        sources=panel_recipes,
        panel_labels=True,
    )
    yield fig
    plt.close(fig.fig)


@pytest.mark.parametrize("layout_fixture", ["fixed_grid", "mm_compose"])
def test_cli_replays_common_figure_labels(layout_fixture, request, tmp_path):
    # Arrange
    fig = request.getfixturevalue(layout_fixture)
    fig.set_supxyt(r"Time $t$ (s)", r"$\Delta V^2$", r"Common title $\alpha$")
    fig.text(0.85, 0.88, "Sample 1", fontsize=7)
    source = tmp_path / "original.png"
    replay = tmp_path / "replayed.png"
    fr.save(fig, source)

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(source.with_suffix(".yaml")), "-o", str(replay)]
    )

    # Assert
    assert result.exit_code == 0 and replay.read_bytes() == source.read_bytes(), (
        result.output
    )


def test_default_shared_labels_clear_composed_panels(mm_compose, tmp_path):
    # Arrange
    fig = mm_compose
    fig.set_supxyt("Time (s)", "Amplitude (mV)", "Common title")
    source = tmp_path / "composed.png"
    size = tuple(fig.fig.get_size_inches())
    geometry = (
        fig.record.content_bbox,
        fig.record.panel_bbox,
        fig.record.content_size_mm,
    )

    # Act
    fr.save(fig, source)
    reproduced, _ = fr.reproduce(source.with_suffix(".yaml"))
    try:
        mpl_fig = reproduced.fig
        mpl_fig.canvas.draw()
        renderer = mpl_fig.canvas.get_renderer()
        panels = Bbox.union([ax.get_tightbbox(renderer) for ax in mpl_fig.axes])
        title, xlabel, ylabel = (
            mpl_fig._suptitle,
            mpl_fig._supxlabel,
            mpl_fig._supylabel,
        )
        separate = (
            title.get_window_extent(renderer).y0 > panels.y1,
            xlabel.get_window_extent(renderer).y1 < panels.y0,
            ylabel.get_window_extent(renderer).x1 < panels.x0,
        )
    finally:
        plt.close(reproduced.fig)

    # Assert
    assert (
        separate,
        tuple(fig.fig.get_size_inches()),
        (fig.record.content_bbox, fig.record.panel_bbox, fig.record.content_size_mm),
    ) == ((True, True, True), size, geometry)


def test_explicit_shared_label_coordinates_remain_on_replay(mm_compose, tmp_path):
    # Arrange
    fig = mm_compose
    fig.suptitle("Common title", y=0.83)
    fig.supxlabel("Time (s)", y=0.06)
    fig.supylabel("Amplitude (mV)", x=0.12)
    source = tmp_path / "composed.png"

    # Act
    fr.save(fig, source)
    reproduced, _ = fr.reproduce(source.with_suffix(".yaml"))
    try:
        mpl_fig = reproduced.fig
        title_y = mpl_fig._suptitle.get_position()[1]
        xlabel_y = mpl_fig._supxlabel.get_position()[1]
        ylabel_x = mpl_fig._supylabel.get_position()[0]
    finally:
        plt.close(reproduced.fig)

    # Assert
    assert (title_y, xlabel_y, ylabel_x) == (0.83, 0.06, 0.12)


def test_title_moved_by_caller_is_not_auto_positioned(mm_compose, tmp_path):
    # Arrange
    fig = mm_compose
    title = fig.suptitle("Common title")
    title.set_y(0.83)
    source = tmp_path / "composed.png"

    # Act
    fr.save(fig, source, validate=False)
    reproduced, _ = fr.reproduce(source.with_suffix(".yaml"))
    try:
        recorded_y = reproduced.fig._suptitle.get_position()[1]
    finally:
        plt.close(reproduced.fig)

    # Assert
    assert recorded_y == 0.83


def test_title_moved_after_first_save_matches_cli_replay(mm_compose, tmp_path):
    # Arrange
    fig = mm_compose
    title = fig.suptitle("Common title", y=1.35)
    fr.save(fig, tmp_path / "first.png")
    title.set_y(0.83)
    source = tmp_path / "second.png"
    replay = tmp_path / "replayed.png"

    # Act
    fr.save(fig, source, validate=False)
    result = CliRunner().invoke(
        main, ["reproduce", str(source.with_suffix(".yaml")), "-o", str(replay)]
    )

    # Assert
    assert result.exit_code == 0 and source.read_bytes() == replay.read_bytes(), (
        result.output
    )


@pytest.fixture
def failed_save_geometry(mm_compose, tmp_path):
    fig = mm_compose
    fig.suptitle("Common title", y=0.83)
    fr.save(fig, tmp_path / "first.png")
    before = (
        fig.record.content_bbox,
        fig.record.panel_bbox,
        fig.record.content_size_mm,
    )

    with pytest.raises(ValueError, match="Invalid RGBA argument"):
        fr.save(fig, tmp_path / "failed.png", facecolor="invalid-color")
    return before, (
        fig.record.content_bbox,
        fig.record.panel_bbox,
        fig.record.content_size_mm,
    )


def test_failed_save_preserves_composed_content_geometry(failed_save_geometry):
    # Arrange: fixture saves once and records the geometry around a rejected save.
    # Act: compare the geometry from both sides of the failed save.
    before, after = failed_save_geometry
    # Assert
    assert after == before


def _vector_page(path, extension):
    if extension == "svg":
        root = ElementTree.parse(path).getroot()
        _, _, width, height = map(float, root.attrib["viewBox"].split())
        texts = root.findall(".//{http://www.w3.org/2000/svg}text")
        editable = all(
            text in {"".join(node.itertext()) for node in texts}
            for text in ("Common title", "Time (s)", "Amplitude (mV)")
        )
    else:
        content = path.read_bytes()
        _, _, width, height = map(
            float, re.search(rb"/MediaBox\s*\[([^]]+)\]", content)[1].split()
        )
        editable = b"/Subtype /Type0" in content and b"/ToUnicode" in content
    return width, height, editable


@pytest.mark.parametrize(("extension", "fonttype"), [("pdf", 42), ("svg", "none")])
def test_composed_vector_labels_are_editable_and_inside_the_page(
    mm_compose, tmp_path, extension, fonttype
):
    # Arrange
    fig = mm_compose
    fig.set_supxyt("Time (s)", "Amplitude (mV)", "Common title")
    source = tmp_path / f"source.{extension}"
    replay = tmp_path / f"replayed.{extension}"
    width, height = fig.fig.get_size_inches() * 72

    # Act
    with mpl.rc_context({f"{extension}.fonttype": fonttype}):
        fr.save(fig, source)
    result = CliRunner().invoke(
        main, ["reproduce", str(source.with_suffix(".yaml")), "-o", str(replay)]
    )
    actual_w, actual_h, editable = _vector_page(source, extension)

    # Assert
    assert result.exit_code == 0 and (
        actual_w > width,
        actual_h > height,
        editable,
        _vector_page(replay, extension),
    ) == (True, True, True, (actual_w, actual_h, True)), result.output
