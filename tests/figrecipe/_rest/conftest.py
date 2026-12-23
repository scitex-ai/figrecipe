"""A minimal Django for the API tests, configured at fixture time.

``tests/figrecipe/_django/test_apps.py`` asserts at import that settings are
not configured, so nothing here runs during collection.
"""

import pytest

pytest.importorskip("scitex_sdk.app.api_ops")


@pytest.fixture(scope="session")
def _django():
    import django
    from django.conf import settings

    if not settings.configured:
        settings.configure(
            SECRET_KEY="figrecipe-api-tests",
            ALLOWED_HOSTS=["*"],
            INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth"],
            ROOT_URLCONF="tests.figrecipe._rest._host",
            SCITEX_APP_MODE="standalone",  # tests that run later are not in a host
        )
    django.setup()  # also when an earlier test only configured the settings


@pytest.fixture
def served(_django):
    from django.test import override_settings

    from tests.figrecipe._rest import _host

    with override_settings(**_host.HOOKS):
        yield
