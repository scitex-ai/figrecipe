"""Exercise the FigRecipe skill commands copied from CLI help."""

import re
import shlex

import pytest
from click.testing import CliRunner

from figrecipe._cli import main


@pytest.mark.parametrize("command", ["get", "list", "install", "export"])
def test_skills_help_advertises_runnable_canonical_commands(command):
    # Arrange
    runner = CliRunner()
    prefix = ["dev", "skills"]
    help_text = runner.invoke(
        main, [*prefix, command, "--help"], prog_name="figrecipe"
    ).output
    examples = [
        shlex.split(example)
        for example in re.findall(
            r"^\s*\$ figrecipe (.+?)  +\S", help_text, re.MULTILINE
        )
    ]
    # Act
    outcomes = [
        runner.invoke(main, args).exit_code
        for args in examples
        if args[:2] == prefix
        and (args[2:3] not in (["install"], ["export"]) or "--dry-run" in args)
    ]
    # Assert
    assert examples and outcomes == [0] * len(examples), (examples, outcomes)
