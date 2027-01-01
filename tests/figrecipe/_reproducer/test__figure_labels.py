"""Figure-wide titles, labels and annotations survive CLI replay."""

import pytest
from click.testing import CliRunner
from matplotlib import pyplot as plt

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
