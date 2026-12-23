#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The chat endpoints must not 500 when the editor has no database.

The standalone editor runs with no DATABASES entry -- Django's dummy backend --
because figrecipe stores nothing of its own. But INSTALLED_APPS registers
ScitexAppChatConfig (scitex_app._chat), whose views issue real ORM queries, and
the handler registry routes api/chat/* to them. Measured on develop d90cea4
(2026-09-06, reported by scitex-app):

    GET /api/chat/sessions/ -> 500
    {"error": "settings.DATABASES is improperly configured. Please supply the
      ENGINE value. Check settings documentation for more details."}

Every call, and with a Django settings diagnostic in the response body.

The handlers now check for a usable database first. The control that matters is
the last test: a gate that switched the feature off everywhere would satisfy
all the others perfectly, and would silently break the hosted editor, where
these same handlers run against a real database.
"""

import os

import pytest

django = pytest.importorskip("django")


@pytest.fixture(scope="module", autouse=True)
def _django_ready():
    # These tests drive Django's test Client / override_settings, which need a
    # populated app registry. Call django.setup() here — idempotent (a no-op if
    # a sibling test in the same xdist worker already set it up) — so this file
    # is self-sufficient regardless of which worker it lands on. Relying on a
    # co-located file to have set up Django is an order-dependency: under
    # `pytest -n N --dist load` the distribution shifts whenever a new test
    # file is added, and this module then runs on a worker that never set up.
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()


@pytest.fixture
def client():
    """A test client whose host is allowed -- SCOPED, not assigned.

    Assigning settings.ALLOWED_HOSTS directly leaks into every later test in
    the session: it broke the four test_settings.py cases that assert a bad
    host IS refused, because by the time they ran every host was allowed.
    override_settings restores on exit.
    """
    from django.test import Client, override_settings

    with override_settings(ALLOWED_HOSTS=["*"]):
        yield Client()


def test_import__django_handlers_module():
    # Arrange
    module_path = "figrecipe._django.handlers.chat"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


# ── standalone: the endpoints answer, they do not fail ───────────────────────


def test_session_list_does_not_return_an_unhandled_500(client):
    """500 was the bug. 501 is the deliberate answer -- and is also 5xx.

    This test first read `status_code < 500`, which contradicted the 501 test
    two functions down: no response could satisfy both. Naming the actual
    defect (an unhandled 500 from the ORM) instead of a code range fixes it.
    """
    # Arrange
    path = "/api/chat/sessions/"
    # Act
    response = client.get(path)
    # Assert
    assert response.status_code != 500


def test_session_list_reports_not_implemented(client):
    """501: the endpoint exists in the API, this deployment does not serve it."""
    # Arrange
    path = "/api/chat/sessions/"
    # Act
    response = client.get(path)
    # Assert
    assert response.status_code == 501


@pytest.mark.parametrize("leak", ["DATABASES", "ENGINE", "ImproperlyConfigured"])
def test_response_body_carries_no_django_internals(client, leak):
    """A 500 leaked the settings diagnostic to the browser. Never again."""
    # Arrange
    path = "/api/chat/sessions/"
    # Act
    body = client.get(path).content.decode("utf-8", "replace")
    # Assert
    assert leak not in body


def test_chat_stream_is_NOT_gated(client):
    """The control against an over-broad gate: streaming needs no database.

    The first version of this fix guarded all four chat handlers, which turned
    a working endpoint into a 501. Measured on develop with no DATABASES
    configured: POST here with a prompt returns 200 and streams, failing only
    on a missing API key. scitex-app predicted it from the import chain
    (_chat/_django.py -> ._sse, ._stream carry zero ORM references) and the
    measurement agreed. Only the SESSION handlers touch the ORM.

    A gate is supposed to disable what cannot work, not what it sits next to.
    """
    # Arrange
    import json

    path = "/api/chat/stream"
    # Act
    response = client.post(
        path, data=json.dumps({}), content_type="application/json"
    )
    # Assert
    assert response.status_code != 501


def test_the_message_names_the_feature_not_the_mechanism(client):
    # Arrange
    path = "/api/chat/sessions/"
    # Act
    body = client.get(path).content.decode("utf-8", "replace")
    # Assert
    assert "chat history is not available" in body


def test_a_host_keeps_no_shared_chat_history(client):
    # Arrange
    from django.test import RequestFactory, override_settings

    from figrecipe._django.handlers.chat import handle_api_session_list

    databases = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
    request = RequestFactory().get("/api/chat/sessions/")
    # Act
    with override_settings(SCITEX_APP_MODE="hub", DATABASES=databases):
        response = handle_api_session_list(request, None)
    # Assert
    assert response.status_code == 501


# ── the control: the gate must NOT fire where a database exists ──────────────


def test_the_gate_stands_down_when_a_database_is_configured():
    """Without this, a gate that disables the feature everywhere still passes."""
    # Arrange
    from django.test import override_settings

    from figrecipe._django.handlers.chat import _database_is_configured

    real_db = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": "never_connected_to",
        }
    }
    # Act
    with override_settings(DATABASES=real_db):
        gated = not _database_is_configured()
    # Assert
    assert gated is False


def test_the_gate_fires_on_the_dummy_backend():
    # Arrange
    from django.test import override_settings

    from figrecipe._django.handlers.chat import _database_is_configured

    dummy = {"default": {"ENGINE": "django.db.backends.dummy"}}
    # Act
    with override_settings(DATABASES=dummy):
        configured = _database_is_configured()
    # Assert
    assert configured is False


# ── the OTHER router: views.py prefix-matches and imports the wrappers ───────
#
# api/chat/sessions/ reaches handle_api_session_list through the HANDLERS
# registry. The parameterized URLs do NOT: views.py prefix-matches
# "api/chat/sessions/" and imports handle_api_session_detail and
# handle_api_session_messages directly, so two of the three ORM-touching
# handlers are reachable only that way (reported by scitex-app, 2026-09-06).
#
# They are covered because the check lives in the handler FUNCTIONS, which is
# what views.py imports -- not in the registry dict. That is a property of the
# import, not a guarantee: if views.py ever imports the raw scitex_app views
# instead of these wrappers, the coverage disappears silently. These tests are
# here to make that failure loud.


@pytest.mark.parametrize(
    "path",
    [
        "/api/chat/sessions/1/",
        "/api/chat/sessions/1/messages/",
        "/api/chat/sessions/1/messages",
    ],
)
def test_the_prefix_matched_routes_are_guarded_too(client, path):
    # Arrange
    expected = 501
    # Act
    response = client.get(path)
    # Assert
    assert response.status_code == expected


@pytest.mark.parametrize(
    "path", ["/api/chat/sessions/1/", "/api/chat/sessions/1/messages/"]
)
def test_the_prefix_matched_routes_leak_no_internals(client, path):
    """views.py's catch-all returns str(e) verbatim -- so never reach it."""
    # Arrange
    forbidden = ("ImproperlyConfigured", "ENGINE", "DATABASES")
    # Act
    body = client.get(path).content.decode("utf-8", "replace")
    # Assert
    assert not [k for k in forbidden if k in body]


# EOF
