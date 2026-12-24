"""Tests for figrecipe.styles._style_loader.

Includes a docs/preset drift gate: the SCITEX block in 05_styles.md must state
the values ``load_style("SCITEX")`` actually loads. It said ``legend
frameon=False``, ``suptitle_pt: 9`` and a single ``trace_mm: 0.12`` line width
while SCITEX.yaml carried ``frameon: true``, ``suptitle_pt: 7`` and a 0.8 mm
general width -- a user who read the docs got a different figure from the one
documented. Every key the doc block names is compared with the preset.
"""

from pathlib import Path

import pytest
import yaml

import figrecipe

_PKG = Path(figrecipe.__file__).parent
_DOC = _PKG / "_skills" / "figrecipe" / "05_styles.md"
_PRESET = _PKG / "styles" / "presets" / "SCITEX.yaml"


def test_import_styles__style_loader_module():
    # Arrange
    module_path = "figrecipe.styles._style_loader"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def _doc_block():
    text = _DOC.read_text(encoding="utf-8")
    section = text.split("What it sets (from `SCITEX.yaml`):", 1)[1]
    return yaml.safe_load(section.split("```yaml", 1)[1].split("```", 1)[0])


def _leaves(tree, prefix=""):
    for key, value in tree.items():
        if isinstance(value, dict):
            yield from _leaves(value, f"{prefix}{key}.")
        else:
            yield f"{prefix}{key}", value


_PRESET_DATA = yaml.safe_load(_PRESET.read_text(encoding="utf-8"))
_DOC_LEAVES = sorted(_leaves(_doc_block()))


def _preset_value(dotted):
    node = _PRESET_DATA
    for part in dotted.split("."):
        node = node[part]
    return node


@pytest.mark.parametrize(
    "dotted,documented", _DOC_LEAVES, ids=[k for k, _ in _DOC_LEAVES]
)
def test_documented_scitex_value_is_the_preset_value(dotted, documented):
    # Arrange
    expected = documented
    # Act
    actual = _preset_value(dotted)
    # Assert
    assert actual == expected


def test_a_style_file_with_an_unknown_section_names_the_version(tmp_path):
    # Arrange
    from figrecipe.styles._style_loader import _PRESETS_DIR, load_style, unload_style

    text = (_PRESETS_DIR / "SCITEX.yaml").read_text(encoding="utf-8")
    mine = tmp_path / "mine.yaml"
    mine.write_text(text + "\nfonst:\n  title_pt: 9\n", encoding="utf-8")
    # Act
    # Assert
    with pytest.warns(FutureWarning, match=r"fonst.*0\.58\.0"):
        load_style(str(mine))
    unload_style()

