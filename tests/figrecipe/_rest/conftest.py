"""A minimal Django for the API tests, configured at fixture time.

``tests/figrecipe/_django/test_apps.py`` asserts at import that settings are
not configured, so nothing here runs during collection.
"""

import pytest

pytest.importorskip("scitex_sdk.app.api_ops")


@pytest.fixture(scope="session", autouse=True)
def _django():
    """Settings configured AND the app registry ready, whatever ran before.

    Another test module in the same process may have configured settings
    (with its own middleware) without leaving the registry populated; serving
    a request then fails with AppRegistryNotReady (the v0.46.0 release run).
    So the registry is checked on its own, and every test here (the SDK
    contract suite included) runs with it ready.
    """
    import django
    from django.apps import apps
    from django.conf import settings

    if not settings.configured:
        settings.configure(
            SECRET_KEY="figrecipe-api-tests",
            ALLOWED_HOSTS=["*"],
            INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth"],
            ROOT_URLCONF="tests.figrecipe._rest._host",
            SCITEX_APP_MODE="standalone",  # tests that run later are not in a host
        )
    if not apps.ready:
        django.setup()


@pytest.fixture(autouse=True)
def _own_request_settings(_django):
    """This package's API tests run with their own host and middleware.

    Settings another module configured first (its ALLOWED_HOSTS, its
    LocaleMiddleware) must not shape these requests: with them the SDK
    contract suite got Django's HTML 400 for the test host instead of the
    API's own answers (the v0.46.1 release run).
    """
    from django.test import override_settings

    with override_settings(ALLOWED_HOSTS=["*"], MIDDLEWARE=[]):
        yield


@pytest.fixture
def served(_django):
    from django.test import override_settings

    from tests.figrecipe._rest import _host

    with override_settings(**_host.HOOKS):
        yield
