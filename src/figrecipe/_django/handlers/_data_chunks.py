"""Data chunks derive from recorded argument provenance, never tab position."""

from pathlib import Path


def table_chunks(editor, names, rows, source, revision, *, request=None):
    from .._project_access import client_path

    recipe = client_path(request, getattr(editor, "recipe_path", None) or "")
    recipe_name = Path(recipe).name or "figure.yaml"
    groups = {}

    def add(reference, kind, column):
        key = (reference, kind)
        if key not in groups:
            groups[key] = []
        if column in names and column not in groups[key]:
            groups[key].append(column)

    if source == "record":
        record = getattr(getattr(editor, "fig", None), "record", None)
        for axis in getattr(record, "axes", {}).values():
            for call in getattr(axis, "calls", []):
                cid = getattr(call, "call_id", None) or getattr(call, "id", None) or getattr(call, "function", "")
                args, kwargs = getattr(call, "args", []), getattr(call, "kwargs", {})
                for index, role in enumerate(("x", "y")):
                    argument = kwargs.get(role)
                    if argument is None and len(args) > index:
                        argument = args[index]
                    reference = argument.get("_source_file") if isinstance(argument, dict) else None
                    # Reproduced CSV/NPY arguments retain _source_file; inline
                    # arrays deliberately name the YAML, never a guessed CSV.
                    add(
                        client_path(request, reference or recipe_name),
                        "linked" if reference else "inline",
                        f"{cid}_{role}",
                    )
    elif source == "project":
        from .._project_table import project_table_path
        path = project_table_path(getattr(editor, "recipe_path", None), getattr(editor, "working_dir", None))
        for name in names:
            add(client_path(request, path) if path else "Imported data", source, name)
    elif source == "import":
        # _current_table uses this source only for an in-memory import. A
        # project CSV would have source="project"; do not invent a disk path.
        for name in names:
            add("Imported data", source, name)

    chunks = []
    for (reference, kind), columns in groups.items():
        if not columns:
            continue
        indices = [names.index(name) for name in columns]
        basename = Path(reference).name
        chunks.append({
            "id": f"{recipe}::{kind}::{reference}",
            "label": f"{basename} · inline" if kind == "inline" else basename,
            "kind": kind, "panel_path": recipe, "source_ref": reference,
            "columns": [{"name": name} for name in columns],
            "rows": [[row[i] if i < len(row) else None for i in indices] for row in rows],
            "source": source, "revision": revision,
        })
    return chunks
