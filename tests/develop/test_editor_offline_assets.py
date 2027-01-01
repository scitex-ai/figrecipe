"""The editor entry points load their static dependencies locally."""

import re
from pathlib import Path


def test_editor_entry_points_load_local_assets():
    # Arrange
    editor = Path(__file__).resolve().parents[2] / "src/figrecipe/_django"
    static = editor / "static/figrecipe"
    entry_points = (
        editor / "frontend/index.html",
        static / "index.html",
        static / "assets/index.js",
        static / "assets/workspace.js",
    )
    local_prefix = "/static/figrecipe/"
    expected = {
        "vendor/fontawesome/css/all.min.css",
        "vendor/pdfjs/pdf.min.js",
        "vendor/pdfjs/pdf.worker.min.js",
        "vendor/xterm/xterm-addon-fit.js",
        "vendor/xterm/xterm.css",
        "vendor/xterm/xterm.js",
    }

    # Act
    contents = {
        str(path.relative_to(editor)): path.read_text(encoding="utf-8")
        for path in entry_points
    }
    remote = {
        name: urls
        for name, source in contents.items()
        if (urls := re.findall(r'https?://[a-zA-Z0-9][^\s"\x27<>]+', source))
    }
    local = {
        path.removeprefix(local_prefix)
        for source in contents.values()
        for path in re.findall(r'/static/figrecipe/vendor/[^\s"\x27<>]+', source)
    }
    missing = sorted(path for path in expected if not (static / path).is_file())

    # Assert
    assert (remote, missing, local) == ({}, [], expected)
