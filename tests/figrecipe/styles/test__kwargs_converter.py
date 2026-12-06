"""Tests for figrecipe.styles._kwargs_converter.

Includes the legend-frame regression: ``to_subplots_kwargs`` never exported the
preset's ``legend.*`` keys, so ``apply_style_mm`` fell back to its literal
``legend_frameon=True`` and every SCITEX legend was boxed, while 05_styles.md,
docs/sphinx/style_reference.rst, docs/scitex_style_anatomy.py and
``configure_mpl`` all document a frameless legend. Found dog-fooding a paper
figure, 2026-12-06.
"""

import matplotlib

matplotlib.use("Agg")

import pytest

import figrecipe as fr


def test_import_styles__kwargs_converter_module():
    # Arrange
    module_path = "figrecipe.styles._kwargs_converter"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.fixture
def scitex_legend():
    fr.load_style("SCITEX")
    fig, ax = fr.subplots(axes_width_mm=40, axes_height_mm=28)
    ax.plot([0, 1, 2], [1, 3, 2], label="a")
    legend = ax.legend()
    yield legend
    fr.load_style("SCITEX")


def test_scitex_preset_declares_a_frameless_legend():
    # Arrange
    style = fr.load_style("SCITEX")
    # Act
    frameon = style.legend.frameon
    # Assert
    assert frameon is False


def test_legend_frameon_is_exported_to_subplots_kwargs():
    # Arrange
    from figrecipe.styles._kwargs_converter import to_subplots_kwargs

    style = fr.load_style("SCITEX")
    # Act
    kwargs = to_subplots_kwargs(style)
    # Assert
    assert kwargs["legend_frameon"] is False


def test_scitex_legend_is_drawn_without_a_frame(scitex_legend):
    # Arrange
    legend = scitex_legend
    # Act
    frame_on = legend.get_frame_on()
    # Assert
    assert frame_on is False


def test_explicit_frameon_true_still_draws_a_frame():
    # Arrange: the preset is a default, not a prohibition.
    fr.load_style("SCITEX")
    fig, ax = fr.subplots(axes_width_mm=40, axes_height_mm=28)
    ax.plot([0, 1, 2], [1, 3, 2], label="a")
    # Act
    legend = ax.legend(frameon=True)
    # Assert
    assert legend.get_frame_on() is True
