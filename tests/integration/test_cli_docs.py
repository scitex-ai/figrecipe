"""Exercise the examples displayed by the documentation CLI."""

import re
import shlex

import pytest
from click.testing import CliRunner

from figrecipe._cli import main


@pytest.mark.parametrize("group", [("docs",), ("docs", "get")])
def test_documentation_help_examples_are_runnable(group):
    # Arrange
    runner = CliRunner()
    help_text = runner.invoke(main, [*group, "--help"], prog_name="figrecipe").output
    commands = re.findall(r"^\s*\$ figrecipe (.+?)  +\S", help_text, re.MULTILINE)
    # Act
    outcomes = [
        (command, runner.invoke(main, shlex.split(command)).exit_code)
        for command in commands
    ]
    # Assert
    assert outcomes and all(code == 0 for _, code in outcomes), outcomes
