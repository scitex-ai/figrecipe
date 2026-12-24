"""Pie percentage labels: none unless asked for; callable autopct round-trips."""

import matplotlib

matplotlib.use("Agg")
import pytest

VALUES = [177, 119, 774]


@pytest.fixture(autouse=True)
def _scitex_style():
    import figrecipe as fr

    fr.load_style("SCITEX", background="white")
    yield


def _pie(**kwargs):
    import figrecipe as fr

    fig, ax = fr.subplots(axes_width_mm=55, axes_height_mm=55)
    ax.pie(VALUES, **kwargs)
    return fig, ax


def _save(fig, path):
    import figrecipe as fr

    return fr.save(fig, path, validate_error_level="debug", verbose=False)


def test_pie_without_autopct_draws_no_percentages():
    # Arrange
    kwargs = {}
    # Act
    _fig, ax = _pie(**kwargs)
    # Assert: matplotlib's behaviour -- no text unless the caller asks
    assert [t.get_text() for t in ax.texts if t.get_text()] == []


def test_pie_with_format_autopct_draws_percentages():
    # Arrange
    autopct = "%1.0f%%"
    # Act
    _fig, ax = _pie(autopct=autopct)
    # Assert
    assert [t.get_text() for t in ax.texts if t.get_text()] == ["17%", "11%", "72%"]


def test_pie_with_callable_autopct_draws_its_labels():
    # Arrange
    def autopct(p):
        return f"{p:.1f} pct"

    # Act
    _fig, ax = _pie(autopct=autopct)
    # Assert
    texts = [t.get_text() for t in ax.texts if t.get_text()]
    assert texts == ["16.5 pct", "11.1 pct", "72.3 pct"]


def test_callable_autopct_is_recorded_as_its_labels(tmp_path):
    # Arrange
    fig, _ax = _pie(autopct=lambda p: f"{p:.0f}!")
    # Act
    _img, yml, _res = _save(fig, tmp_path / "pie.png")
    # Assert: the recipe holds the drawn labels, not a function repr
    assert "autopct_texts" in yml.read_text()


def test_callable_autopct_passes_reproducibility_validation(tmp_path):
    # Arrange
    fig, _ax = _pie(autopct=lambda p: f"{p:.0f}!")
    # Act
    _img, _yml, result = _save(fig, tmp_path / "pie.png")
    # Assert
    assert result.valid


def test_callable_autopct_replays_the_same_labels(tmp_path):
    # Arrange
    import figrecipe as fr

    fig, _ax = _pie(autopct=lambda p: f"{p:.0f}!")
    _img, yml, _res = _save(fig, tmp_path / "pie.png")
    # Act
    _fig2, ax2 = fr.reproduce(yml)
    # Assert
    texts = [t.get_text() for t in ax2.texts] if hasattr(ax2, "texts") else []
    assert [t for t in texts if t] == ["17!", "11!", "72!"]


def test_replay_autopct_yields_empty_label_beyond_the_record():
    # Arrange
    from figrecipe._wrappers._pie_helpers import autopct_from_recipe

    replay = autopct_from_recipe({"autopct_texts": ["a"]})
    # Act
    labels = [replay(10.0), replay(20.0)]
    # Assert
    assert labels == ["a", ""]


@pytest.mark.parametrize("dpi", [150, 300])
def test_pie_with_outside_labels_reproduces(tmp_path, dpi):
    # Arrange
    import figrecipe as fr

    fig, ax = _pie(labels=["Desk rejection", "Evidence request", "Neither"])
    ax.set_aspect("equal")
    # Act
    _i, _y, result = fr.save(
        fig, tmp_path / "pie.png", dpi=dpi, validate_error_level="debug", verbose=False
    )
    # Assert
    assert result.valid


def test_pie_with_legend_outside_the_axes_reproduces(tmp_path):
    # Arrange
    import figrecipe as fr

    fig, ax = _pie()
    ax.legend(["a", "b", "c"], loc="center left", bbox_to_anchor=(1.0, 0.5))
    # Act
    _i, _y, result = fr.save(
        fig, tmp_path / "pie.png", validate_error_level="debug", verbose=False
    )
    # Assert
    assert result.valid
