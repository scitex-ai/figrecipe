"""The local editor and its terminal take instructions from their own page only."""

import json
import os
import socket
import time
from base64 import b64encode
from secrets import token_bytes

import pytest

django = pytest.importorskip("django")


@pytest.fixture
def local(tmp_path):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()
    from django.test import Client, override_settings

    with override_settings(ALLOWED_HOSTS=["testserver"]):
        yield Client(), tmp_path


@pytest.mark.parametrize(
    "headers, status",
    [
        ({}, 200),
        ({"HTTP_SEC_FETCH_SITE": "same-origin"}, 200),
        ({"HTTP_SEC_FETCH_SITE": "cross-site"}, 403),
        ({"HTTP_SEC_FETCH_SITE": "same-site"}, 403),
        ({"HTTP_ORIGIN": "http://testserver"}, 200),
        ({"HTTP_ORIGIN": "http://elsewhere.example"}, 403),
        ({"HTTP_ORIGIN": "null"}, 403),
    ],
)
def test_who_may_change_something(local, headers, status):
    # Arrange
    client, folder = local
    # Act
    response = client.post(
        f"/api/new?working_dir={folder}",
        data=json.dumps({}),
        content_type="text/plain",
        **headers,
    )
    # Assert
    assert response.status_code == status


def test_a_change_by_get_follows_the_same_rule(local):
    # Arrange
    client, folder = local
    # Act
    response = client.get(
        f"/api/new?working_dir={folder}", HTTP_SEC_FETCH_SITE="cross-site"
    )
    # Assert
    assert response.status_code == 403


def test_reading_is_open(local):
    # Arrange
    client, _ = local
    # Act
    response = client.get("/ping", HTTP_SEC_FETCH_SITE="cross-site")
    # Assert
    assert response.status_code == 200


@pytest.fixture(scope="module")
def terminal_port():
    pytest.importorskip("websockets")
    from figrecipe._django import terminal

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    terminal.start_terminal_server(port=port)
    for _ in range(75):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=2).close()
            break
        except OSError:
            time.sleep(0.2)
    yield port


@pytest.mark.parametrize(
    "origin, status",
    [
        ([], "101"),
        (["Origin: http://127.0.0.1:31296"], "101"),
        (["Origin: http://localhost:31296"], "101"),
        (["Origin: https://elsewhere.example"], "403"),
        (["Origin: http://127.0.0.1.elsewhere.example"], "403"),
        (["Origin: null"], "403"),
    ],
)
def test_who_gets_a_terminal(terminal_port, origin, status):
    # Arrange
    nonce = b64encode(token_bytes(16)).decode("ascii")
    lines = [
        "GET / HTTP/1.1",
        f"Host: 127.0.0.1:{terminal_port}",
        "Upgrade: websocket",
        "Connection: Upgrade",
        f"Sec-WebSocket-Key: {nonce}",
        "Sec-WebSocket-Version: 13",
        *origin,
    ]
    # Act
    with socket.create_connection(("127.0.0.1", terminal_port), timeout=10) as link:
        link.sendall(("\r\n".join(lines) + "\r\n\r\n").encode())
        answer = link.recv(4096).decode("utf-8", "replace").splitlines()[0]
    # Assert
    assert status in answer


# EOF
