"""An image address is fetched from the public web only, within limits.

A real HTTP server on this machine plays the web. ``allowed`` names it as the
one public address; every other address keeps its real standing.
"""

import io
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from figrecipe._django import _remote_image
from figrecipe._django._remote_image import (
    ImageUnavailable,
    fetch_public,
    is_public,
    read_image,
)


def _png(size=(4, 3)):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", size, "red").save(buffer, "PNG")  # stx-allow: STX-FM019
    return buffer.getvalue()


class _Web(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, status, body=b"", **headers):
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 - the name http.server calls
        self.server.asked.append((self.path, self.headers["Host"]))
        port = self.server.server_port
        if self.path.startswith("/to/"):
            self._send(302, Location=self.path[len("/to/") :])
        elif self.path == "/image.png":
            self._send(200, _png())
        elif self.path == "/step":
            self._send(302, Location="/image.png")
        elif self.path == "/away":
            self._send(302, Location=f"http://127.0.0.2:{port}/image.png")
        elif self.path == "/round":
            self._send(302, Location="/round")
        elif self.path == "/large":
            self.send_response(200)
            self.end_headers()
            try:
                for _ in range(400):
                    self.wfile.write(b"x" * 100_000)
            except OSError:
                pass
        elif self.path == "/slow":
            self.send_response(200)
            self.end_headers()
            try:
                for _ in range(100):
                    self.wfile.write(b"x")
                    self.wfile.flush()
                    time.sleep(0.1)
            except OSError:
                pass
        else:
            self._send(404, b"secret detail")


@pytest.fixture
def web():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Web)
    server.daemon_threads = True
    server.asked = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


def _allowed(address):
    return address == "127.0.0.1" or is_public(address)


def _get(web, path, **options):
    return fetch_public(
        f"http://127.0.0.1:{web.server_port}{path}", allowed=_allowed, **options
    )


@pytest.mark.parametrize("path", ["/image.png", "/step"])
def test_a_public_image_arrives(web, path):
    # Arrange
    address = path
    # Act
    image = read_image(_get(web, address))
    # Assert
    assert image.shape == (3, 4, 3)


@pytest.mark.parametrize(
    "path", ["/away", "/round", "/absent", "/to/file:///etc/hosts"]
)
def test_every_step_follows_the_rules(web, path):
    # Arrange
    address = path
    # Act
    # Assert
    with pytest.raises(ImageUnavailable):
        _get(web, address)


def test_a_large_answer_is_dropped(web):
    # Arrange
    address = "/large"
    # Act
    # Assert
    with pytest.raises(ImageUnavailable):
        _get(web, address)


def test_a_slow_answer_ends_in_time(web):
    # Arrange
    started = time.monotonic()
    try:
        _get(web, "/slow", seconds=1.0)
    except ImageUnavailable:
        pass
    # Act
    took = time.monotonic() - started
    # Assert
    assert took < 5


def test_this_machine_is_not_asked(web):
    # Arrange
    address = f"http://localhost:{web.server_port}/image.png"
    try:
        fetch_public(address)
    except ImageUnavailable:
        pass
    # Act
    asked = web.asked
    # Assert
    assert asked == []


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/hostname",
        "ftp://example.org/a.png",
        "http:///a.png",
        "http://127.0.0.1/a.png",
        "http://2130706433/a.png",
        "http://[::1]/a.png",
        "http://169.254.169.254/latest",
        "http://10.0.0.1/a.png",
        "http://example.org:99999/a.png",
        "not an address",
        "",
    ],
)
def test_the_answer_is_the_same_text_for_every_reason(url):
    # Arrange
    text = _remote_image.UNAVAILABLE
    # Act
    # Assert
    with pytest.raises(ImageUnavailable, match=text[:40]):
        fetch_public(url)


@pytest.mark.parametrize(
    "address, public",
    [
        ("93.184.216.34", True),
        ("2606:2800:220:1:248:1893:25c8:1946", True),
        ("127.0.0.1", False),
        ("192.168.1.4", False),
        ("100.64.0.1", False),
        ("169.254.169.254", False),
        ("0.0.0.0", False),
        ("224.0.0.1", False),
        ("::1", False),
        ("fe80::1", False),
        ("fd00::1", False),
        ("::ffff:127.0.0.1", False),
        ("64:ff9b::7f00:1", False),
        ("2002:7f00:1::", False),
        ("fec0::1", False),
        ("::127.0.0.1", False),
        ("64:ff9b:1::7f00:1", False),
        ("::ffff:0:7f00:1", False),
        ("5f00::1", False),
    ],
)
def test_which_addresses_are_public(address, public):
    # Arrange
    given = address
    # Act
    answer = is_public(given)
    # Assert
    assert answer is public


def test_only_the_named_image_types_are_decoded():
    # Arrange
    document = b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 9 9\n%%EndComments\n"
    # Act
    # Assert
    with pytest.raises(OSError):
        read_image(document)


# EOF
