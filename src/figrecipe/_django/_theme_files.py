"""Find editable figure themes within the editor's configuration scope."""

import os
import re
from pathlib import Path

from scitex_config._ecosystem import local_state

from figrecipe.styles._style_loader import _PRESET_ALIASES, list_presets

_THEME_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def theme_files(request, editor):
    """Return project themes, with user themes as defaults in standalone mode."""
    access = getattr(request, "_figrecipe_project", None)
    if access is not None:
        directories = (access.path(".scitex/figrecipe/styles"),)
    else:
        working_dir = editor.working_dir if editor is not None else Path.cwd()
        start = Path(os.environ.get("FIGRECIPE_WORKING_DIR") or working_dir)
        project = local_state.find_project_scope("figrecipe", start=start)
        directories = [local_state.user_root().expanduser() / "figrecipe/styles"]
        if project is not None:
            directories.append(project / "styles")

    reserved = set(list_presets()) | _PRESET_ALIASES.keys()
    files = {}
    for directory in directories:
        directory = directory.resolve()
        for style_file in sorted(directory.glob("*.yaml")):
            name = style_file.stem.upper()
            resolved = style_file.resolve()
            if (
                name not in reserved
                and _THEME_NAME.fullmatch(name)
                and resolved.is_relative_to(directory)
                and resolved.is_file()
            ):
                files[name] = resolved
    return files
