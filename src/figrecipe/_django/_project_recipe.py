"""Check recipe file references before the hosted editor's scientific loader."""

from scitex_sdk.host import AccessError

from figrecipe._host._hosting import HostRefusal
from figrecipe._host._limits import MAX_RECIPE_BYTES, check_bytes


def validate_data(access, data, base, _seen=None):
    """Constrain serializer data references, including embedded subpanels."""
    # A YAML node may be shared by many parents; reading it once is enough.
    seen = set() if _seen is None else _seen
    if isinstance(data, (dict, list)):
        if id(data) in seen:
            return
        seen.add(id(data))
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, str) and (
                key == "csv_path"
                or (key == "data" and value.endswith((".csv", ".npz", ".npy")))
            ):
                try:
                    access.path(base / value)
                except (AccessError, OSError, ValueError) as exc:
                    raise AccessError(
                        "Recipe data is outside the selected project", 403
                    ) from exc
            validate_data(access, value, base, seen)
    elif isinstance(data, list):
        for item in data:
            validate_data(access, item, base, seen)


def validate_recipe(access, path):
    if not path.exists():
        return  # The handler retains its normal missing-file response.
    # The core loader extracts ZIPs outside the workspace. Until it accepts a
    # confined extraction capability, keep this local-editor feature standalone.
    if path.suffix.lower() == ".zip":
        raise AccessError("ZIP recipes require the standalone editor", 501)
    from ruamel.yaml import YAML

    from figrecipe._utils._bundle import resolve_recipe_path

    from figrecipe._host._project_files import open_named, project_files

    try:
        with project_files(access.root):
            resolved, _ = resolve_recipe_path(path)
    except HostRefusal as exc:
        raise AccessError("Recipe is outside the selected project", 403) from exc
    except (FileNotFoundError, ValueError):
        return
    try:
        resolved = access.path(resolved)
        # reproduce() automatically reads this sibling before the editor binds
        # its file backend, so validating it after loading would be too late.
        access.path(resolved.with_suffix(".overrides.json"))
    except (AccessError, OSError, ValueError) as exc:
        raise AccessError("Recipe is outside the selected project", 403) from exc
    from ruamel.yaml.error import YAMLError

    try:
        with project_files(access.root), open_named(resolved, "r") as stream:
            text = stream.read()
        check_bytes(len(text), path, MAX_RECIPE_BYTES)
        data = YAML(typ="safe").load(text)
    except (YAMLError, UnicodeDecodeError) as exc:
        raise AccessError("Invalid recipe YAML", 400) from exc
    # The loader looks for data beside the real recipe, then beside a link
    # to it (see ``_serializer._load._data_base_dirs``): confine both.
    for base in dict.fromkeys((resolved.parent, path.parent)):
        validate_data(access, data, base)
