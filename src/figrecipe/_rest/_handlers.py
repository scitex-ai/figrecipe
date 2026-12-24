#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/figrecipe/_rest/_handlers.py

"""Handler of ``figrecipe.figures.render``: a checked spec in, image bytes out.

Nothing is stored: the image travels back inline as base64. matplotlib's
state (pyplot's figure registry, rcParams, figrecipe's loaded style) is
process-global and :func:`figrecipe.render_spec_to_bytes` ends with
``plt.close("all")``, so renders take turns with every other drawing of the
process, run on the Agg backend, and inside an ``rc_context`` that pins
``text.usetex`` off (no TeX subprocess, whatever the host's rc says) and
restores every rcParam afterwards.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import struct

from scitex_sdk.app.api_exec import ApiProblem

from .._host._turn import HostBusy, HostTookTooLong, drawing
from ._spec_validate import SpecRefused, render_form, validate_spec

FORMATS = {"png": "image/png", "svg": "image/svg+xml", "pdf": "application/pdf"}
DPI_RANGE = (50, 600)
DEFAULT_DPI = 300
#: Output cap (bytes) for members; the public profile's ``max_output_bytes`` narrows it.
MEMBER_MAX_OUTPUT_BYTES = 20_000_000
#: Estimated raster size cap (pixels); a tight bbox may add a margin on top.
PUBLIC_MAX_PIXELS = 25_000_000
MEMBER_MAX_PIXELS = 60_000_000
_MM_PER_INCH = 25.4
_PT_PER_INCH = 72.0



def _limit(call, name: str, default):
    limits = call.limits
    value = limits.get(name) if limits is not None else None
    return default if value is None else min(value, default)


def _refusal(exc: SpecRefused) -> ApiProblem:
    if exc.errors:
        return ApiProblem(
            400,
            "figrecipe.invalid_spec",
            f"the spec is not valid ({len(exc.errors)} problem(s)): "
            f"{exc.errors[0]['message']}",
            errors=exc.errors,
        )
    return ApiProblem(
        413,
        "figrecipe.limits_exceeded",
        "the spec exceeds this caller's limits: "
        + "; ".join(e["message"] for e in exc.limits),
        errors=exc.limits,
    )


def spec_digest(spec: dict) -> str:
    """sha256 of the canonical (checked) spec as sorted, compact JSON."""
    raw = json.dumps(spec, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def render_figure(call) -> dict:
    """``POST figures/render``: validate, render under the lock, return inline."""
    params = call.params
    fmt = params.get("format", "png")
    dpi = params.get("dpi", DEFAULT_DPI)
    if not DPI_RANGE[0] <= dpi <= DPI_RANGE[1]:
        raise ApiProblem(
            400,
            "figrecipe.invalid_spec",
            f"dpi must be between {DPI_RANGE[0]} and {DPI_RANGE[1]}",
            errors=[{"field": "dpi", "code": "range", "message": "out of range"}],
        )
    public = call.limits is not None
    try:
        checked = validate_spec(
            params["spec"],
            max_values=call.limits.max_values if public else None,
            max_panels=call.limits.get("max_panels") if public else None,
        )
    except SpecRefused as exc:
        raise _refusal(exc) from None
    # Vector formats embed image-like plots as rasters at this dpi too.
    _check_pixels(checked, dpi, PUBLIC_MAX_PIXELS if public else MEMBER_MAX_PIXELS)
    image, axes_mm = _render(render_form(checked.spec), dpi, fmt)
    max_bytes = _limit(call, "max_output_bytes", MEMBER_MAX_OUTPUT_BYTES)
    if len(image) > max_bytes:
        raise ApiProblem(
            413,
            "figrecipe.output_too_large",
            f"the rendered {fmt} is {len(image)} bytes; the limit is {max_bytes}",
        )
    width_mm, height_mm = output_size_mm(image, fmt, dpi)
    return {
        "format": fmt,
        "media_type": FORMATS[fmt],
        "content_base64": base64.b64encode(image).decode("ascii"),
        "bytes": len(image),
        "width_mm": width_mm,
        "height_mm": height_mm,
        "axes_width_mm": axes_mm[0],
        "axes_height_mm": axes_mm[1],
        "spec_digest": spec_digest(checked.spec),
    }


def _check_pixels(checked, dpi: int, cap: int) -> None:
    pixels = (checked.width_mm * dpi / _MM_PER_INCH) * (
        checked.height_mm * dpi / _MM_PER_INCH
    )
    if pixels > cap:
        raise ApiProblem(
            413,
            "figrecipe.limits_exceeded",
            f"about {int(pixels)} pixels at dpi {dpi}; the limit is {cap}",
            errors=[
                {
                    "field": "dpi",
                    "code": "too_many_pixels",
                    "message": "lower dpi or size",
                }
            ],
        )


def _render(spec: dict, dpi: int, fmt: str) -> tuple:
    try:
        return _render_in_turn(spec, dpi, fmt)
    except HostBusy as exc:
        raise ApiProblem(
            exc.status, "api.unavailable", str(exc), retryable=True
        ) from None
    except HostTookTooLong as exc:
        raise ApiProblem(422, "figrecipe.took_too_long", str(exc)) from None


def _render_in_turn(spec: dict, dpi: int, fmt: str) -> tuple:
    """The image, and width and height of one panel's axes in mm."""
    import matplotlib

    from .._render import render_spec_to_bytes

    with drawing():
        if matplotlib.get_backend().lower() != "agg":
            import matplotlib.pyplot as plt

            plt.switch_backend("Agg")
        with matplotlib.rc_context({"text.usetex": False}):
            try:
                axes_mm = []
                image = render_spec_to_bytes(
                    spec, dpi=dpi, fmt=fmt, axes_mm=axes_mm, whole_page=True
                )
                return image, axes_mm[0]
            except Exception as exc:  # noqa: BLE001 - the renderer's own refusal
                import matplotlib.pyplot as plt

                plt.close("all")
                message = str(exc).splitlines()[0][:200] if str(exc) else ""
                raise ApiProblem(
                    422,
                    "figrecipe.render_failed",
                    f"the spec is valid but could not be drawn: "
                    f"{type(exc).__name__}: {message}",
                ) from None


_SVG_SIZE = re.compile(rb'<svg[^>]*?\swidth="([0-9.]+)pt"[^>]*?\sheight="([0-9.]+)pt"')
_PDF_BOX = re.compile(rb"/MediaBox\s*\[\s*0\s+0\s+([0-9.]+)\s+([0-9.]+)\s*\]")


def output_size_mm(image: bytes, fmt: str, dpi: int) -> tuple:
    """The size of the rendered image in mm, read from the image itself."""
    if fmt == "png":
        width_px, height_px = struct.unpack(">II", image[16:24])
        scale = _MM_PER_INCH / dpi
        return round(width_px * scale, 2), round(height_px * scale, 2)
    found = (_SVG_SIZE if fmt == "svg" else _PDF_BOX).search(
        image[:4096] if fmt == "svg" else image
    )
    if found is None:
        return None, None
    scale = _MM_PER_INCH / _PT_PER_INCH
    return round(float(found.group(1)) * scale, 2), round(
        float(found.group(2)) * scale, 2
    )


# EOF
