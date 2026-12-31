"""`figrecipe dev skills` — list / get / install agent-facing skills.

Federated (PS-217): the Click group is scitex-dev's shared
``skills_click_group`` primitive bound to the ``figrecipe`` package —
no hand-rolled copy. Registration (under ``figrecipe dev skills`` plus
the top-level deprecation alias) stays in ``figrecipe._cli.__init__``.
"""

from __future__ import annotations

from dataclasses import replace

from scitex_dev.cli import skills_click_group


def _set_skill_examples(group):
    """Advertise FigRecipe skill IDs and the canonical command path."""
    get = group.commands["get"]
    if not hasattr(get, "_help_spec"):
        return

    from scitex_dev._ecosystem.help_spec import Example

    prefix = "{prog} dev skills"
    install = "install" if "install" in group.commands else "export"
    examples = {
        "list": (
            Example(f"{prefix} list", "List skill IDs."),
            Example(f"{prefix} list --json", "List skill IDs as JSON."),
        ),
        "get": (
            Example(f"{prefix} get 02_quick-start", "Read the FigRecipe quick start."),
            Example(f"{prefix} get 02_quick-start --json", "Read the skill as JSON."),
        ),
        # The shared factory registers the same command for install and export.
        install: (
            Example(f"{prefix} {install} --dry-run", "Preview the files to install."),
            Example(f"{prefix} {install} --dry-run --json", "Preview as JSON."),
        ),
    }
    for name, command_examples in examples.items():
        command = group.commands[name]
        command._help_spec = replace(command._help_spec, examples=command_examples)


skills_group = skills_click_group(package="figrecipe")
_set_skill_examples(skills_group)

__all__ = ["skills_group"]
