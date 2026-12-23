"""In a host one figure may not ask for an endless amount of work."""

import json
import os
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from ruamel.yaml import YAML

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._limits import check_amount
from figrecipe._host._project_files import project_files
from figrecipe._host._ranges import check_setting
from figrecipe._host._work import check_call


@pytest.fixture
def in_a_host():
    before = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"
    try:
        yield
    finally:
        os.environ.pop("FIGRECIPE_HOSTED")
        os.environ.update({} if before is None else {"FIGRECIPE_HOSTED": before})


def message(path):
    """What the person reads instead of a figure."""
    try:
        fr.reproduce(path)
    except ValueError as refusal:
        return str(refusal)
    return "drawn"


@pytest.fixture
def project(tmp_path, in_a_host):
    """A figure of a hosted project, and how to change its recipe."""
    with project_files(tmp_path):
        fig, ax = fr.subplots()
        ax.plot([0, 1, 2], [0, 1, 4], id="line")
        fr.save(  # stx-allow: STX-FM019
            fig, tmp_path / "p.png", validate=False, verbose=False
        )

        def changed(change):
            data = YAML(typ="safe").load((tmp_path / "p.yaml").read_text())
            change(data)
            path = tmp_path / "changed.yaml"
            path.write_text(json.dumps(data))
            return path

        yield changed
    plt.close("all")


def _panel(data):
    return next(iter(data["axes"].values()))


def _add_call(function, args, **kwargs):
    def change(data):
        named = [{"name": f"a{i}", "data": value} for i, value in enumerate(args)]
        _panel(data)["calls"].append(
            {"id": "more", "function": function, "args": named, "kwargs": kwargs}
        )

    return change


def _add_setting(name, value):
    def change(data):
        data["figure"].setdefault("rcparams", {})[name] = value

    return change


def _add_panel(name):
    def change(data):
        data["axes"][name] = {"calls": []}
        data["figure"].pop("mm_layout", None)

    return change


SIGNAL = [float(number % 7) for number in range(1000)]
TEETH = "sawtooth,tooth_size=1e-9"


def _claim_arrays(number):
    def change(data):
        _panel(data)["calls"][0]["args"][0].update(
            _is_array_list=True, _n_arrays=number
        )

    return change


@pytest.mark.parametrize(
    "change, told",
    [
        (_add_panel("r60c60"), "61 x 61 panels"),
        (_add_panel("r2000c2000"), "2,001 x 2,001 panels"),
        (_add_setting("xtick.minor.ndivs", 100_000_000), "xtick.minor.ndivs"),
        (_add_setting("hist.bins", 2_000_000_000), "hist.bins"),
        (_add_setting("font.size", 20_000), "font.size"),
        (_add_setting("image.lut", 10**9), "image.lut"),
        (_add_setting("path.sketch", [1, 1e-6, 1e-6]), "path.sketch"),
        (_add_setting("lines.dashed_pattern", [1e-6, 1e-6]), "dashes"),
        (_add_call("plot", [[1, 2], [1, 2]], marker="o", markersize=1e6), "markersize"),
        (_add_call("plot", [[1, 2], [1, 2]], linewidth=1e9), "linewidth"),
        (_add_call("scatter", [[1], [1]], s=1e12), "'s' set to 1e+12"),
        (_add_call("contour", [[[1, 2], [3, 4]]], levels=1_000_000), "levels"),
        (_add_call("contour", [[[1, 2], [3, 4]], 1_000_000]), "levels"),
        (_add_call("hist", [[1, 2, 3]], bins=2_000_000_000), "bins"),
        (_add_call("hist", [[1, 2, 3], 2_000_000_000]), "bins"),
        (_add_call("hist", [[0, 1, 2, 3, 1e12]], bins="fd"), "bins"),
        (_add_call("hist2d", [[1, 2], [1, 2]], bins=40_000), "cells"),
        (_add_call("hexbin", [[1, 2], [1, 2]], gridsize=40_000), "gridsize"),
        (_add_call("bar", [[1], [1]], hatch="/" * 1000), "hatch"),
        (_add_call("text", [0.5, 0.5, "W"], fontsize=20_000), "fontsize"),
        (_add_call("text", [0.5, 0.5, "W" * 50_000]), "letters"),
        (_claim_arrays(10_000_000_000), "holds 1"),
        (_add_call("imshow", [[[1, 2], [3, 4]]], filterrad=1e4), "filterrad"),
        (_add_call("imshow", [[[1, 2], [3, 4]]], a_new_setting=1e6), "a_new_setting"),
        (_add_setting("image.a_new_setting", 1e6), "image.a_new_setting"),
        (_add_call("specgram", [SIGNAL], NFFT=2, noverlap=1, pad_to=10**6), "pad_to"),
        (_add_call("psd", [SIGNAL, 2], noverlap=1, pad_to=10**6), "pad_to"),
        (_add_call("boxplot", [SIGNAL], bootstrap=10**5, notch=True), "bootstrap"),
        (_add_call("violinplot", [SIGNAL * 20], points=10**5), "points"),
        (_add_call("plot", [[1, 2], [1, 2]], markevery=1e-12), "markevery"),
        (_add_call("plot", [[1, 2], [1, 2]], sketch_params=[1, 1e-6, 1]), "sketch"),
        (_add_call("set_xscale", ["log"], base=1.0000001), "base"),
        (_add_call("text", [0, 0, "t"], bbox={"boxstyle": TEETH}), "tooth_size"),
        (_add_call("text", [0, 0, r"$a\hspace{1e7}b$"]), "hspace"),
        (
            _add_call("text", [0, 0, "W" * 15_000], fontsize=900),
            "'fontsize' set to 900",
        ),
        (_add_call("plot", [["a"] * 9000 + ["b" * 15_000]]), "values"),
    ],
)
def test_a_figure_that_asks_for_too_much_is_refused(project, change, told):
    # Arrange
    path = project(change)
    # Act
    answer = message(path)
    # Assert
    assert told in answer


def test_a_part_used_again_and_again_is_counted_each_time(project, tmp_path):
    # Arrange
    text = project(_add_call("text", [0.5, 0.5, "t"])).read_text()
    data = json.loads(text)
    lines = ["shared:", "- &a0 [1, 1]"]
    lines += [f"- &a{n} [*a{n - 1}, *a{n - 1}]" for n in range(1, 41)]
    path = tmp_path / "again.yaml"
    path.write_text("\n".join(lines) + "\n" + YAML_BODY.format(**_as_yaml(data)))
    # Act
    answer = message(path)
    # Assert
    assert "values" in answer


YAML_BODY = "figure: {figure}\naxes: {axes}\n"


def _as_yaml(data):
    return {key: json.dumps(data[key]) for key in ("figure", "axes")}


def test_a_part_that_contains_itself_is_refused(in_a_host):
    # Arrange
    part = []
    part.append(part)
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        check_amount({"axes": part})


def test_deep_nesting_is_refused(in_a_host):
    # Arrange
    part = {}
    for _ in range(300):
        part = {"axes": part}
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="deep"):
        check_amount(part)


@pytest.mark.parametrize(
    "name, value",
    [
        ("bins", 1000),
        ("bins", list(range(5000))),
        ("levels", 200),
        ("markersize", 40),
        ("linewidth", 30),
        ("s", 5000),
        ("fontsize", 72),
        ("filterrad", 4.0),
        ("fontsize", "xx-large"),
        ("xtick.minor.ndivs", 10),
        ("dashes", [4, 2, 1, 2]),
        ("linestyle", "--"),
        ("size", [1e9, 2e9]),
    ],
)
def test_real_values_pass(in_a_host, name, value):
    # Arrange
    # Act
    refused = check_setting(name, value)
    # Assert
    assert refused is None


def test_a_large_recording_passes(in_a_host):
    # Arrange
    signal = np.zeros(5_000_000)
    # Act
    refused = check_call("plot", [signal, signal], {"linewidth": 0.5})
    # Assert
    assert refused is None


def test_a_text_type_with_much_room_for_many_texts_is_refused(project):
    # Arrange
    def change(data):
        wide = {"name": "x", "data": ["a"] * 100_000, "dtype": "U10000"}
        _panel(data)["calls"][0]["args"][0] = wide

    path = project(change)
    # Act
    answer = message(path)
    # Assert
    assert "'dtype' set to 'U10000' for 100,000 texts" in answer


@pytest.mark.parametrize(
    "function, args, kwargs",
    [
        ("imshow", [np.zeros((500, 500))], {"interpolation": "lanczos", "vmax": 1e9}),
        ("hist", [np.arange(1e6)], {"bins": 200, "range": (0, 1e7), "alpha": 0.5}),
        (
            "specgram",
            [np.zeros(500_000)],
            {"NFFT": 1024, "Fs": 20_000, "noverlap": 512},
        ),
        (
            "violinplot",
            [[np.zeros(5000)] * 6],
            {"positions": [2020, 2021], "widths": 0.7},
        ),
        ("contourf", [np.zeros((300, 300))], {"levels": 50, "zorder": -10_000}),
        ("bar", [[2020, 2021], [3e9, 4e9]], {"width": 0.8, "bottom": 1e8}),
        ("text", [1e9, 2e9, "Total"], {"rotation": 270, "fontsize": 9}),
        ("set_xscale", ["log"], {"base": 2}),
        ("sns.kdeplot", [], {"x": np.zeros(2000), "y": np.zeros(2000), "levels": 10}),
        ("annotate", ["a"], {"xytext": (0, 5000), "arrowprops": {"shrinkA": 5}}),
        ("plot", [2020.0, 1e6, "o-"], {}),
        ("fill", [np.arange(2000, 2003), np.arange(3) * 1e6], {"alpha": 0.2}),
        (
            "plot",
            [np.arange(2000, 2030), "o-"],
            {"markevery": 50, "color": (0.1, 0.2, 0.3)},
        ),
    ],
)
def test_real_calls_pass(in_a_host, function, args, kwargs):
    # Arrange
    # Act
    refused = check_call(function, args, kwargs)
    # Assert
    assert refused is None


DAYS = np.array(["2020-01-01", "2024-06-30", "2026-12-24"], dtype="datetime64[D]")
RANGES_OF_DATA = {
    "years": [2020, 2021, 2026],
    "dates": DAYS,
    "days as numbers": [738_000.0, 739_500.0, 740_300.0],
    "large": [1e9, 2.5e9, 3e9],
    "negative": [-3e6, -2.0, -1e-9],
    "tiny": [1e-12, 1e-9, 1e-3],
}


def _ordinary_figure(plot, values):
    fig, ax = fr.subplots()
    first, last = values[0], values[-1]
    if plot == "plot":
        ax.plot(values, [1, 2, 3], "o-", id="p")
        ax.plot([1, 2, 3], values, id="q")
    elif plot == "scatter":
        ax.scatter(values, [1, 2, 3], 20, id="p")
        ax.scatter(x=[1, 2, 3], y=values, id="q")
    elif plot == "bar":
        ax.bar(values, [1, 2, 3], id="p")
        ax.barh([1, 2, 3], [3, 2, 1], left=5, id="q")
    elif plot == "imshow":
        first, last = (
            float(np.float64(v)) if not isinstance(v, np.datetime64) else i
            for i, v in enumerate((first, last))
        )
        ax.imshow(
            [[1, 2], [3, 4]],
            extent=(first, last, first, last),
            vmin=first,
            vmax=last,
            id="p",
        )
    elif plot == "text":
        ax.plot(values, values, id="p")
        ax.text(first, last, "Label")
        ax.annotate("Here", (first, last), xytext=(last, first))
    elif plot == "limits":
        ax.plot(values, values, id="p")
        ax.set_xlim(first, last)
        ax.set_ylim(bottom=first, top=last)
        ax.axvline(first)
        ax.axhspan(first, last)
    return fig


@pytest.mark.parametrize("values", RANGES_OF_DATA)
@pytest.mark.parametrize("plot", ["plot", "scatter", "bar", "imshow", "text", "limits"])
def test_data_is_never_too_large_or_too_small(tmp_path, in_a_host, plot, values):
    # Arrange
    with project_files(tmp_path):
        fig = _ordinary_figure(plot, RANGES_OF_DATA[values])
        fr.save(  # stx-allow: STX-FM019
            fig, tmp_path / "p.png", validate=False, verbose=False
        )
        # Act
        answer = message(tmp_path / "p.yaml")
    plt.close("all")
    # Assert
    assert answer == "drawn"


@pytest.mark.parametrize("scale", ["log", "symlog"])
@pytest.mark.parametrize("plot", ["plot", "scatter", "bar", "text", "limits"])
def test_logarithmic_axes_are_drawn(tmp_path, in_a_host, plot, scale):
    # Arrange
    with project_files(tmp_path):
        fig = _ordinary_figure(plot, [1e-6, 1.0, 1e9])
        for ax in fig.flat:
            ax.set_xscale(scale)
            ax.set_yscale(scale)
        fr.save(  # stx-allow: STX-FM019
            fig, tmp_path / "p.png", validate=False, verbose=False
        )
        # Act
        answer = message(tmp_path / "p.yaml")
    plt.close("all")
    # Assert
    assert answer == "drawn"


def test_the_results_of_a_test_are_not_settings(in_a_host):
    # Arrange
    stats = {"size": 5e6, "order": 300, "density": 1e4, "points": 1e9, "base": 1.0}
    # Act
    refused = check_call("plot", [[1, 2], [3, 4]], {"stats": stats})
    # Assert
    assert refused is None


def test_a_refusal_names_the_setting_its_value_and_the_range(in_a_host):
    # Arrange
    call = ("imshow", [np.zeros((2, 2))], {"filterrad": 500})
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="'filterrad' set to 500.*from 0 to 10"):
        check_call(*call)


def test_many_levels_of_a_large_field_are_refused(in_a_host):
    # Arrange
    field = np.zeros((1500, 1000))
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="'levels' set to 1,000"):
        check_call("contour", [field], {"levels": 1000})


def test_every_figure_of_the_gallery_passes(in_a_host):
    from figrecipe._django.handlers import gallery

    # Arrange
    folder = Path(gallery.__file__).parents[1] / "gallery_templates"
    paths = sorted(folder.glob("*.yaml"))
    # Act
    with project_files(folder):
        drawn = [fr.reproduce(path)[0] is not None for path in paths]
    plt.close("all")
    # Assert
    assert (len(paths) > 10, all(drawn)) == (True, True)


def test_a_researchers_own_computer_has_no_limits():
    # Arrange
    name, value = "markersize", 1e6
    # Act
    refused = check_setting(name, value)
    # Assert
    assert refused is None


# EOF
