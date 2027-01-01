"""Replay Matplotlib calls that refer to DataFrame columns by name."""

import warnings
from datetime import timedelta, timezone

import matplotlib.pyplot as plt
import pandas as pd
import pytest
import yaml
from matplotlib import MatplotlibDeprecationWarning
from matplotlib import __version__ as matplotlib_version
from packaging.version import Version

import figrecipe as fr
from figrecipe._quality._validator import validate_recipe


@pytest.fixture
def figure():
    fig, ax = fr.subplots()
    yield fig, ax
    plt.close(fig.fig)


@pytest.fixture
def table():
    return pd.DataFrame(
        {
            "time": [0, 1, 2],
            "voltage": [1, 3, 2],
            "site": ["east", "north", "west"],
            "day": pd.date_range("2026-01-01", periods=3),
            "unused": ["sample A", "sample B", "sample C"],
        }
    )


@pytest.mark.parametrize("column", ["time", "site", "day"])
def test_named_dataframe_line_replays_exactly(column, table, figure, tmp_path):
    # Arrange
    fig, ax = figure
    ax.plot(column, "voltage", "o-", data=table)
    ax.legend()
    fr.save(fig, tmp_path / "line.png", validate=False)

    # Act
    result = validate_recipe(fig, tmp_path / "line.yaml")

    # Assert
    assert result.mse == 0


@pytest.mark.parametrize(
    ("args", "kwargs"),
    [
        ((), {"x": "time", "y": "voltage", "s": "size"}),
        (("time", "voltage", "size"), {}),
    ],
    ids=["keyword", "positional"],
)
def test_named_dataframe_scatter_replays_exactly(args, kwargs, table, figure, tmp_path):
    # Arrange
    fig, ax = figure
    table["size"] = [10, 30, 50]
    ax.scatter(*args, data=table, **kwargs)
    fr.save(fig, tmp_path / "scatter.png", validate=False)

    # Act
    result = validate_recipe(fig, tmp_path / "scatter.yaml")

    # Assert
    assert result.mse == 0


def test_named_dataframe_recipe_contains_only_referenced_columns(
    table, figure, tmp_path
):
    # Arrange
    fig, ax = figure
    ax.plot("time", "voltage", data=table)
    fr.save(fig, tmp_path / "line.png", validate=False)

    # Act
    recipe = yaml.safe_load((tmp_path / "line.yaml").read_text())
    data = recipe["axes"]["r0c0"]["calls"][0]["kwargs"]["data"]

    # Assert
    assert data == {"time": [0, 1, 2], "voltage": [1, 3, 2]}


def test_scatter_label_matching_a_column_does_not_store_the_column(
    table, figure, tmp_path
):
    # Arrange
    fig, ax = figure
    ax.scatter(x="time", y="voltage", label="unused", data=table)
    fr.save(fig, tmp_path / "scatter.png", validate=False)

    # Act
    recipe = yaml.safe_load((tmp_path / "scatter.yaml").read_text())
    data = recipe["axes"]["r0c0"]["calls"][0]["kwargs"]["data"]

    # Assert
    assert "unused" not in data


@pytest.mark.parametrize("plot", ["plot", "scatter"])
@pytest.mark.parametrize(
    "zone",
    [
        "America/New_York",
        "dateutil/America/New_York",
        timezone(timedelta(hours=5, minutes=30), "Local Time"),
    ],
    ids=["iana", "dateutil", "named-fixed-offset"],
)
def test_named_zoned_dates_replay_exactly(plot, zone, figure, tmp_path):
    # Arrange
    fig, ax = figure
    dates = pd.date_range("2026-03-07 00:00", periods=8, freq="12h", tz=zone)
    table = pd.DataFrame({"time": dates, "voltage": range(len(dates))})
    table.loc[0, "time"] += pd.Timedelta(microseconds=1)
    getattr(ax, plot)("time", "voltage", data=table)

    # Act
    fr.save(fig, tmp_path / "zoned.png", validate=False)
    result = validate_recipe(fig, tmp_path / "zoned.yaml")

    # Assert
    assert result.mse == 0


@pytest.fixture(
    params=[
        pytest.param(("bar", {"x": "site", "height": "value"}), id="vertical"),
        pytest.param(("barh", {"y": "site", "width": "value"}), id="horizontal"),
    ],
)
def named_bar_recipe(request, figure, tmp_path):
    method, coordinates = request.param
    fig, ax = figure
    table = pd.DataFrame(
        {
            "site": ["east", "north", "west"],
            "value": [1, 3, 2],
            "fill": ["red", "green", "blue"],
            "unused": ["sample A", "sample B", "sample C"],
        }
    )
    getattr(ax, method)(**coordinates, color="fill", data=table)
    fr.save(fig, tmp_path / "bar.png", validate=False)
    return fig, tmp_path / "bar.yaml"


def test_named_dataframe_bars_replay_exactly(named_bar_recipe):
    # Arrange
    fig, path = named_bar_recipe
    # Act
    result = validate_recipe(fig, path)
    # Assert
    assert result.mse == 0


def test_named_dataframe_bars_store_only_selected_columns(named_bar_recipe):
    # Arrange
    _, path = named_bar_recipe
    # Act
    recipe = yaml.safe_load(path.read_text())
    data = recipe["axes"]["r0c0"]["calls"][0]["kwargs"]["data"]
    # Assert
    assert data == {
        "site": ["east", "north", "west"],
        "value": [1, 3, 2],
        "fill": ["red", "green", "blue"],
    }


_HIST_CALLS = [
    pytest.param((("value", 4), {"weights": "mass"}), id="positional-samples"),
    pytest.param(
        ((), {"x": "value", "bins": 4, "weights": "mass"}), id="keyword-samples"
    ),
]
if Version(matplotlib_version).release[:2] < (3, 12):
    # Matplotlib 3.12 makes weights keyword-only.
    _HIST_CALLS.append(
        pytest.param((("value", 4, None, False, "mass"), {}), id="positional-weights")
    )


@pytest.fixture(params=_HIST_CALLS)
def named_hist_recipe(request, figure, tmp_path):
    args, kwargs = request.param
    fig, ax = figure
    table = pd.DataFrame(
        {
            "value": [0, 1, 1, 2, 3],
            "mass": [2, 1, 3, 1, 2],
            "Sample": ["unused A", "unused B", "unused C", "unused D", "unused E"],
        }
    )
    ax.hist(*args, **kwargs, label="Sample", data=table)
    ax.legend()

    fr.save(fig, tmp_path / "hist.png", validate=False)
    return fig, tmp_path / "hist.yaml"


def test_named_dataframe_histogram_replays_exactly(named_hist_recipe):
    # Arrange
    fig, path = named_hist_recipe
    # Act
    result = validate_recipe(fig, path)
    # Assert
    assert result.mse == 0


def test_named_dataframe_histogram_stores_only_samples_and_weights(named_hist_recipe):
    # Arrange
    _, path = named_hist_recipe
    # Act
    recipe = yaml.safe_load(path.read_text())
    data = recipe["axes"]["r0c0"]["calls"][0]["kwargs"]["data"]
    # Assert
    assert data == {"value": [0, 1, 1, 2, 3], "mass": [2, 1, 3, 1, 2]}


def test_legacy_histogram_replays_without_passing_deprecated_positionals(
    figure, tmp_path
):
    # Arrange
    fig, ax = figure
    table = pd.DataFrame({"values": [0, 1, 1, 2, 3], "mass": [2, 1, 3, 1, 2]})
    legacy = {
        "range": (0, 4),
        "density": True,
        "weights": "mass",
        "cumulative": True,
        "bottom": 0.25,
        "histtype": "stepfilled",
        "align": "mid",
        "orientation": "horizontal",
    }
    ax.hist("values", 4, data=table, **legacy)
    fr.save(fig, tmp_path / "legacy.png", validate=False)
    path = tmp_path / "legacy.yaml"
    recipe = yaml.safe_load(path.read_text())
    call = recipe["axes"]["r0c0"]["calls"][0]
    for name, value in legacy.items():
        call["kwargs"].pop(name, None)
        call["args"].append({"name": name, "data": value})
    path.write_text(yaml.safe_dump(recipe))

    # Act
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "error",
            message="Passing the range parameter",
            category=MatplotlibDeprecationWarning,
        )
        result = validate_recipe(fig, path)

    # Assert
    assert result.mse == 0


@pytest.fixture(
    params=[
        pytest.param(
            (
                ("errorbar", ("time", "voltage", "spread"), {"xerr": "spread"}),
                {"time", "voltage", "spread"},
            ),
            id="errorbar",
        ),
        pytest.param(
            (
                ("fill_between", ("time", "voltage"), {"y2": "lower", "where": "mask"}),
                {"time", "voltage", "lower", "mask"},
            ),
            id="fill-between",
        ),
        pytest.param(
            (
                (
                    "fill_betweenx",
                    (),
                    {"y": "time", "x1": "voltage", "x2": "lower", "where": "mask"},
                ),
                {"time", "voltage", "lower", "mask"},
            ),
            id="fill-betweenx",
        ),
    ],
)
def named_uncertainty_recipe(request, figure, table, tmp_path):
    (method, args, kwargs), expected_columns = request.param
    fig, ax = figure
    table["spread"] = [0.1, 0.2, 0.4]
    table["lower"] = [0.5, 1.5, 1.0]
    table["mask"] = [True, True, False]
    getattr(ax, method)(*args, label="unused", data=table, **kwargs)
    ax.legend()
    fr.save(fig, tmp_path / "uncertainty.png", validate=False)
    return fig, tmp_path / "uncertainty.yaml", expected_columns


def test_named_dataframe_uncertainty_replays_exactly(named_uncertainty_recipe):
    # Arrange
    fig, path, _ = named_uncertainty_recipe
    # Act
    result = validate_recipe(fig, path)
    # Assert
    assert result.mse == 0


def test_named_dataframe_uncertainty_stores_only_selected_columns(
    named_uncertainty_recipe,
):
    # Arrange
    _, path, expected_columns = named_uncertainty_recipe
    # Act
    recipe = yaml.safe_load(path.read_text())
    data = recipe["axes"]["r0c0"]["calls"][0]["kwargs"]["data"]
    # Assert
    assert set(data) == expected_columns
