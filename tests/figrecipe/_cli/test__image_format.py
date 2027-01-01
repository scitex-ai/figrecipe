"""Check that figure commands offer the shared image formats in Bash."""

import pytest
from click.testing import CliRunner

from figrecipe._cli import main


@pytest.mark.parametrize("command", ["plot", "reproduce"])
def test_image_format_bash_completion(command):
    # Arrange
    env = {
        "_FIGRECIPE_COMPLETE": "bash_complete",
        "COMP_WORDS": f"figrecipe {command} --format ti",
        "COMP_CWORD": "3",
    }

    # Act
    result = CliRunner().invoke(main, prog_name="figrecipe", env=env)

    # Assert
    assert (result.exit_code, result.output.splitlines()) == (
        0,
        ["plain,tif", "plain,tiff"],
    ), result.output
