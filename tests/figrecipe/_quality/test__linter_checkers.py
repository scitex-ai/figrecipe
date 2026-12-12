"""STX-P009 flags hard-coded line widths, not figrecipe's documented style tokens."""

import ast

import pytest

spi = pytest.importorskip("scitex_dev.linter.spi")

from scitex_dev.linter.config import LinterConfig  # noqa: E402

from figrecipe._quality._linter_checkers import (  # noqa: E402
    _make_style_kwarg_checker,
)
from figrecipe._quality._linter_rules import make_plot_rules  # noqa: E402


def _p009_lines(source):
    plot = make_plot_rules(spi.Rule)
    checker_cls = _make_style_kwarg_checker(
        plot["P006"], plot["P007"], plot["P008"], plot["P009"]
    )
    checker = checker_cls(source.splitlines(), LinterConfig())
    checker.visit(ast.parse(source))
    return [i.line for i in checker.issues if i.rule.id == "STX-P009"]


@pytest.mark.parametrize("kwarg", ["lw", "linewidth"])
def test_signal_token_is_not_flagged(kwarg):
    # Arrange: the documented 0.12 mm dense-trace width, asked of the style
    source = f'ax.plot(t, eeg, {kwarg}="signal")\n'
    # Act
    lines = _p009_lines(source)
    # Assert
    assert lines == []


@pytest.mark.parametrize("value", ["1.5", '"thick"', "width"])
def test_hard_coded_or_unknown_widths_are_flagged(value):
    # Arrange: numbers, unknown strings and variables still override the style
    source = f"ax.plot(t, y, lw={value})\n"
    # Act
    lines = _p009_lines(source)
    # Assert
    assert lines == [1]
