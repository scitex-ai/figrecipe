"""Error text sent to the browser never carries an absolute server path."""

from pathlib import Path


def test_path_inside_the_project_becomes_project_relative():
    # Arrange
    from figrecipe._django._error_hygiene import redact_paths

    text = "missing: /srv/users/a/proj/study/figures/x_data/a.csv (see log)"
    # Act
    result = redact_paths(text, [Path("/srv/users/a/proj/study")])
    # Assert
    assert result == "missing: figures/x_data/a.csv (see log)"


def test_path_outside_the_project_is_hidden():
    # Arrange
    from figrecipe._django._error_hygiene import redact_paths

    text = "boom in /usr/lib/python3/site-packages/foo.py"
    # Act
    result = redact_paths(text, [Path("/srv/users/a/proj/study")])
    # Assert
    assert result == "boom in [server path]"


def test_urls_and_relative_paths_are_kept():
    # Arrange
    from figrecipe._django._error_hygiene import redact_paths

    text = "see https://scitex.ai/docs/x and figures/a.yaml or 1/2"
    # Act
    result = redact_paths(text, [Path("/srv")])
    # Assert
    assert result == text


def test_quoted_absolute_path_is_redacted():
    # Arrange
    from figrecipe._django._error_hygiene import redact_paths

    text = "File not found: '/srv/p/figures/a.yaml'"
    # Act
    result = redact_paths(text, [Path("/srv/p")])
    # Assert
    assert result == "File not found: 'figures/a.yaml'"


def test_project_root_itself_becomes_dot():
    # Arrange
    from figrecipe._django._error_hygiene import redact_paths

    # Act
    result = redact_paths("cannot list /srv/p", [Path("/srv/p")])
    # Assert
    assert result == "cannot list ."
