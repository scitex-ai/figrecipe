"""figrecipe's lint rules work where only figrecipe is installed (scitex-dev #1080)."""

import json
import subprocess
import sys

import pytest

spi = pytest.importorskip("scitex_dev.linter.spi")

from scitex_dev.linter.config import LinterConfig  # noqa: E402

from figrecipe._quality._import_checker import I001_SPEC, I009_SPEC  # noqa: E402
from figrecipe._quality._linter_plugin import get_plugin  # noqa: E402

RULES = {rule.id: rule for rule in get_plugin()["rules"]}
RULES.update({spec["id"]: spi.Rule(**spec) for spec in (I001_SPEC, I009_SPEC)})
ONCE_SKIPPED = [
    "STX-I001",
    "STX-I009",
    "STX-P001",
    "STX-P002",
    "STX-P003",
    "STX-P005",
    "STX-FM010",
    "STX-FM011",
]
SOURCE = """
import matplotlib.pyplot as plt
import seaborn as sns

fig, ax = plt.subplots()
ax.plot([1, 2])
ax.scatter([1, 2], [1, 2])
ax.bar([1, 2], [1, 2])
ax.set_xlabel("x")
ax.set_ylabel("y")
ax.set_title("t")
ax.spines["top"].set_visible(False)
"""
#: The umbrella package cannot be imported in this process, as if not installed.
CHILD = """
import json, sys

class NoUmbrella:
    def find_spec(self, name, path=None, target=None):
        if name == "scitex" or name.startswith("scitex."):
            raise ImportError("not installed here: " + name)

sys.meta_path.insert(0, NoUmbrella())
from scitex_dev.linter import _packages
from scitex_dev.linter.checker import lint_source
from scitex_dev.linter.config import LinterConfig

found = lint_source(sys.stdin.read(), "a.py", LinterConfig(enable=["FM"]))
print(json.dumps([_packages.detect()["scitex"], sorted({i.rule.id for i in found})]))
"""


def test_no_rule_of_ours_needs_the_umbrella_package():
    # Arrange
    rules = RULES.values()
    # Act
    skipped = [rule.id for rule in rules if rule.requires == "scitex"]
    # Assert
    assert skipped == []


@pytest.mark.parametrize("rule_id", ONCE_SKIPPED)
def test_a_finding_is_reported_without_the_umbrella_package(rule_id):
    # Arrange
    issues = []
    installed = {"scitex": False, "figrecipe": True}
    # Act
    spi.add_issue(issues, RULES[rule_id], 1, 0, "x", LinterConfig(), available=installed)
    # Assert
    assert [issue.rule.id for issue in issues] == [rule_id]


def test_the_linter_finds_them_in_a_file_without_the_umbrella_package():
    # Arrange: STX-P005 belongs to scitex-session where that is installed
    expected = {rule_id for rule_id in ONCE_SKIPPED if rule_id != "STX-P005"}
    # Act
    child = subprocess.run(
        [sys.executable, "-c", CHILD], input=SOURCE, capture_output=True, text=True, timeout=120
    )
    umbrella, found = json.loads(child.stdout.splitlines()[-1])
    # Assert
    assert (umbrella, expected - set(found)) == (False, set())


@pytest.mark.parametrize("rule_id", ["STX-I001", "STX-I009"])
def test_the_import_rules_name_figrecipe(rule_id):
    # Arrange
    rule = RULES[rule_id]
    # Act
    texts = (rule.message, rule.suggestion)
    # Assert
    assert ["figrecipe" in text for text in texts] == [True, True]
