"""Replay Matplotlib calls that refer to DataFrame columns by name."""

from datetime import timedelta, timezone

import matplotlib.pyplot as plt
import pandas as pd
import pytest
import yaml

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


@pytest.mark.parametrize(
    ("method", "coordinates"),
    [
        ("bar", {"x": "site", "height": "value"}),
        ("barh", {"y": "site", "width": "value"}),
    ],
)
def test_named_dataframe_bars_replay_exactly(method, coordinates, figure, tmp_path):
    # Arrange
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

    # Act
    fr.save(fig, tmp_path / "bar.png", validate=False)
    recipe = yaml.safe_load((tmp_path / "bar.yaml").read_text())
    result = validate_recipe(fig, tmp_path / "bar.yaml")

    # Assert
    data = recipe["axes"]["r0c0"]["calls"][0]["kwargs"]["data"]
    assert data == {
        "site": ["east", "north", "west"],
        "value": [1, 3, 2],
        "fill": ["red", "green", "blue"],
    }
    assert result.mse == 0
