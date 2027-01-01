"""Smoke import mirror for figrecipe._bundle._pltz.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

from io import BytesIO

import pytest
from matplotlib import pyplot as plt
from PIL import Image

import figrecipe as fr


def test_import__bundle__pltz_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._bundle._pltz"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.fixture
def output_style():
    style = fr.load_style("SCITEX")
    previous = style.output.transparent
    yield style.output
    style.output.transparent = previous


def _preview_corner(data):
    with Image.open(BytesIO(data)) as image:
        return image.convert("RGBA").getpixel((0, 0))


def test_plot_bundle_preview_preserves_transparency(tmp_path, output_style):
    # Arrange
    path = tmp_path / "line.plt.zip"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [1, 2])
        output_style.transparent = True
        fr.save(fig, path, verbose=False)
        bundle = fr.Pltz(path)
        saved = _preview_corner(bundle.get_preview())
        output_style.transparent = False

        # Act
        bundle.update_preview()
        updated = _preview_corner(bundle.get_preview())
        replayed, _ = fr.reproduce(path)
        replay_path = tmp_path / "replayed.png"
        try:
            fr.save(replayed, replay_path, validate=False, verbose=False)
        finally:
            plt.close(replayed.fig)
    finally:
        plt.close(fig.fig)

    # Assert
    assert (saved[3], updated[3], _preview_corner(replay_path.read_bytes())[3]) == (
        0,
        0,
        0,
    )


def test_figure_bundle_preview_preserves_explicit_facecolor(tmp_path, output_style):
    # Arrange
    path = tmp_path / "line.fig.zip"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [1, 2])
        output_style.transparent = False
        fr.save(fig, path, facecolor="#234567", verbose=False)
        bundle = fr.Figz(path)
        panel_path = tmp_path / "panel.plt.zip"
        panel_path.write_bytes(bundle.get_panel_pltz("A"))
        panel = fr.Pltz(panel_path)
        saved = _preview_corner(bundle.render_preview())

        # Act
        refreshed = _preview_corner(panel.render_preview())
    finally:
        plt.close(fig.fig)

    # Assert
    assert (saved, refreshed) == ((35, 69, 103, 255),) * 2


@pytest.mark.parametrize(
    "background",
    [[], {"transparent": "invalid", "facecolor": "invalid"}, {"label": "preview"}],
)
def test_preview_ignores_unrecognized_background_metadata(tmp_path, background):
    # Arrange
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [1, 2])
        bundle = fr.Pltz.create(tmp_path / "line.plt.zip", fig)
        bundle.spec["export_background"] = background
        bundle.save()

        # Act
        preview = bundle.render_preview()
    finally:
        plt.close(fig.fig)

    # Assert
    assert preview is not None
