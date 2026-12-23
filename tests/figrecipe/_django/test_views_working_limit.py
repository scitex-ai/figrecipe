"""A figure that takes too long is answered with a message, and opened afresh."""

import os
import time

import figrecipe as fr
import matplotlib.pyplot as plt
import pytest

django = pytest.importorskip("django")


@pytest.fixture
def stopped(tmp_path):
    """The answer to an edit at the limit, and the next answer for the figure."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()
    from django.test import RequestFactory, override_settings
    from figrecipe._django import views
    from figrecipe._django.services import _editor_cache
    from figrecipe._host._project_files import project_files

    fig, ax = fr.subplots()
    ax.plot([0, 1], [0, 1], id="line")
    fr.save(
        fig, tmp_path / "p.png", validate=False, verbose=False
    )  # stx-allow: STX-FM019
    recipe = {"recipe": str(tmp_path / "p.yaml")}
    before = {
        name: os.environ.get(name)
        for name in ("FIGRECIPE_HOSTED", "FIGRECIPE_MAX_DRAW_SECONDS")
    }

    def preview():
        with project_files(tmp_path):
            return views._dispatch(RequestFactory().get("/preview", recipe), "preview")

    def slow_figure():
        """The open figure now draws for a long time."""
        editor = max(_editor_cache.values(), key=lambda kept: kept[1])[0]
        editor.fig.get_axes()[0].add_artist(Slow())

    class Slow(plt.Line2D):
        def __init__(self):
            super().__init__([0], [0])

        def draw(self, renderer):
            end = time.time() + 30
            while time.time() < end:
                pass

    try:
        with override_settings(FIGRECIPE_MAX_DRAW_SECONDS=1.0):
            preview()
            os.environ["FIGRECIPE_HOSTED"] = "1"
            slow_figure()
            first = preview()
        yield first, preview()
    finally:
        for name, value in before.items():
            os.environ.pop(name, None)
            os.environ.update({} if value is None else {name: value})
        plt.close("all")


def test_the_person_reads_that_the_figure_took_too_long(stopped):
    # Arrange
    first, _ = stopped
    # Act
    text = first.content.decode()
    # Assert
    assert (first.status_code, "longer than 1 seconds" in text) == (400, True)


def test_the_figure_opens_again_afterwards(stopped):
    # Arrange
    _, second = stopped
    # Act
    status = second.status_code
    # Assert
    assert status == 200


# EOF
