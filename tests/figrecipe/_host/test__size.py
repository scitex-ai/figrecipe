"""A host draws pictures up to a size; a local machine draws what fits in it."""

import base64
import io
import os

import pytest

from figrecipe._host._hosting import HostRefusal
from figrecipe._host._size import (
    MAX_COMPOSED_PIXELS,
    check_pixels,
    fitting_dpi,
    guard_canvas,
)


@pytest.fixture
def in_a_host():
    before = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"
    try:
        yield
    finally:
        os.environ.pop("FIGRECIPE_HOSTED")
        os.environ.update({} if before is None else {"FIGRECIPE_HOSTED": before})


def _figure(size=(4, 3), dpi=100):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    guard_canvas()
    fig = Figure(figsize=size, dpi=dpi)  # stx-allow: STX-FM001
    FigureCanvasAgg(fig)
    return fig


def _placed(width, height):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (2, 2), "red").save(buffer, "PNG")  # stx-allow: STX-FM019
    image = base64.b64encode(buffer.getvalue()).decode()
    return {"x": 0, "y": 0, "width": width, "height": height, "image": image}


def test_a_local_machine_has_no_limit():
    # Arrange
    size = (10**6, 10**6)
    # Act
    answer = check_pixels(*size)
    # Assert
    assert answer is None


@pytest.mark.parametrize("size", [(10**5, 10**5), (float("inf"), 1), (float("nan"), 1)])
def test_a_host_refuses_a_huge_picture(in_a_host, size):
    # Arrange
    width, height = size
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="Make the figure smaller"):
        check_pixels(width, height)


def test_an_ordinary_figure_is_drawn_in_a_host(in_a_host):
    # Arrange
    fig, buffer = _figure(), io.BytesIO()
    # Act
    fig.savefig(buffer, format="png", dpi=300)  # stx-allow: STX-FM010
    # Assert
    assert buffer.getvalue().startswith(b"\x89PNG")


@pytest.mark.parametrize("size, at", [((400, 400), (0, 0)), ((4, 3), (10**4, 0.5))])
def test_the_limit_holds_wherever_the_size_comes_from(in_a_host, size, at):
    # Arrange -- a large page, or a label far away that a tight crop reaches for
    fig = _figure(size)
    fig.add_subplot()
    fig.text(*at, "label")
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        fig.savefig(  # stx-allow: STX-FM010
            io.BytesIO(), format="png", dpi=300, bbox_inches="tight"
        )


def test_a_large_page_is_still_written_as_pdf(in_a_host):
    # Arrange
    size = (200, 200)
    fig, buffer = _figure(size, fitting_dpi(size, 300)), io.BytesIO()
    fig.add_subplot()
    # Act
    fig.savefig(  # stx-allow: STX-FM010
        buffer, format="pdf", dpi=300, bbox_inches="tight"
    )
    # Assert
    assert buffer.getvalue().startswith(b"%PDF")


def test_the_resolution_is_lowered_until_a_figure_fits(in_a_host):
    # Arrange
    side = 200
    # Act
    dpi = fitting_dpi((side, side), 300)
    # Assert
    assert 30 < dpi < 300 and check_pixels(side * dpi, side * dpi) is None


def test_the_resolution_stays_for_an_ordinary_figure(in_a_host):
    # Arrange
    size = (7, 5)
    # Act
    dpi = fitting_dpi(size, 300)
    # Assert
    assert dpi == 300


@pytest.mark.parametrize("width", [MAX_COMPOSED_PIXELS, 10**9])
def test_a_huge_canvas_is_not_composed(in_a_host, width):
    # Arrange
    pytest.importorskip("django")
    from figrecipe._django.handlers.compose import _compose_pil

    figures = [_placed(width, 10)]
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        _compose_pil(figures, dark_mode=False)


def test_an_ordinary_canvas_is_composed(in_a_host):
    # Arrange
    pytest.importorskip("django")
    from figrecipe._django.handlers.compose import _compose_pil

    # Act
    canvas = _compose_pil([_placed(300, 200)], dark_mode=False)
    # Assert
    assert canvas.size == (304, 204)


# EOF
