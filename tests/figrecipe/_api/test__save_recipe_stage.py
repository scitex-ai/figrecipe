"""The recipe-stage helpers stay reachable from their new home and from _save."""


def test_rollback_helper_is_reexported_by_save():
    # Arrange
    from figrecipe._api import _save, _save_recipe_stage

    # Act
    reexported = _save._roll_back_image_side_on_recipe_failure
    # Assert
    assert reexported is _save_recipe_stage._roll_back_image_side_on_recipe_failure


def test_validation_reporter_is_used_by_save():
    # Arrange
    from figrecipe._api import _save, _save_recipe_stage

    # Act
    reexported = _save.validate_and_report
    # Assert
    assert reexported is _save_recipe_stage.validate_and_report
