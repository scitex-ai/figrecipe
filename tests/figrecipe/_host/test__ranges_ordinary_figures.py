"""Ordinary figures are drawn, saved, opened, edited and saved in a host.

Large numbers in them are data, positions, limits, dates and identifiers. None
of them decides how long a drawing takes.
"""

import datetime as dt
import functools
import json
import os
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, Polygon, Rectangle

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._project_files import project_files
from figrecipe._host._ranges import check_argument
from figrecipe._host._work import check_call

pd = pytest.importorskip("pandas")
pytest.importorskip("seaborn")

R = np.random.default_rng(0)
M = 1e6
YEARS = list(range(1950, 2026))
DAYS = [dt.datetime(2020, 1, 1) + dt.timedelta(days=i) for i in range(400)]
big = R.normal(5 * M, M, 500)
im = R.normal(0, 1, (60, 80))


def df(n):
    return pd.DataFrame(
        {
            "x": R.normal(size=n),
            "y": R.normal(size=n),
            "g": R.choice(["a", "b"], n),
            "year": R.integers(2015, 2024, n),
            "money": R.normal(3 * M, M, n),
        }
    )


def SB(a, name):
    return functools.partial(getattr(fr.sns, name), ax=a)


F = {
    "years": lambda a: (
        a.plot(YEARS, [y * 1e5 for y in YEARS], id="l"),
        a.set_xticks(YEARS[::5]),
    ),
    "dates+span": lambda a: (
        a.plot(DAYS, range(400)),
        a.axvspan(DAYS[10], DAYS[50], alpha=0.2),
        a.axvline(DAYS[100]),
        a.set_xlim(DAYS[0], DAYS[-1]),
    ),
    "set(yticks)": lambda a: (
        a.plot([1, 2], [0, 2 * M]),
        a.set(yticks=[0, M, 2 * M], ylim=(0, 2.5 * M)),
    ),
    "set(xticks) neg": lambda a: (a.plot([-M, M], [1, 2]), a.set(xticks=[-M, 0, M])),
    "set_yticks labels": lambda a: (
        a.plot([1, 2], [0, 2 * M]),
        a.set_yticks([0, M, 2 * M], labels=["0", "1M", "2M"]),
    ),
    "set_ybound": lambda a: (
        a.plot([1, 2], [0, 2 * M]),
        a.set_ybound(lower=-M, upper=3 * M),
    ),
    "stairs edges": lambda a: a.stairs([1, 2, 3], edges=[0, M, 2 * M, 3 * M]),
    "arrow data units": lambda a: (
        a.set_xlim(0, 5 * M),
        a.set_ylim(0, 5 * M),
        a.arrow(
            M,
            M,
            2 * M,
            2 * M,
            head_width=2e5,
            head_length=2e5,
            length_includes_head=True,
        ),
    ),
    "annotate": lambda a: (
        a.plot([0, M], [0, M]),
        a.annotate(
            "peak",
            xy=(M, M),
            xytext=(M / 2, M / 3),
            arrowprops=dict(arrowstyle="->", shrinkA=5, connectionstyle="arc3,rad=0.2"),
        ),
    ),
    "hist bins edges": lambda a: a.hist(
        big, bins=list(np.linspace(0, 1e7, 41)), range=(0, 1e7), edgecolor="k"
    ),
    "hist auto": lambda a: a.hist(R.lognormal(0, 1.5, 5000), bins="auto"),
    "hist weights": lambda a: a.hist(big, bins=30, weights=np.full(500, 3e5)),
    "log axes": lambda a: (
        a.loglog([1, 10, 1e9], [1e-12, 1, 1e12]),
        a.set_xscale("log", base=2),
    ),
    "symlog": lambda a: (a.plot([-1e9, 0, 1e9]), a.set_yscale("symlog", linthresh=1e6)),
    "scatter 200k": lambda a: a.scatter(
        R.normal(size=200_000), R.normal(size=200_000), s=2, alpha=0.3
    ),
    "scatter sizes+c": lambda a: a.scatter(
        big, big, s=big / 1e5, c=big, cmap="viridis", vmin=2 * M, vmax=8 * M
    ),
    "imshow extent": lambda a: a.imshow(
        im, extent=[0, 5 * M, -3 * M, 0], vmin=-1e7, vmax=1e7, aspect="auto"
    ),
    "pcolormesh": lambda a: a.pcolormesh(
        np.arange(81) * 1e5, np.arange(61) * 1e5, im * 1e7
    ),
    "contour levels big": lambda a: a.contour(im * 1e7, levels=[-1e7, 0, 1e7]),
    "contourf levels 20": lambda a: a.contourf(im, levels=20),
    "bar negative": lambda a: a.bar(
        ["a", "b"], [-3 * M, 4 * M], bottom=2e5, yerr=[2e5, 3e5], capsize=3
    ),
    "barh": lambda a: a.barh(
        y=[1, 2], width=[3 * M, 4 * M], left=[M, M], height=0.5, xerr=3e5
    ),
    "errorbar kw": lambda a: a.errorbar(
        x=[1, 2], y=[M, 2 * M], yerr=[[2e5, 2e5], [3e5, 1e5]], fmt="o", capsize=2
    ),
    "fill where": lambda a: a.fill_between(
        range(400), y1=np.arange(400) * 1e5, y2=2 * M, where=np.arange(400) > 9
    ),
    "hlines": lambda a: a.hlines(y=[M, 2 * M], xmin=-M, xmax=[M, 3 * M]),
    "eventplot": lambda a: a.eventplot(
        [big, big * 2], lineoffsets=[1e6, 2e6], linelengths=5e5
    ),
    "broken_barh": lambda a: a.broken_barh([(M, M), (3 * M, M)], (2 * M, 5e5)),
    "boxplot": lambda a: a.boxplot(
        [big, big * 2],
        positions=[2000000, 2100000],
        widths=30000,
        whis=1.5,
        notch=True,
        bootstrap=1000,
    ),
    "violin": lambda a: a.violinplot(
        [big, big * 2], positions=[2020, 2024], widths=2, points=200, showmedians=True
    ),
    "hexbin": lambda a: a.hexbin(
        big, big, gridsize=40, extent=(0, 1e7, 0, 1e7), mincnt=1
    ),
    "hist2d": lambda a: a.hist2d(
        big, big, bins=[60, 80], range=[[0, 1e7], [0, 1e7]], cmin=1
    ),
    "quiver": lambda a: a.quiver([0, M], [0, M], [M, 2 * M], [M, M], scale=2e7),
    "streamplot": lambda a: a.streamplot(
        np.linspace(0, M, 20),
        np.linspace(0, M, 20),
        np.ones((20, 20)) * M,
        np.ones((20, 20)),
        density=1.5,
    ),
    "specgram": lambda a: a.specgram(
        R.normal(size=200_000), NFFT=1024, Fs=1_000_000, noverlap=900
    ),
    "specgram 1-step": lambda a: a.specgram(
        R.normal(size=100_000), NFFT=256, Fs=250, noverlap=250
    ),
    "psd": lambda a: a.psd(R.normal(size=100_000), NFFT=4096, Fs=48_000, pad_to=8192),
    "xcorr": lambda a: a.xcorr(R.normal(size=5000), R.normal(size=5000), maxlags=200),
    "text far": lambda a: (
        a.plot([0, 5 * M], [0, 1]),
        a.text(x=3 * M, y=0.5, s="here", fontsize=8, rotation=90),
    ),
    "axline": lambda a: (
        a.plot([0, M], [0, M]),
        a.axline(xy1=(0, 0), slope=1),
        a.axhline(y=5e5, linestyle=(0, (5, 10))),
    ),
    "plot styles": lambda a: a.plot(
        [0, 1],
        [0, 1],
        dashes=[4, 2],
        marker="o",
        markersize=12,
        markevery=1,
        linewidth=0.1,
        zorder=10,
    ),
    "circle patch": lambda a: (
        a.add_patch(Circle((2 * M, 2 * M), radius=M)),
        a.add_patch(Rectangle((0, 0), M, M, angle=10)),
        a.add_patch(Ellipse((M, M), 3e5, 6e5)),
        a.set_xlim(0, 4 * M),
        a.set_ylim(0, 4 * M),
    ),
    "polygon patch": lambda a: (
        a.add_patch(Polygon([(0, 0), (M, 0), (M, M)])),
        a.set_xlim(0, 2 * M),
        a.set_ylim(0, 2 * M),
    ),
    "table+pie": lambda a: a.pie(
        [3 * M, 4 * M], labels=["a", "b"], autopct="%.0f%%", startangle=90, radius=1
    ),
    "stem": lambda a: a.stem([M, 2 * M], [M, 2 * M], bottom=2e5),
    "step post": lambda a: a.step(YEARS, [y**3 for y in YEARS], where="post"),
    "stackplot": lambda a: a.stackplot(
        YEARS, np.ones((3, 76)) * M, baseline="zero", labels=list("abc")
    ),
    "many ticks": lambda a: (
        a.plot(range(300)),
        a.set_xticks(list(range(300))),
        a.set_xticklabels([str(i) for i in range(300)], fontsize=2),
    ),
    "ticklabel_format": lambda a: (
        a.plot([5 * M, 6 * M]),
        a.ticklabel_format(style="sci", axis="y", scilimits=(-2, 2), useOffset=5 * M),
    ),
    "legend": lambda a: (
        a.plot([1, 2], label="x"),
        a.legend(
            loc="upper left",
            bbox_to_anchor=(1.02, 1),
            markerscale=2,
            ncol=2,
            fontsize=6,
            handlelength=3,
        ),
    ),
    "nan inf": lambda a: a.plot([1, np.nan, 3], [np.nan, 2, 3e300]),
    "patent ids": lambda a: a.plot(["10234567", "10234568"], [1, 2]),
}

S = {
    "sns kde2d 3000": lambda a: SB(a, "kdeplot")(data=df(3000), x="x", y="y"),
    "sns kde2d 20000 fill": lambda a: SB(a, "kdeplot")(
        data=df(20000), x="x", y="y", fill=True
    ),
    "sns kde2d hue 1000": lambda a: SB(a, "kdeplot")(
        data=df(1000), x="x", y="y", hue="g"
    ),
    "sns kde1d 50000": lambda a: SB(a, "kdeplot")(data=df(50000), x="money", hue="g"),
    "sns hist kde": lambda a: SB(a, "histplot")(
        data=df(2000), x="money", bins=40, kde=True
    ),
    "sns hist binwidth": lambda a: SB(a, "histplot")(
        data=df(2000), x="money", binwidth=2e5
    ),
    "sns box year": lambda a: SB(a, "boxplot")(
        data=df(2000), x="year", y="money", order=[2015, 2016, 2017]
    ),
    "sns bar": lambda a: SB(a, "barplot")(
        data=df(500),
        x="year",
        y="money",
        errorbar=("ci", 95),
        n_boot=1000,
        seed=20260101,
    ),
    "sns violin": lambda a: SB(a, "violinplot")(data=df(5000), x="g", y="money"),
    "sns reg": lambda a: SB(a, "regplot")(data=df(3000), x="x", y="money", order=2),
    "sns strip": lambda a: SB(a, "stripplot")(data=df(500), x="g", y="money", size=3),
    "sns scatter size": lambda a: SB(a, "scatterplot")(
        data=df(500), x="x", y="money", size="money", sizes=(10, 200)
    ),
    "sns line": lambda a: SB(a, "lineplot")(
        data=df(1000), x="year", y="money", hue="g"
    ),
}

X = {
    "line collection": lambda a: (
        a.add_collection(LineCollection([[(0, 0), (M, M)], [(0, M), (M, 0)]])),
        a.set_xlim(0, M),
        a.set_ylim(0, M),
    ),
    "add_line": lambda a: (
        a.add_line(Line2D([0, M], [0, M])),
        a.set_xlim(0, M),
        a.set_ylim(0, M),
    ),
    "fancy arrow patch": lambda a: (
        a.add_patch(FancyArrowPatch((0, 0), (M, M), mutation_scale=15)),
        a.set_xlim(0, 2 * M),
        a.set_ylim(0, 2 * M),
    ),
    "stairs small": lambda a: a.stairs([1, 2, 3], edges=[0, 1, 2, 3]),
    "stairs dates": lambda a: a.stairs([1, 2, 3], edges=[20000, 20001, 20002, 20003]),
    "violin small": lambda a: a.violinplot([big / M, big / M * 2], positions=[1, 2]),
    "neg ticks small": lambda a: (a.plot([-1, 1], [1, 2]), a.set(xticks=[-1, 0, 1])),
    "sns size_norm": lambda a: fr.sns.scatterplot(
        data=df(200), x="x", y="money", size="money", size_norm=(M, 5 * M), ax=a
    ),
    "sns ids order": lambda a: fr.sns.barplot(
        data=pd.DataFrame({"id": [1000001, 1000002] * 5, "v": range(10)}),
        x="id",
        y="v",
        order=[1000002, 1000001],
        hue="id",
        hue_order=[1000001, 1000002],
        ax=a,
    ),
    "sns swarm": lambda a: fr.sns.swarmplot(data=df(300), x="g", y="y", size=3, ax=a),
    "stx raster": lambda a: a.stx_raster([big[:50], big[50:90]]),
    "stx rectangle": lambda a: (a.stx_rectangle(0, 0, 3 * M, M), a.set_xlim(0, 4 * M)),
    "text dict fontdict": lambda a: a.set_title("T", fontdict={"fontsize": 9}, pad=12),
    "secondary": lambda a: (
        a.plot([0, M], [0, M]),
        a.bar_label(a.bar([M], [M]), padding=3, fmt="%.0f"),
    ),
    "psd 1M samples": lambda a: a.psd(R.normal(size=1_000_000), NFFT=1024, Fs=1e9),
    "specgram 1h ecg": lambda a: a.specgram(
        R.normal(size=900_000), NFFT=512, Fs=250, noverlap=256
    ),
    "hist 1M": lambda a: a.hist(R.normal(size=1_000_000), bins=200),
}

FIGURES = {**F, **S, **X}


@pytest.fixture
def in_a_host():
    before = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"
    try:
        yield
    finally:
        os.environ.pop("FIGRECIPE_HOSTED")
        os.environ.update({} if before is None else {"FIGRECIPE_HOSTED": before})
        plt.close("all")


def _edited_title(recipe, figure):
    """Change the title as the editor does; what the server answers."""
    django = pytest.importorskip("django")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()
    from django.test import RequestFactory

    from figrecipe._django.handlers.axis import handle_update_label
    from figrecipe._django.services import EditorState

    request = RequestFactory().post(
        "/update_label",
        json.dumps({"label_type": "title", "text": "Edited", "ax_index": 0}),
        content_type="application/json",
    )
    answer = handle_update_label(request, EditorState(fig=figure, recipe_path=recipe))
    return answer.status_code, json.loads(answer.content)["saved"]


def _through_the_editor(folder, build):
    """Draw, save, open, edit and save, open again: what got lost or refused."""
    image = folder / "figure.png"
    with project_files(folder), warnings.catch_warnings(record=True) as found:
        warnings.simplefilter("always")
        try:
            fig, ax = fr.subplots()
            build(ax)
            fr.save(fig, image, validate=False, verbose=False)  # stx-allow: STX-FM019
            opened, _ = fr.reproduce(image.with_suffix(".yaml"))
            answer = _edited_title(image.with_suffix(".yaml"), opened)
            fr.reproduce(image.with_suffix(".yaml"))
        except HostRefusal as refusal:
            return f"refused: {refusal}"
    lost = [str(w.message) for w in found if "Failed to replay" in str(w.message)]
    return lost or answer


@pytest.fixture
def no_hurry():
    """These figures take seconds, but the machine may be running many tests."""
    before = os.environ.get("FIGRECIPE_MAX_DRAW_SECONDS")
    os.environ["FIGRECIPE_MAX_DRAW_SECONDS"] = "600"
    try:
        yield
    finally:
        os.environ.pop("FIGRECIPE_MAX_DRAW_SECONDS")
        if before is not None:
            os.environ["FIGRECIPE_MAX_DRAW_SECONDS"] = before


@pytest.mark.parametrize("name", FIGURES)
def test_an_ordinary_figure_passes_through_the_editor(
    tmp_path, in_a_host, no_hurry, name
):
    # Arrange
    build = FIGURES[name]
    # Act
    result = _through_the_editor(tmp_path, build)
    # Assert
    assert result == (200, True)


@pytest.mark.parametrize(
    "name",
    "a_new_setting ends head_length hue_order lower offsets paths radius size_norm "
    "size_order style_order upper verts xbound xticks xy ybound yticks".split(),
)
def test_a_number_under_an_unlisted_name_is_not_judged(in_a_host, name):
    # Arrange
    values = [5e6, -3e9, [1_000_001, 1_000_002], np.array([1e12, 0.0])]
    # Act
    refused = [check_argument(name, value) for value in values]
    # Assert
    assert refused == [None] * 4


@pytest.mark.parametrize("points", [2000, 3000, 10_000, 20_000])
def test_a_density_with_the_default_grid_is_drawn(in_a_host, points):
    # Arrange
    data = {"x": np.zeros(points), "y": np.zeros(points)}
    # Act
    refused = check_call("sns.kdeplot", [], data)
    # Assert
    assert refused is None


class Data(int):
    """That many values of data."""


def _filled(value):
    return np.zeros(int(value)) if isinstance(value, Data) else value


@pytest.mark.parametrize(
    "call, told",
    [
        (
            ("specgram", [Data(1000)], {"NFFT": 2, "noverlap": 1, "pad_to": 10**7}),
            "'pad_to'",
        ),
        (
            ("specgram", [Data(1000), 2, 2, 0, None, None, 1, None, None, 10**7], {}),
            "'pad_to'",
        ),
        (("boxplot", [Data(1000)], {"bootstrap": 10**9}), "'bootstrap'"),
        (("boxplot", [Data(1000)], {"bootstrap": 10**5}), "'bootstrap'"),
        (("plot", [Data(10**6)], {"markersize": 40}), "'markersize'"),
        (("text", [0, 0, "a" * 19_000], {"fontsize": 400}), "'fontsize'"),
        (("hist2d", [Data(10), Data(10)], {"bins": 40_000}), "'bins'"),
        (("hist", [Data(10)], {"bins": 10**9}), "'bins'"),
        (("kdeplot", [Data(10**7)], {"gridsize": 1000}), "'gridsize' set to 1,000"),
        (("sns.kdeplot", [], {"x": Data(10**6), "y": Data(10**6)}), "1,000,000 points"),
        (("plot", [Data(10)], {"dashes": [1e-9, 1e-9]}), "'dashes'"),
        (("plot", [Data(10)], {"linestyle": (0, [1e-9, 1e-9])}), "'linestyle'"),
        (("bar", [Data(10), Data(10)], {"hatch": "/" * 99}), "'hatch' set to 99 signs"),
        (("imshow", [Data(100)], {"filterrad": float("nan")}), "'filterrad'"),
    ],
)
def test_what_a_refusal_names(in_a_host, call, told):
    # Arrange
    function, args, kwargs = call
    args = [_filled(value) for value in args]
    kwargs = {name: _filled(value) for name, value in kwargs.items()}
    # Act
    # Assert
    with pytest.raises(HostRefusal, match=told):
        check_call(function, args, kwargs)


# EOF
