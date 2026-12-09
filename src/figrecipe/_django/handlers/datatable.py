#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Datatable handlers: data, plot, import."""

import json

from ..._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc


try:
    from django.http import JsonResponse
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

logger = slogging.getLogger(__name__)


def _dtype(values):
    present = [v for v in values if v is not None and v != ""]
    numeric = all(
        isinstance(v, (int, float)) and not isinstance(v, bool) for v in present
    )
    return "numeric" if numeric else "string"


def _call_table_columns(call_id):
    """Table column names carrying one recorded call's data.

    Single source for the ``{call_id}_x`` / ``{call_id}_y`` convention used
    both when the record branch builds the table and when the element-data
    map resolves an element back to its columns.
    """
    return [f"{call_id}_x", f"{call_id}_y"]


def _element_data_map(editor, names, rows, source):
    """Element key -> ``{columns, row_indices}`` into the CURRENT table.

    Joins three runtime facts: the hitmap ``_color_map`` (element key ->
    ``call_id``, plus ``layer_index`` for container sub-elements), the live
    figure record (call id -> data), and the table the Data pane is showing.
    An element is OMITTED when its call contributes no column to the current
    table (e.g. a record-call element while an imported table is showing and
    no provenance links them) -- no false highlights.

    Row granularity: series artists (line/scatter/...) cover every row of
    their columns. Container sub-elements (bars) resolve to a single row
    only when that row is provable -- exactly one call of that function in
    the record and a valid ``layer_index`` -- else all rows of the call's
    columns. A wrong single row is worse than a coarse one.
    """
    color_map = getattr(editor, "_color_map", None) or {}
    if not color_map or not names:
        return {}
    record = getattr(getattr(editor, "fig", None), "record", None)
    calls_by_id = {}
    if record is not None:
        for ax_record in getattr(record, "axes", {}).values():
            for call in getattr(ax_record, "calls", []):
                cid = getattr(call, "id", None) or getattr(call, "call_id", None)
                if cid and cid not in calls_by_id:
                    calls_by_id[cid] = call
    if not calls_by_id:
        return {}
    func_count = {}
    for call in calls_by_id.values():
        func = getattr(call, "function", "")
        func_count[func] = func_count.get(func, 0) + 1
    sidecar = getattr(editor, "_plot_source_columns", None) or {}
    name_set = set(names)
    n_rows = len(rows)
    element_map = {}
    for key, entry in color_map.items():
        if not isinstance(entry, dict):
            continue
        call = calls_by_id.get(entry.get("call_id"))
        if call is None:
            continue
        if source in ("import", "project"):
            prov = sidecar.get(entry.get("call_id")) or {}
            wanted = []
            if prov.get("x"):
                wanted.append(prov["x"])
            wanted.extend(prov.get("y") or [])
            columns = [c for c in wanted if c in name_set]
        else:
            columns = [c for c in _call_table_columns(entry["call_id"]) if c in name_set]
        if not columns:
            continue
        row_indices = list(range(n_rows))
        layer = entry.get("layer_index")
        if (
            isinstance(layer, int)
            and 0 <= layer < n_rows
            and func_count.get(getattr(call, "function", ""), 0) == 1
            and entry.get("type") in ("bar", "hist")
        ):
            row_indices = [layer]
        element_map[key] = {"columns": columns, "row_indices": row_indices}
    return element_map


def _table_response(names, rows, source, revision, element_data_map=None, chunks=None, recipe_path=None):
    """The editor store reads ``columns[].name`` and positional ``rows``.

    ``revision`` is the stored table's current revision (opaque string) when
    the table came from the project, else None. The pane sends it back as
    ``base_revision`` so a write based on a superseded table is refused (409)
    instead of silently discarding newer edits.
    """
    columns = [
        {"name": name, "dtype": _dtype([row[i] for row in rows if i < len(row)])}
        for i, name in enumerate(names)
    ]
    body = {"columns": columns, "rows": rows, "source": source, "revision": revision}
    # The map is genuinely optional: omit it when empty so responses without
    # any element->data links stay byte-identical to the old contract.
    if element_data_map:
        body["element_data_map"] = element_data_map
    if chunks is not None:
        body["chunks"] = chunks
        body["recipe_path"] = recipe_path
    return JsonResponse(body)


def handle_datatable_data(request, editor):
    from .._project_access import client_path
    from ._data_chunks import table_chunks

    names, rows, source, revision = _current_table(editor)
    chunks = table_chunks(editor, names, rows, source, revision, request=request)
    for chunk in chunks:
        for column in chunk["columns"]:
            index = names.index(column["name"])
            column["dtype"] = _dtype([row[index] for row in rows if index < len(row)])
    return _table_response(
        names,
        rows,
        source,
        revision,
        _element_data_map(editor, names, rows, source),
        chunks,
        client_path(request, getattr(editor, "recipe_path", None) or ""),
    )


def _project_working_dir(editor, is_selected):
    """The selected project dir to attach data to, or None when there is none.

    ``EditorState.working_dir`` falls back to the process CWD, which is not a
    project the user chose, so it only counts when it differs from the CWD.
    """
    working_dir = getattr(editor, "working_dir", None)
    return working_dir if is_selected(working_dir) else None


def _current_table(editor):
    """The table the Data pane shows, as ``(names, rows, source, revision)``.

    Order: the table this PROJECT has stored, then this session's in-memory
    import, then the figure's recorded data. The stored table comes first
    because it is the edit the user made — and, unlike ``imported_table``, which
    lives on one EditorState in one process, it survives a server restart and is
    visible to any process opening the same project (Private Beta spec: project
    data stays connected to the project).

    ``revision`` is the stored table's revision when ``source`` is
    ``"project"``, else None: only the project copy has cross-client
    staleness to guard.
    """
    from figrecipe._django._project_table import (
        is_selected_project_dir,
        load_project_table,
        table_revision,
    )
    from figrecipe._editor._helpers import to_json_serializable

    stored = load_project_table(
        getattr(editor, "recipe_path", None),
        _project_working_dir(editor, is_selected_project_dir),
    )
    if stored:
        names, rows = stored
        revision = table_revision(
            getattr(editor, "recipe_path", None),
            _project_working_dir(editor, is_selected_project_dir),
        )
        return names, rows, "project", revision

    imported = getattr(editor, "imported_table", None)
    if imported:
        return imported["names"], imported["rows"], "import", None

    if not hasattr(editor.fig, "record") or not editor.fig.record:
        return [], [], "empty", None

    record = editor.fig.record
    columns = []
    data_rows = []

    def _values(value):
        """Reduce a recorded plot argument to a JSON-safe list.

        A recorded arg is not the bare array: it is a mapping. Two shapes
        occur, depending on whether the figure is live (in memory) or was
        `reproduce`d from a recipe:
          - inline / reproduced-CSV: ``{"name", "data": <list>, "dtype"}``
          - file-backed live:        ``{"name", "data": "__FILE__", "dtype",
            "_array": <ndarray>}``  (the values sit in ``_array`` until saved)
        Passing the whole mapping to `to_json_serializable` returns the mapping
        itself, so the caller's `isinstance(list)` check silently fails and the
        row is never built — columns registered, data empty. Pull the payload:
        ``_array`` when present (the live case), else ``data``; skip the
        ``"__FILE__"`` sentinel, which carries no values of its own.
        """
        if value is None:
            return None
        if isinstance(value, dict):
            payload = value.get("_array")
            if payload is None:
                payload = value.get("data")
            if payload is None:
                return None
            # The "__FILE__" sentinel is a string and carries no values of its
            # own (the real data lives in _array, handled above); compare it
            # as a string only so an ndarray payload never hits `==`.
            if isinstance(payload, str) and payload == "__FILE__":
                return None
            value = payload
        return to_json_serializable(value)

    for ax_key, ax_record in record.axes.items():
        for call in getattr(ax_record, "calls", []):
            kwargs = getattr(call, "kwargs", {})
            args = getattr(call, "args", [])
            func = getattr(call, "function", "")

            x_data = kwargs.get("x") or (args[0] if len(args) > 0 else None)
            y_data = kwargs.get("y") or (args[1] if len(args) > 1 else None)

            if x_data is not None and y_data is not None:
                call_id = (
                    getattr(call, "call_id", None) or getattr(call, "id", None) or func
                )
                x_col, y_col = _call_table_columns(call_id)
                if x_col not in columns:
                    columns.extend([x_col, y_col])
                x_list = _values(x_data)
                y_list = _values(y_data)
                if isinstance(x_list, list) and isinstance(y_list, list):
                    for i, (xv, yv) in enumerate(zip(x_list, y_list)):
                        while len(data_rows) <= i:
                            data_rows.append({})
                        data_rows[i][x_col] = xv
                        data_rows[i][y_col] = yv

    rows = [[row.get(col) for col in columns] for row in data_rows]
    return columns, rows, "record", None


def _columns_from_table(editor, wanted):
    names, rows, _, _ = _current_table(editor)
    return {
        name: [row[i] for row in rows if i < len(row) and row[i] not in (None, "")]
        for i, name in enumerate(names)
        if name in wanted
    }


def _first_empty_axis(rec_axes):
    """A blank panel is filled in place rather than squeezed beside a new one."""
    for i, ax in enumerate(rec_axes):
        if not ax.has_data():
            return i
    return None


def handle_datatable_plot(request, editor):
    """Plot from datatable column selections.

    With an ``x`` key, ``columns`` are the Y columns and ``x`` names the X
    column (``null`` plots against the row number); without it X is guessed by
    column name. ``data`` may be omitted, in which case the values come from
    the table the Data pane is showing.
    """
    from figrecipe._editor._helpers import render_with_overrides

    from .core import _persist_recipe_snapshot, _regen_hitmap

    data = json.loads(request.body) if request.body else {}
    x_column = data.get("x")
    columns = data.get("columns", [])
    x_mode = "guess"
    if "x" in data:
        x_mode = "first" if x_column else "index"
    if x_column and columns:
        columns = [x_column] + [c for c in columns if c != x_column]
    plot_data = data.get("data") or _columns_from_table(editor, columns)
    plot_type = data.get("plot_type", "line")
    target_axis = data.get("target_axis")

    if not columns:
        return JsonResponse({"error": "Please select columns to plot"}, status=400)
    if not plot_data:
        return JsonResponse(
            {"error": "No data available. Drop CSV/TSV data first."}, status=400
        )
    if not any(len(plot_data.get(col, [])) > 0 for col in columns):
        return JsonResponse({"error": "Selected columns have no data"}, status=400)

    try:
        fig = editor.fig
        rec_axes = fig.flat
        axes = fig.get_axes()
        if target_axis is None:
            target_axis = _first_empty_axis(rec_axes)

        if target_axis is not None and target_axis < len(rec_axes):
            ax = rec_axes[target_axis]
        else:
            n_axes = len(axes)
            if n_axes == 0:
                mpl_ax = fig.add_subplot(111)
            else:
                current_w, current_h = fig.get_size_inches()
                fig.set_size_inches(current_w + 60 / 25.4, current_h)
                n_cols = n_axes + 1
                margin, spacing = 0.08, 0.05
                panel_w = (1 - 2 * margin - (n_cols - 1) * spacing) / n_cols
                for i, old_ax in enumerate(axes):
                    old_ax.set_position(
                        [margin + i * (panel_w + spacing), 0.15, panel_w, 0.75]
                    )
                mpl_ax = fig.add_axes(
                    [margin + n_axes * (panel_w + spacing), 0.15, panel_w, 0.75]
                )

            # Wrap in RecordingAxes
            from figrecipe._wrappers._axes import RecordingAxes

            position = (len(rec_axes), 0)
            ax = RecordingAxes(mpl_ax, fig._recorder, position=position)
            fig._axes.append([ax])

        from figrecipe._editor._datatable_plot_handlers import dispatch_plot

        def _recorded_call_ids(figure):
            seen = set()
            record = getattr(figure, "record", None)
            if record is not None:
                for ax_record in getattr(record, "axes", {}).values():
                    for call in getattr(ax_record, "calls", []):
                        cid = getattr(call, "id", None) or getattr(
                            call, "call_id", None
                        )
                        if cid:
                            seen.add(cid)
            return seen

        known_ids = _recorded_call_ids(fig)
        try:
            dispatch_plot(ax, plot_type, plot_data, columns, x_mode=x_mode)
        except ValueError as e:
            return JsonResponse({"error": str(e)}, status=400)

        # Provenance the record itself cannot keep: which NAMED table columns
        # this UI plot drew from (the record stores arrays, not names), so a
        # later datatable/data can link the new element back to its columns.
        # Session-scoped, like the imported table itself.
        sidecar = getattr(editor, "_plot_source_columns", None)
        if sidecar is None:
            sidecar = {}
            editor._plot_source_columns = sidecar
        provenance = {"x": x_column, "y": [c for c in columns if c != x_column]}
        for new_id in _recorded_call_ids(fig) - known_ids:
            sidecar[new_id] = provenance

        if hasattr(editor, "_capture_axes_positions"):
            editor._initial_axes_positions = editor._capture_axes_positions()

        img, bboxes, size = render_with_overrides(
            editor.fig, editor.get_effective_style(), editor.dark_mode
        )
        _regen_hitmap(editor, size)

        # A UI plot is recipe content, not a preview tweak: persist the live
        # record (which already holds the new call) so the YAML and its data
        # refs stay replayable.
        saved = _persist_recipe_snapshot(editor, img)

        return JsonResponse(
            {
                "success": True,
                "image": img,
                "bboxes": bboxes,
                "img_size": {"width": size[0], "height": size[1]},
                "saved": saved,
            }
        )
    except Exception as e:
        logger.exception("[FigRecipe] datatable_plot failed")
        return JsonResponse({"error": f"Plot error: {type(e).__name__}"}, status=500)


def handle_datatable_import(request, editor):
    """Import CSV/TSV/JSON data into the datatable.

    ``base_revision`` (optional, opaque string from a ``datatable/data`` or
    import response) makes the write conditional: when the stored table no
    longer carries it, the write is refused with 409 carrying the CURRENT
    revision instead of silently discarding newer edits. Absent
    ``base_revision`` keeps the legacy blind write — the explicit-replace
    paths (file import, sample data) intend to overwrite whatever is stored.
    """
    import csv
    import io
    import json as _json

    data = json.loads(request.body) if request.body else {}
    content = data.get("content", "")
    fmt = data.get("format", "csv").lower()
    base_revision = data.get("base_revision")
    if base_revision is not None and not isinstance(base_revision, str):
        return JsonResponse(
            {"error": "base_revision must be the opaque revision string"}, status=400
        )

    try:
        if fmt == "json":
            parsed = _json.loads(content)
            if isinstance(parsed, list):
                if not parsed:
                    return JsonResponse({"columns": [], "rows": []})
                headers = list(parsed[0].keys())
                rows = [[obj.get(h) for h in headers] for obj in parsed]
            elif isinstance(parsed, dict):
                headers = list(parsed.keys())
                max_len = max(
                    len(v) if isinstance(v, list) else 1 for v in parsed.values()
                )
                rows = []
                for i in range(max_len):
                    row = []
                    for h in headers:
                        v = parsed[h]
                        row.append(
                            v[i]
                            if isinstance(v, list) and i < len(v)
                            else (v if i == 0 else None)
                        )
                    rows.append(row)
            else:
                return JsonResponse({"error": "Invalid JSON structure"}, status=400)
        else:
            delimiter = "\t" if fmt == "tsv" else ","
            reader = csv.reader(io.StringIO(content), delimiter=delimiter)
            lines = list(reader)
            if not lines:
                return JsonResponse({"columns": [], "rows": []})
            headers = lines[0]
            rows = []
            for line in lines[1:]:
                row = []
                for val in line:
                    try:
                        row.append(float(val))
                    except ValueError:
                        row.append(val)
                rows.append(row)

        # Kept on the editor so the follow-up datatable/data shows this table.
        editor.imported_table = {"names": list(headers), "rows": rows}

        # ...and written into the PROJECT, so the edit outlives this process and
        # stays attached to the recipe it belongs to (the in-memory attribute
        # alone is lost on restart and invisible to any other process).
        # Conditional on base_revision when the client sent one: a write based
        # on a superseded table is refused (409) rather than discarding the
        # newer edits another client stored meanwhile.
        from figrecipe._django._project_table import (
            TableRevisionConflict,
            is_selected_project_dir,
            save_project_table,
            table_revision,
        )

        recipe_path = getattr(editor, "recipe_path", None)
        project_working_dir = _project_working_dir(editor, is_selected_project_dir)
        try:
            save_project_table(
                recipe_path,
                project_working_dir,
                list(headers),
                rows,
                expected_revision=base_revision,
            )
        except TableRevisionConflict as exc:
            return JsonResponse(
                {
                    "error": "Table changed since it was read; reload and retry",
                    "revision": exc.current_revision,
                },
                status=409,
            )
        revision = table_revision(recipe_path, project_working_dir)

        columns = []
        for i, name in enumerate(headers):
            values = [row[i] for row in rows if i < len(row) and row[i] is not None]
            is_numeric = all(isinstance(v, (int, float)) for v in values)
            columns.append(
                {
                    "name": name,
                    "type": "numeric" if is_numeric else "string",
                    "index": i,
                }
            )

        return JsonResponse({"columns": columns, "rows": rows, "revision": revision})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)
