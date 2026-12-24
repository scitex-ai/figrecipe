"""The editor works in its folder, also where a SciTeX API token is set.

With ``SCITEX_API_TOKEN`` in the environment the SDK takes the ``root`` of
``get_files`` for the name of an app and asks the cloud, unless the caller names
the local backend.
"""

import os
from types import SimpleNamespace

import pytest

pytest.importorskip("django")

from figrecipe._django.handlers._files_tree import (  # noqa: E402
    _get_working_dir_and_backend,
)
from figrecipe._django.services import EditorState  # noqa: E402


@pytest.fixture
def _token():
    before = os.environ.get("SCITEX_API_TOKEN")
    os.environ["SCITEX_API_TOKEN"] = "made-up"
    yield
    os.environ.pop("SCITEX_API_TOKEN")
    if before is not None:
        os.environ["SCITEX_API_TOKEN"] = before


def files_of_an_editor(folder):
    return EditorState(working_dir=folder).files


def files_of_a_request(folder):
    request = SimpleNamespace(GET={"working_dir": str(folder)})
    return _get_working_dir_and_backend(request, None)[1]


@pytest.mark.parametrize("files_of", [files_of_an_editor, files_of_a_request])
def test_files_are_read_and_written_in_the_folder(tmp_path, _token, files_of):
    # Arrange
    (tmp_path / "there.txt").write_text("old")
    # Act
    files = files_of(tmp_path)
    files.write("new.txt", "new")
    # Assert
    assert (files.read("there.txt"), (tmp_path / "new.txt").read_text()) == (
        "old",
        "new",
    )
