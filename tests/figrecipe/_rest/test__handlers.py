"""``figrecipe.figures.render`` through the real SDK serving path (and real HTTP)."""

import base64
import json
import os
import threading
import urllib.request
from wsgiref.simple_server import WSGIRequestHandler, make_server

import pytest

pytest.importorskip("scitex_sdk.app.api_ops")

from tests.figrecipe._rest import _host  # noqa: E402

URL = "/api/v1/figrecipe/figures/render"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
SPEC = {
    "figure": {"width_mm": 60, "height_mm": 40},
    "plots": [{"type": "line", "x": [0, 1, 2], "y": [0, 1, None], "label": "a"}],
    "xlabel": r"$t$ (s)",
    "legend": True,
}


def _post(body, token=None):
    from django.test import Client

    headers = {"REMOTE_ADDR": "203.0.113.7"}
    if token:
        headers["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    return Client().post(
        URL, json.dumps(body), content_type="application/json", **headers
    )


def _image(response):
    return base64.b64decode(response.json()["data"]["content_base64"])


def test_an_anonymous_png_render_returns_a_png(served):
    # Arrange
    body = {"spec": SPEC, "format": "png", "dpi": 100}
    # Act
    response = _post(body)
    # Assert
    assert _image(response)[:8] == PNG_MAGIC


def test_an_anonymous_call_is_the_public_class(served):
    # Arrange
    body = {"spec": SPEC, "dpi": 100}
    # Act
    response = _post(body)
    # Assert
    assert response["SciTeX-Priority-Class"] == "public"


def test_an_svg_render_returns_svg(served):
    # Arrange
    body = {"spec": SPEC, "format": "svg"}
    # Act
    response = _post(body)
    # Assert
    assert b"<svg" in _image(response)[:1000]


def test_a_pdf_render_returns_pdf(served):
    # Arrange
    body = {"spec": SPEC, "format": "pdf"}
    # Act
    response = _post(body)
    # Assert
    assert _image(response)[:5] == b"%PDF-"


def test_the_response_reports_size_bytes_and_digest(served):
    # Arrange
    body = {"spec": SPEC, "format": "png", "dpi": 100}
    # Act
    data = _post(body).json()["data"]
    # Assert
    assert (
        data["bytes"] == len(base64.b64decode(data["content_base64"]))
        and data["width_mm"] > 0
        and len(data["spec_digest"]) == 64
    )


def test_the_digest_is_stable_across_formats(served):
    # Arrange
    png = _post({"spec": SPEC, "format": "png", "dpi": 100}).json()["data"]
    # Act
    svg = _post({"spec": SPEC, "format": "svg"}).json()["data"]
    # Assert
    assert png["spec_digest"] == svg["spec_digest"]


def test_data_file_over_http_is_a_400_invalid_spec(served):
    # Arrange
    spec = {"plots": [{"type": "line", "data_file": "/etc/passwd", "x": "a"}]}
    # Act
    response = _post({"spec": spec})
    # Assert
    assert (response.status_code, response.json()["code"]) == (
        400,
        "figrecipe.invalid_spec",
    )


def test_the_refusal_names_the_field(served):
    # Arrange
    spec = {"plots": [{"type": "line", "y": "/etc/hostname"}]}
    # Act
    errors = _post({"spec": spec}).json()["errors"]
    # Assert
    assert {"field": "plots[0].y", "code": "string_not_allowed"} == {
        k: errors[0][k] for k in ("field", "code")
    }


def test_a_style_path_over_http_is_refused(served):
    # Arrange
    spec = {"figure": {"style": "../x.yaml"}, "plots": SPEC["plots"]}
    # Act
    response = _post({"spec": spec})
    # Assert
    assert response.status_code == 400


def test_an_unknown_format_is_refused(served):
    # Arrange
    body = {"spec": SPEC, "format": "eps"}
    # Act
    response = _post(body)
    # Assert
    assert response.status_code == 400


def test_a_dpi_outside_the_range_is_refused(served):
    # Arrange
    body = {"spec": SPEC, "dpi": 5000}
    # Act
    response = _post(body)
    # Assert
    assert response.json()["code"] == "figrecipe.invalid_spec"


def test_the_public_class_gets_the_values_cap(served):
    # Arrange
    spec = {"plots": [{"type": "line", "y": [0.0] * 100_001}]}
    # Act
    response = _post({"spec": spec})
    # Assert
    assert (response.status_code, response.json()["code"]) == (
        413,
        "figrecipe.limits_exceeded",
    )


def test_the_public_class_gets_the_panels_cap(served):
    # Arrange
    figure = {"nrows": 4, "ncols": 4, "width_mm": 200, "height_mm": 200}
    # Act
    response = _post({"spec": {"figure": figure}})
    # Assert
    assert response.json()["code"] == "figrecipe.limits_exceeded"


def test_a_member_may_render_more_panels(served):
    # Arrange
    figure = {"nrows": 4, "ncols": 4, "width_mm": 200, "height_mm": 200}
    # Act
    spec = {"figure": figure, "axes": [{"row": 3, "col": 3, "plots": SPEC["plots"]}]}
    response = _post({"spec": spec, "dpi": 50}, token=_host.MEMBER_TOKEN)
    # Assert
    assert response.status_code == 200


def test_too_many_pixels_is_a_limit(served):
    # Arrange
    spec = {"figure": {"width_mm": 500, "height_mm": 500}, "plots": SPEC["plots"]}
    # Act
    response = _post({"spec": spec, "dpi": 600})
    # Assert
    assert response.json()["code"] == "figrecipe.limits_exceeded"


def test_an_output_over_the_cap_is_a_413(served):
    # Arrange
    from django.test import override_settings

    small = {"figure-inline": {"extra": {"max_panels": 12, "max_output_bytes": 100}}}
    # Act
    with override_settings(SCITEX_API_LIMITS_PROFILES=small):
        response = _post({"spec": SPEC, "dpi": 100})
    # Assert
    assert (response.status_code, response.json()["code"]) == (
        413,
        "figrecipe.output_too_large",
    )


def test_a_valid_spec_that_cannot_be_drawn_is_a_422(served):
    # Arrange
    spec = {"plots": [{"type": "line", "x": [1, 2, 3], "y": [1, 2]}]}
    # Act
    response = _post({"spec": spec, "dpi": 100})
    # Assert
    assert (response.status_code, response.json()["code"]) == (
        422,
        "figrecipe.render_failed",
    )


def test_usetex_stays_off_after_a_render(served):
    # Arrange
    import matplotlib

    _post({"spec": SPEC, "dpi": 100})
    # Act
    usetex = matplotlib.rcParams["text.usetex"]
    # Assert
    assert usetex is False


class _Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def test_an_anonymous_render_over_real_http(served):
    # Arrange
    from django.core.handlers.wsgi import WSGIHandler

    server = make_server("127.0.0.1", 0, WSGIHandler(), handler_class=_Quiet)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    request = urllib.request.Request(
        f"http://127.0.0.1:{server.server_port}{URL}",
        data=json.dumps({"spec": SPEC, "format": "png", "dpi": 100}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    # Act
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.loads(response.read())
            klass = response.headers["SciTeX-Priority-Class"]
    finally:
        server.shutdown()
    # Assert
    assert (base64.b64decode(body["data"]["content_base64"])[:8], klass) == (
        PNG_MAGIC,
        "public",
    )


def test_a_busy_host_answers_503_and_says_try_again():
    from types import SimpleNamespace

    from figrecipe._host import _turn
    from figrecipe._rest._handlers import render_figure
    from scitex_sdk.app.api_exec import ApiProblem

    # Arrange
    release, held = threading.Event(), threading.Event()

    def someone_draws():
        with _turn.drawing():
            held.set()
            release.wait(30)

    other = threading.Thread(target=someone_draws)
    other.start()
    held.wait(30)
    wait, _turn.MAX_WAIT_SECONDS = _turn.MAX_WAIT_SECONDS, 0.05
    hosted = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"  # whatever settings were loaded before
    # Act
    try:
        render_figure(SimpleNamespace(params={"spec": SPEC}, limits=None))
        answer = "drawn"
    except ApiProblem as problem:
        answer = (problem.status, problem.retryable)
    finally:
        _turn.MAX_WAIT_SECONDS = wait
        os.environ.pop("FIGRECIPE_HOSTED")
        os.environ.update({} if hosted is None else {"FIGRECIPE_HOSTED": hosted})
        release.set()
        other.join()
    # Assert
    assert answer == (503, True)


@pytest.mark.parametrize("fmt", ["png", "svg", "pdf"])
def test_the_image_has_the_size_the_spec_asks_for(served, fmt):
    # Arrange
    spec = {**SPEC, "figure": {"width_mm": 80, "height_mm": 60}}
    # Act
    data = _post({"spec": spec, "format": fmt}).json()["data"]
    # Assert
    assert (data["width_mm"], data["height_mm"]) == pytest.approx((80, 60), abs=0.2)


def test_the_answer_tells_the_axes_from_the_whole_image(served):
    # Arrange
    spec = {**SPEC, "figure": {"width_mm": 80, "height_mm": 60}}
    # Act
    data = _post({"spec": spec, "dpi": 100}).json()["data"]
    # Assert
    assert 40 < data["axes_width_mm"] < 78 and 30 < data["axes_height_mm"] < 58


def test_a_size_without_room_for_the_axes_is_refused(served):
    # Arrange
    spec = {**SPEC, "figure": {"width_mm": 80, "height_mm": 10}}
    # Act
    response = _post({"spec": spec})
    # Assert
    assert (response.status_code, "Ask for a larger size" in response.content.decode()) == (422, True)


def test_an_empty_spec_is_a_400_that_says_what_is_needed(served):
    # Arrange
    body = {"spec": {}}
    # Act
    response = _post(body)
    # Assert
    assert (response.status_code, "at least one plot" in response.content.decode()) == (400, True)
