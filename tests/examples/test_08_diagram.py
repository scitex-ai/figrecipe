"""Run the graph source gallery with no installed rendering command on PATH."""

import os
import subprocess
import sys
from pathlib import Path
from shutil import copyfile

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "08_diagram.py"


def test_diagram_example_exports_graph_sources(tmp_path):
    # Arrange
    script = tmp_path / EXAMPLE.name
    copyfile(EXAMPLE, script)
    empty_path = tmp_path / "empty-bin"
    empty_path.mkdir()
    output = tmp_path / "08_diagram_out"
    # Act
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        env={
            **os.environ,
            "PATH": str(empty_path),
            "SCITEX_SESSION_OUT_DIR": str(tmp_path / "session"),
        },
        capture_output=True,
        text=True,
        timeout=60,
    )
    generated = {path.name for path in output.glob("*") if path.is_file()}
    # Assert
    assert (
        result.returncode,
        generated,
        "PNG rendering skipped" in result.stderr,
    ) == (
        0,
        {
            "pipeline.dot",
            "pipeline.mmd",
            "pipeline.yaml",
            "scientific_workflow.mmd",
            "decision_tree.mmd",
            "neural_net.mmd",
            "neural_net_spec.yaml",
        },
        True,
    ), result.stdout + result.stderr
