"""Who figrecipe works for: one researcher, or a host with many people."""

import os
import subprocess
import sys

import pytest

CHECK = "from figrecipe._host._hosting import is_hosted; print(is_hosted())"


def _answer(code=CHECK, **extra):
    """``is_hosted()`` in a fresh process, so no other test's Django shows."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("DJANGO_SETTINGS_MODULE", "FIGRECIPE_HOSTED")
        and not key.startswith("COVERAGE")
    }
    env.update(extra, PYTHONPATH=os.pathsep.join(p for p in sys.path if p))
    done = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=120,
    )
    return done.stdout.strip()


def test_a_plain_script_is_not_a_host():
    # Arrange
    extra = {}
    # Act
    answer = _answer(**extra)
    # Assert
    assert answer == "False"


@pytest.mark.parametrize(
    "extra, expected",
    [
        ({"FIGRECIPE_HOSTED": "1"}, "True"),
        ({"FIGRECIPE_HOSTED": "0"}, "False"),
        ({"DJANGO_SETTINGS_MODULE": "some_site.settings"}, "True"),
        ({"DJANGO_SETTINGS_MODULE": "figrecipe._django.settings"}, "False"),
        (
            {
                "DJANGO_SETTINGS_MODULE": "some_site.settings",
                "FIGRECIPE_HOSTED": "0",
            },
            "True",
        ),
    ],
)
def test_the_environment_can_declare_a_host(extra, expected):
    # Arrange
    given = extra
    # Act
    answer = _answer(**given)
    # Assert
    assert answer == expected


@pytest.mark.parametrize(
    "settings, expected",
    [("", "True"), ("SCITEX_APP_MODE='hub'", "True"), ("SCITEX_APP_MODE=None", "True")]
    + [("SCITEX_APP_MODE='standalone'", "False")],
)
def test_django_settings_decide(settings, expected):
    # Arrange
    code = f"from django.conf import settings; settings.configure({settings}); {CHECK}"
    # Act
    answer = _answer(code)
    # Assert
    assert answer == expected


def test_settings_that_do_not_load_count_as_a_host():
    # Arrange
    code = f"import django.conf; {CHECK}"
    # Act
    answer = _answer(code, DJANGO_SETTINGS_MODULE="no_such_site.settings")
    # Assert
    assert answer == "True"


# EOF
