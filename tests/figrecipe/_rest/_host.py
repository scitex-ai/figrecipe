"""Host pieces that serve the figrecipe plugin through the SDK path in tests.

The caller hook knows one member token; with no bearer the SDK makes the
caller anonymous (public class). The public tier enables
``figrecipe.figures.render`` under the ``figure-inline`` profile, as the hub
config does.
"""

from types import SimpleNamespace

from scitex_sdk.app.api_exec import ApiCaller
from scitex_sdk.app.api_plugin import ApiPluginRef

MEMBER_TOKEN = "member-key"
TIER = {"figrecipe.figures.render": {"public": True, "limits": "figure-inline"}}


def caller(request):
    token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if token != MEMBER_TOKEN:
        return None
    user = SimpleNamespace(username=token, pk=token, is_authenticated=True)
    return ApiCaller(user=user, scopes=("*",), via="token", token_id=token)


HOOKS = dict(
    ROOT_URLCONF=__name__,
    ALLOWED_HOSTS=["*"],
    SCITEX_API_CALLER=f"{__name__}.caller",
    SCITEX_API_PUBLIC_TIER=TIER,
    SCITEX_API_METER=None,
    SCITEX_API_RATE_LIMITER=None,
    SCITEX_API_IDEMPOTENCY_STORE="scitex_sdk.app.api_serve.InMemoryIdempotencyStore",
)

REF = ApiPluginRef(name="figrecipe", target="figrecipe._rest:PLUGIN", distribution="")


def __getattr__(name):
    # Built on first use: api_urlpatterns reads settings, which the
    # ``_django`` fixture configures after collection.
    if name == "urlpatterns":
        from scitex_sdk.app.api_serve import api_urlpatterns

        globals()["urlpatterns"] = api_urlpatterns([REF])
        return globals()["urlpatterns"]
    raise AttributeError(name)
