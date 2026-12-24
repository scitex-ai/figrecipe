"""Every way a spec could reach a file, code, or an unchecked kwarg is refused."""

import pytest

from figrecipe._rest._spec_validate import SpecRefused, render_form, validate_spec

LINE = {"type": "line", "x": [1, 2, 3], "y": [1, 4, 9]}


def _codes(spec, **caps):
    try:
        validate_spec(spec, **caps)
    except SpecRefused as exc:
        return {(e["field"], e["code"]) for e in exc.errors + exc.limits}
    return set()


def _first_message(spec):
    try:
        validate_spec(spec)
    except SpecRefused as exc:
        return exc.errors[0]["message"]
    return ""


def test_data_file_is_refused():
    # Arrange
    spec = {"plots": [{**LINE, "data_file": "/etc/passwd", "x": "a"}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].data_file", "unknown_key") in codes


def test_a_string_path_as_y_is_refused():
    # Arrange
    spec = {"plots": [{**LINE, "y": "/etc/hostname"}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].y", "string_not_allowed") in codes


def test_a_string_inside_a_data_array_is_refused():
    # Arrange
    spec = {"plots": [{**LINE, "x": [1, "/etc/hostname", 3]}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].x[1]", "string_not_allowed") in codes


def test_a_data_object_is_refused():
    # Arrange
    spec = {"plots": [{"type": "line", "data": {"x": "/etc/hostname"}}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].data", "type") in codes


def test_a_style_path_is_refused():
    # Arrange
    spec = {"figure": {"style": "../x.yaml"}, "plots": [LINE]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("figure.style", "enum") in codes


def test_an_absolute_style_path_is_refused():
    # Arrange
    spec = {"figure": {"style": "/tmp/SCITEX"}, "plots": [LINE]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("figure.style", "enum") in codes


def test_a_built_in_style_is_accepted():
    # Arrange
    spec = {"figure": {"style": "SCITEX_DARK"}, "plots": [LINE]}
    # Act
    codes = _codes(spec)
    # Assert
    assert codes == set()


def test_an_unknown_kwarg_like_transform_is_refused():
    # Arrange
    spec = {"plots": [{**LINE, "transform": "ax.transAxes"}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].transform", "unknown_key") in codes


def test_usetex_as_a_kwarg_is_refused():
    # Arrange
    spec = {"plots": [{**LINE, "usetex": True}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].usetex", "unknown_key") in codes


def test_an_unknown_top_level_key_is_refused():
    # Arrange
    spec = {"plots": [LINE], "output_path": "/tmp/x.png"}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("output_path", "unknown_key") in codes


def test_an_unknown_figure_key_is_refused():
    # Arrange
    spec = {"figure": {"dpi_path": "/x"}, "plots": [LINE]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("figure.dpi_path", "unknown_key") in codes


def test_an_unknown_axes_key_is_refused():
    # Arrange
    spec = {"axes": [{"row": 0, "col": 0, "data_file": "a.csv", "plots": [LINE]}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("axes[0].data_file", "unknown_key") in codes


def test_a_plot_type_outside_the_allow_list_is_refused():
    # Arrange
    spec = {"plots": [{**LINE, "type": "__class__"}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].type", "enum") in codes


def test_a_named_colormap_is_accepted():
    # Arrange
    spec = {"plots": [{"type": "imshow", "data": [[1, 2], [3, 4]], "cmap": "viridis"}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert codes == set()


def test_an_unnamed_colormap_is_refused():
    # Arrange
    spec = {"plots": [{"type": "imshow", "data": [[1, 2]], "cmap": "os.system"}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].cmap", "invalid_colormap") in codes


def test_a_wrongly_typed_kwarg_is_refused():
    # Arrange
    spec = {"plots": [{**LINE, "alpha": "0.5"}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].alpha", "type") in codes


def test_an_over_long_label_is_refused():
    # Arrange
    spec = {"plots": [LINE], "xlabel": "x" * 201}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("xlabel", "too_long") in codes


def test_mathtext_in_a_label_is_accepted():
    # Arrange
    spec = {"plots": [LINE], "xlabel": r"$\alpha^2$ (mV)"}
    # Act
    codes = _codes(spec)
    # Assert
    assert codes == set()


def test_too_many_values_for_the_public_cap_is_a_limit():
    # Arrange
    spec = {"plots": [{"type": "line", "y": [0.0] * 101}]}
    # Act
    codes = _codes(spec, max_values=100)
    # Assert
    assert codes == {("spec", "too_many_values")}


def test_too_many_panels_for_the_public_cap_is_a_limit():
    # Arrange
    spec = {"figure": {"nrows": 4, "ncols": 4, "width_mm": 200, "height_mm": 200}}
    # Act
    codes = _codes(spec, max_panels=12)
    # Assert
    assert codes == {("figure", "too_many_panels")}


def test_a_figure_size_outside_the_range_is_refused():
    # Arrange
    spec = {"figure": {"width_mm": 501}, "plots": [LINE]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("figure.width_mm", "range") in codes


def test_an_unsized_wide_grid_must_state_its_size():
    # Arrange
    spec = {"figure": {"ncols": 20}}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("figure", "figure_too_large") in codes


def test_an_axes_row_outside_the_grid_is_refused():
    # Arrange
    spec = {"figure": {"nrows": 1, "ncols": 2}, "axes": [{"row": 1, "plots": [LINE]}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("axes[0].row", "range") in codes


def test_a_non_finite_number_is_refused():
    # Arrange
    spec = {"plots": [{**LINE, "y": [1, float("inf"), 2]}]}
    # Act
    codes = _codes(spec)
    # Assert
    assert ("plots[0].y[1]", "type") in codes


def test_the_canonical_spec_holds_floats():
    # Arrange
    spec = {"plots": [{"type": "line", "y": [1, None, 3]}]}
    # Act
    checked = validate_spec(spec)
    # Assert
    assert checked.spec["plots"][0]["y"] == [1.0, None, 3.0]


def test_the_render_form_turns_null_into_nan():
    # Arrange
    checked = validate_spec({"plots": [{"type": "line", "y": [1, None]}]})
    # Act
    y = render_form(checked.spec)["plots"][0]["y"]
    # Assert
    assert y[1] != y[1]


def test_a_non_object_spec_is_refused():
    # Arrange
    spec = ["/etc/passwd"]
    # Act
    codes = _codes(spec)
    # Assert
    assert codes == {("spec", "type")}


@pytest.mark.parametrize("key", ["x", "y", "z", "u", "v", "y2", "y_lower", "yerr"])
def test_every_data_key_refuses_a_path_string(key):
    # Arrange
    spec = {"plots": [{**LINE, key: "/etc/hostname"}]}
    # Act
    codes = {c for _, c in _codes(spec)}
    # Assert
    assert "string_not_allowed" in codes


@pytest.mark.parametrize("spec", [{}, {"plots": []}, {"xlabel": "t"}, {"axes": [{"row": 0}]}])
def test_a_spec_that_draws_nothing_is_refused_with_what_it_needs(spec):
    # Arrange
    needed = "at least one plot"
    # Act
    message = _first_message(spec)
    # Assert
    assert needed in message


def test_labels_is_answered_with_the_keys_that_exist():
    # Arrange
    spec = {"plots": [{"type": "line", "y": [1, 2]}], "labels": {"x": "t"}}
    # Act
    message = _first_message(spec)
    # Assert
    assert "use xlabel, ylabel and title" in message
