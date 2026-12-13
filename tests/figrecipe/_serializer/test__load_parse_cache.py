"""load_recipe parses identical recipe text once and never serves stale data."""

import matplotlib

matplotlib.use("Agg")
import pytest


@pytest.fixture
def saved_recipe(tmp_path):
    """A real recipe saved through the public API, with an empty parse cache."""
    import figrecipe as fr
    from figrecipe._serializer import _load

    fig, ax = fr.subplots()
    ax.plot([0, 1, 2], [1, 2, 3], id="line")
    _img, yml, _res = fr.save(fig, tmp_path / "fig.png", validate=False, verbose=False)
    _load.clear_recipe_parse_cache()
    return yml


def _same(a, b):
    """Deep equality that compares numpy arrays by value."""
    import numpy as np

    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        return np.array_equal(np.asarray(a), np.asarray(b))
    return a == b


def _call_ids(record):
    return [c.id for ax in record.axes.values() for c in ax.calls]


def test_repeated_loads_parse_the_yaml_once(saved_recipe):
    # Arrange
    from figrecipe._serializer import _load

    # Act
    for _ in range(4):
        _load.load_recipe(saved_recipe)
    # Assert
    assert _load.recipe_parse_cache_info()["misses"] == 1


def test_repeated_loads_are_served_from_the_cache(saved_recipe):
    # Arrange
    from figrecipe._serializer import _load

    # Act
    for _ in range(4):
        _load.load_recipe(saved_recipe)
    # Assert
    assert _load.recipe_parse_cache_info()["hits"] == 3


def test_cached_load_equals_uncached_load(saved_recipe):
    # Arrange
    from figrecipe._serializer import _load

    first = _load.load_recipe(saved_recipe).to_dict()
    # Act
    second = _load.load_recipe(saved_recipe).to_dict()
    # Assert
    assert _same(first, second)


def test_mutating_a_loaded_record_does_not_change_the_next_load(saved_recipe):
    # Arrange
    from figrecipe._serializer import _load

    record = _load.load_recipe(saved_recipe)
    # Act: vandalise what the first caller received
    for ax_record in record.axes.values():
        ax_record.calls.clear()
    again = _load.load_recipe(saved_recipe)
    # Assert
    assert _call_ids(again) == ["line"]


def test_an_edited_recipe_is_reparsed(saved_recipe):
    # Arrange: load once, then rewrite the same path with different content
    from figrecipe._serializer import _load

    _load.load_recipe(saved_recipe)
    text = saved_recipe.read_text()
    # Act
    saved_recipe.write_text(text.replace("id: line", "id: renamed_line"))
    after = _load.load_recipe(saved_recipe)
    # Assert: the cache is keyed by content, so the edit is seen at once
    assert _call_ids(after) == ["renamed_line"]


def test_parse_cache_is_bounded():
    # Arrange
    from figrecipe._serializer import _load

    _load.clear_recipe_parse_cache()
    # Act
    for i in range(_load._PARSE_CACHE_MAX + 10):
        _load.parse_recipe_text(f"value: {i}\n")
    # Assert
    assert _load.recipe_parse_cache_info()["size"] == _load._PARSE_CACHE_MAX


def test_cached_copy_keeps_ruamel_container_types():
    # Arrange
    from ruamel.yaml import YAML

    from figrecipe._serializer import _load

    _load.clear_recipe_parse_cache()
    text = "a: {b: [1, 2.5, x]}\n"
    fresh = YAML().load(text)
    _load.parse_recipe_text(text)
    # Act
    cached = _load.parse_recipe_text(text)
    # Assert
    assert [type(cached), type(cached["a"]), type(cached["a"]["b"])] == [
        type(fresh),
        type(fresh["a"]),
        type(fresh["a"]["b"]),
    ]


def test_cached_copy_keeps_anchored_nodes_shared():
    # Arrange
    from figrecipe._serializer import _load

    _load.clear_recipe_parse_cache()
    text = "a: &shared [1, 2]\nb: *shared\n"
    _load.parse_recipe_text(text)
    # Act
    cached = _load.parse_recipe_text(text)
    # Assert: as in a fresh parse, both keys refer to one list
    assert cached["a"] is cached["b"]


def test_parse_recipe_text_returns_independent_copies():
    # Arrange
    from figrecipe._serializer import _load

    _load.clear_recipe_parse_cache()
    first = _load.parse_recipe_text("a: [1, 2]\n")
    # Act
    first["a"].append(3)
    second = _load.parse_recipe_text("a: [1, 2]\n")
    # Assert
    assert list(second["a"]) == [1, 2]
