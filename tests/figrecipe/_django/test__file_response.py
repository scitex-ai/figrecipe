"""Which project files open in the browser, and which are downloads."""

import pytest

from tests.integration.test_project_capability import (  # noqa: F401 - fixture registration
    hosted,
    post,
)

URL = "/apps/figrecipe/api/file-content/"


def _get(hosted, name, query="?raw=true"):
    client, root = hosted
    (root / "alpha" / name).write_bytes(b"<script>1</script>")
    return client.get(URL + name + query)


@pytest.mark.parametrize(
    "name, kind",
    [
        ("a.png", "image/png"),
        ("a.JPG", "image/jpeg"),
        ("a.webp", "image/webp"),
        ("a.gif", "image/gif"),
    ],
)
def test_a_picture_opens_in_the_browser(hosted, name, kind):
    # Arrange
    response = _get(hosted, name)
    # Act
    seen = (response["Content-Type"], response["Content-Disposition"].split(";")[0])
    # Assert
    assert seen == (kind, "inline")


@pytest.mark.parametrize(
    "name, kind",
    [
        ("a.html", "application/octet-stream"),
        ("a.xhtml", "application/octet-stream"),
        ("a.xml", "application/octet-stream"),
        ("a.js", "application/octet-stream"),
        ("a.css", "application/octet-stream"),
        ("a.unknown", "application/octet-stream"),
        ("a", "application/octet-stream"),
        ("a.svg", "image/svg+xml"),
        ("a.pdf", "application/pdf"),
        ("a.mp4", "video/mp4"),
        ("a.csv", "text/csv"),
    ],
)
def test_every_other_file_is_a_download(hosted, name, kind):
    # Arrange
    response = _get(hosted, name)
    # Act
    seen = (response["Content-Type"], response["Content-Disposition"].split(";")[0])
    # Assert
    assert seen == (kind, "attachment")


@pytest.mark.parametrize("name", ["a.png", "a.svg", "a.html"])
def test_a_file_is_sandboxed(hosted, name):
    # Arrange
    response = _get(hosted, name)
    # Act
    seen = (response["Content-Security-Policy"], response["X-Content-Type-Options"])
    # Assert
    assert seen == (
        "sandbox; default-src 'none'; style-src 'unsafe-inline'",
        "nosniff",
    )


def test_an_image_without_raw_follows_the_same_rule(hosted):
    # Arrange
    response = _get(hosted, "a.svg", query="")
    # Act
    disposition = response["Content-Disposition"]
    # Assert
    assert disposition.startswith("attachment")


def test_a_text_preview_is_json(hosted):
    # Arrange
    response = _get(hosted, "a.html", query="")
    # Act
    seen = (response["Content-Type"], response.json()["content"])
    # Assert
    assert seen == ("application/json", "<script>1</script>")


def test_a_folder_is_not_a_file(hosted):
    # Arrange
    client, root = hosted
    (root / "alpha" / "sub").mkdir()
    # Act
    response = client.get(URL + "sub?raw=true")
    # Assert
    assert response.status_code == 404


def test_a_download_name_is_quoted(hosted):
    # Arrange
    client, root = hosted
    recipe = post(client, "api/new").json()["file"]
    name = 'a";x="b.yaml'
    (root / "alpha" / recipe).rename(root / "alpha" / name)
    # Act
    response = client.get("/apps/figrecipe/download/png", {"recipe": name})
    # Assert
    assert response["Content-Disposition"] == 'attachment; filename="a\\";x=\\"b.png"'


# EOF
