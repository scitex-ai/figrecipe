"""The figrecipe API declaration follows the operation contract, by derivation."""

import pytest

pytest.importorskip("scitex_sdk.app.api_ops")

from scitex_sdk.app.api_ops import operations  # noqa: E402

from figrecipe._rest import PLUGIN  # noqa: E402


def _render_op():
    return next(iter(operations(PLUGIN)))


def test_the_plugin_passes_the_contract_suite(_django):
    # Arrange: the suite's client sends Host "testserver". Another test in the
    # same xdist worker may have configured Django first with narrower
    # ALLOWED_HOSTS (then ``_django`` keeps those settings), which turned every
    # probe into a 400 DisallowedHost page.
    from django.test import override_settings
    from scitex_sdk.testing.api_contract import assert_contract

    # Act
    with override_settings(ALLOWED_HOSTS=["*"]):
        result = assert_contract(PLUGIN)
    # Assert
    assert result is None


def test_the_plugin_id_is_the_package_slug():
    # Arrange
    plugin = PLUGIN
    # Act
    plugin_id = plugin.id
    # Assert
    assert plugin_id == "figrecipe"


def test_render_has_the_derived_method_url_and_scope():
    # Arrange
    op = _render_op()
    # Act
    derived = (op.method, op.url, op.scope)
    # Assert
    assert derived == (
        "POST",
        "/api/v1/figrecipe/figures/render",
        "figrecipe:figures:read",
    )


def test_render_is_public_eligible():
    # Arrange
    op = _render_op()
    # Act
    exposure = op.exposure
    # Assert
    assert exposure == "public_eligible"


def test_render_is_a_synchronous_standard_cost_read():
    # Arrange
    op = _render_op()
    # Act
    shape = (op.success_status, op.compute_cost, op.access)
    # Assert
    assert shape == (200, "standard", "read")


def test_the_entry_point_names_the_plugin():
    # Arrange
    from importlib.metadata import entry_points

    # Act
    targets = {ep.name: ep.value for ep in entry_points(group="scitex.apis")}
    # Assert
    assert targets.get("figrecipe") == "figrecipe._rest:PLUGIN"
