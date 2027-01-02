"""Check the public README install path and run its starter recipe."""

import csv
import json
import re
import shlex
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from PIL import Image

README = Path(__file__).resolve().parents[2] / "README.md"


def _command_block(section, language):
    match = re.search(rf"```{language}\n(.*?)\n```", section, re.DOTALL)
    return match[1]


def _quick_start():
    readme = README.read_text(encoding="utf-8")
    return readme.split("## Quick Start\n", 1)[1].split("\n## ", 1)[0]


def test_first_install_command_uses_the_core_package():
    # Arrange
    readme = README.read_text(encoding="utf-8")
    # Act
    command = shlex.split(_command_block(readme, "bash"))
    # Assert
    assert command == ["python", "-m", "pip", "install", "figrecipe"]


def test_sphinx_install_commands_quote_extras_and_use_the_example_python():
    # Arrange
    docs = (README.parent / "docs/sphinx/installation.rst").read_text(encoding="utf-8")
    commands = re.findall(r"^    (.*\bpip install .+)$", docs, re.M)

    # Act
    arguments = [shlex.split(command, posix=False) for command in commands]

    # Assert
    assert arguments == [
        ["python", "-m", "pip", "install", "figrecipe"],
        ["python", "-m", "pip", "install", '"figrecipe[all]"'],
        ["python", "-m", "pip", "install", '"figrecipe[editor]"'],
        ["python", "-m", "pip", "install", '"figrecipe[mcp]"'],
        ["python", "-m", "pip", "install", '"figrecipe[imaging]"'],
        ["python", "-m", "pip", "install", "-e", '".[all,dev]"'],
    ]


def test_quick_start_names_the_browser_editor_extra():
    # Arrange
    quick_start = _quick_start()
    # Act
    editor = quick_start.split("### Optional editor\n", 1)[-1]
    # Assert
    assert "python -m pip install" in editor and "figrecipe[editor]" in editor


def test_quick_start_runs_from_an_empty_directory(tmp_path):
    # Arrange
    quick_start = _quick_start()
    script = tmp_path / "make_figure.py"
    script.write_text(_command_block(quick_start, "python"), encoding="utf-8")
    # Act
    subprocess.run([sys.executable, script.name], cwd=tmp_path, check=True)
    # Assert
    assert (
        _command_block(quick_start, "bash"),
        (tmp_path / "figure.png").is_file(),
        (tmp_path / "figure.yaml").is_file(),
        bool(list((tmp_path / "figure_data").glob("*.csv"))),
    ) == ("python make_figure.py", True, True, True)


def test_quick_start_replays_the_recipe_in_a_separate_process(tmp_path):
    # Arrange
    quick_start = _quick_start()
    subprocess.run(
        [sys.executable, "-c", _command_block(quick_start, "python")],
        cwd=tmp_path,
        check=True,
    )
    replay_command = "figrecipe reproduce figure.yaml -o replayed.png"
    # Act
    subprocess.run(
        [sys.executable, "-m", *shlex.split(replay_command)],
        cwd=tmp_path,
        check=True,
    )
    # Assert
    assert (replay_command in quick_start, (tmp_path / "replayed.png").is_file()) == (
        True,
        True,
    )


def test_sphinx_quick_start_distinguishes_replay_checks(tmp_path):
    # Arrange
    docs = (README.parent / "docs/sphinx/quickstart.rst").read_text(encoding="utf-8")
    script = re.search(r"\.\. code-block:: python\n\n(.*?)\n\n\.\.", docs, re.S)[1]
    subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)], cwd=tmp_path, check=True
    )
    original = tmp_path / "trig_plot.png"
    with Image.open(original) as image:
        changed = image.convert("RGB")
    changed.putpixel(
        (0, 0), tuple(255 - channel for channel in changed.getpixel((0, 0)))
    )
    changed.save(original)

    # Act
    commands = re.findall(
        r"^    (figrecipe (?:reproduce|validate|diff) .+)$", docs, re.M
    )
    outputs = [
        subprocess.run(
            [sys.executable, "-m", *shlex.split(command)],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        for command in commands
    ]

    # Assert
    assert (
        "compares two replays of the recipe" in docs,
        "compares the original and replayed images" in docs,
        "Validation: PASS" in outputs[1],
        "Comparison: MISMATCH" in outputs[2],
    ) == (True, True, True, True)


@pytest.mark.parametrize(
    ("path", "python_block", "stem", "traces"),
    [
        ("README.md", r"```python\n(.*?)\n```", "figure", ("sine",)),
        (
            "docs/sphinx/quickstart.rst",
            r"\.\. code-block:: python\n\n(.*?)\n\n\.\.",
            "trig_plot",
            ("sine", "cosine"),
        ),
    ],
    ids=["readme", "sphinx"],
)
def test_quick_start_exports_csvs_and_preserves_recipe_data(
    tmp_path, path, python_block, stem, traces
):
    # Arrange
    docs = (README.parent / path).read_text(encoding="utf-8")
    script = re.search(python_block, docs, re.S)[1]
    subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)], cwd=tmp_path, check=True
    )
    recipe = f"{stem}.yaml"
    data_dir = tmp_path / f"{stem}_data"
    source_paths = [tmp_path / recipe, *data_dir.glob("*.csv")]
    original = {path.name: path.read_bytes() for path in source_paths}

    # Act
    command = re.findall(
        rf"^ *(figrecipe extract {re.escape(recipe)} -o .+)$", docs, re.M
    )
    subprocess.run(
        [sys.executable, "-m", *shlex.split(command[0])], cwd=tmp_path, check=True
    )
    exported = {}
    expected = {}
    for trace in traces:
        filename = f"exported/{trace}.csv"
        expected[filename] = [
            ("x", "y"),
            *zip(
                original[f"{trace}_x.csv"].decode().splitlines(),
                original[f"{trace}_y.csv"].decode().splitlines(),
            ),
        ]
        with (tmp_path / filename).open(newline="", encoding="utf-8") as stream:
            exported[filename] = list(map(tuple, csv.reader(stream)))

    # Assert
    assert (
        exported,
        all(filename in docs for filename in exported),
        {path.name: path.read_bytes() for path in source_paths},
    ) == (expected, True, original)


def test_quick_start_exports_a_pdf_and_preserves_source_files(tmp_path):
    # Arrange
    quick_start = _quick_start()
    subprocess.run(
        [sys.executable, "-c", _command_block(quick_start, "python")],
        cwd=tmp_path,
        check=True,
    )
    source_paths = [tmp_path / "figure.yaml", *(tmp_path / "figure_data").glob("*.csv")]
    original = {path.name: path.read_bytes() for path in source_paths}

    # Act
    export_section = quick_start.split("### Export a PDF for a manuscript\n", 1)[1]
    command = shlex.split(_command_block(export_section, "bash"))
    subprocess.run([sys.executable, "-m", *command], cwd=tmp_path, check=True)
    actual = {path.name: path.read_bytes() for path in source_paths}

    # Assert
    assert ((tmp_path / "manuscript.pdf").read_bytes()[:4], actual) == (
        b"%PDF",
        original,
    )


def test_python_api_example_shares_a_figure_from_an_empty_directory(tmp_path):
    # Arrange
    readme = README.read_text(encoding="utf-8")
    section = readme.split("<strong>Python API</strong>", 1)[1].split("</details>", 1)[
        0
    ]
    sender = tmp_path / "sender"
    recipient = tmp_path / "recipient"
    sender.mkdir()
    recipient.mkdir()
    subprocess.run(
        [sys.executable, "-c", _command_block(section, "python")],
        cwd=sender,
        check=True,
    )
    shutil.copyfile(sender / "figure.plt.zip", recipient / "figure.plt.zip")
    replay = re.findall(r"```python\n(.*?)\n```", section, re.DOTALL)[-1]
    points = (
        "import json\n"
        "fr.save(fig, 'received.png')\n"
        "print(json.dumps(ax.lines[0].get_xydata().tolist()))"
    )
    # Act
    result = subprocess.run(
        [sys.executable, "-c", f"{replay}\n{points}"],
        cwd=recipient,
        check=True,
        capture_output=True,
        text=True,
    )
    data_files = sorted((recipient / "received_data").glob("*.csv"))
    # Assert
    assert (
        json.loads(result.stdout.splitlines()[-1]),
        [(path.name, path.is_file() and not path.is_symlink()) for path in data_files],
        "source data file for call" in result.stderr,
    ) == (
        [[0, 1], [1, 3], [2, 2]],
        [("measurements_x.csv", True), ("measurements_y.csv", True)],
        False,
    )


def test_readme_replays_shared_zip_from_the_terminal(tmp_path):
    # Arrange
    readme = README.read_text(encoding="utf-8")
    section = readme.split("<strong>Python API</strong>", 1)[1].split("</details>", 1)[
        0
    ]
    sender = tmp_path / "sender"
    recipient = tmp_path / "recipient"
    sender.mkdir()
    recipient.mkdir()
    subprocess.run(
        [sys.executable, "-c", _command_block(section, "python")],
        cwd=sender,
        check=True,
    )
    archive = recipient / "figure.plt.zip"
    shutil.copyfile(sender / archive.name, archive)
    original = archive.read_bytes()

    # Act
    commands = _command_block(section, "bash").splitlines()
    results = [
        subprocess.run(
            [sys.executable, "-m", *shlex.split(command)],
            cwd=recipient,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        for command in commands
    ]
    points = (recipient / "received_data/measurements_y.csv").read_text().splitlines()

    # Assert
    assert (
        (recipient / "received.png").read_bytes()[:8],
        points,
        "Validation: PASS" in results[1],
        archive.read_bytes(),
    ) == (b"\x89PNG\r\n\x1a\n", ["1", "3", "2"], True, original)
