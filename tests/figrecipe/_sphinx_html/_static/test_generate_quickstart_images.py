"""Exercise both shipped copies of the Quick Start image generator."""

import subprocess
import sys
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[4]


@pytest.mark.parametrize("generator_dir", ["docs/sphinx", "src/figrecipe/_sphinx_html"])
def test_bundle_example_writes_an_archive_and_preview(tmp_path, generator_dir):
    # Arrange
    source = ROOT / generator_dir / "_static" / "generate_quickstart_images.py"
    script = tmp_path / source.name
    copyfile(source, script)

    # Act
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import runpy, sys; runpy.run_path(sys.argv[1])['create_bundle_example']()",
            str(script),
        ],
        cwd=tmp_path,
        check=True,
    )

    # Assert
    with ZipFile(tmp_path / "quickstart_bundle.zip") as archive:
        files = {name.split("/", 1)[1] for name in archive.namelist()}
    assert ("recipe.yaml" in files, (tmp_path / "quickstart_bundle.png").is_file()) == (
        True,
        True,
    )
