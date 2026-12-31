#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Resolve and carry the local copies named by native diagram recipes."""

from hashlib import sha256

from .._diagram._diagram._icon_packs import pack_of
from .._host._project_files import make_folder, open_named, replace_file
from ._clew import record_input, record_output

ICON_COPIES = "_diagram_icon_copies"


def _diagram_calls(data):
    """Yield native diagram calls, including calls in embedded panels."""
    axes = list(data.get("axes", {}).values())
    for axis in axes:
        for call in axis.get("calls", ()):
            kwargs = call.get("kwargs", {})
            diagram = kwargs.get("diagram_data") or kwargs.get("schematic_data")
            if call.get("function") in ("diagram", "schematic") and isinstance(
                diagram, dict
            ):
                yield kwargs, diagram
        axes.extend(
            panel["axes"] for panel in axis.get("subpanels") or () if panel.get("axes")
        )


def bind_diagram_icons(data, find_file):
    """Read verified icon copies while the recipe's backing files exist."""
    for kwargs, diagram in _diagram_calls(data):
        kwargs.pop(ICON_COPIES, None)
        copies = {}
        for icon in diagram.get("icons", ()):
            local_file = icon.get("local_file")
            digest = icon.get("sha256")
            if not (local_file and digest and pack_of(icon.get("source", ""))):
                continue
            path = find_file(local_file)
            if not path.is_file():
                continue
            with open_named(path) as stream:
                content = stream.read()
            if sha256(content).hexdigest() != digest:
                raise ValueError(
                    f"Icon {icon['source']!r} does not match its recipe SHA-256"
                )
            record_input(path)
            copies[icon["id"]] = (
                icon["source"],
                digest,
                path.suffix.lower(),
                content,
            )
        if copies:
            kwargs[ICON_COPIES] = copies


def save_diagram_icons(data, data_dir):
    """Copy verified icons beside the output and write portable references."""
    written = set()
    for kwargs, diagram in _diagram_calls(data):
        copies = kwargs.pop(ICON_COPIES, {})
        if not copies:
            continue
        updated_icons = []
        adjusted_files = {}
        for icon in diagram.get("icons", ()):
            saved = dict(icon)
            updated_icons.append(saved)
            copy = copies.get(icon["id"])
            if copy is None or copy[:2] != (icon.get("source"), icon.get("sha256")):
                continue
            _, _, suffix, content = copy
            target = data_dir / "icons" / f"{sha256(content).hexdigest()}{suffix}"
            if target not in written:
                make_folder(target.parent)
                replace_file(target, content)
                record_output(target)
                written.add(target)
            saved["local_file"] = target.relative_to(data_dir.parent).as_posix()
            adjusted_files[icon["id"]] = saved["local_file"]
        if adjusted_files:
            key = "diagram_data" if kwargs.get("diagram_data") else "schematic_data"
            assets = [
                {**asset, "file": adjusted_files[asset["id"]]}
                if asset.get("id") in adjusted_files
                else asset
                for asset in diagram.get("icon_assets", ())
            ]
            kwargs[key] = {**diagram, "icons": updated_icons, "icon_assets": assets}
