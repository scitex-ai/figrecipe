#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/figrecipe/_rest/__init__.py

"""The figrecipe REST API and MCP tools, declared once (scitex-sdk ``ApiPlugin``).

Published under the ``scitex.apis`` entry point as ``figrecipe``; any SciTeX
host serves it at ``/api/v1/figrecipe/`` through ``scitex_sdk.app.api_serve``
with no figrecipe-specific host code, and :func:`register_mcp` turns the same
operations into MCP tools named ``figrecipe_<resource>_<verb>``.

=========================  ========================================  ======================
operation                  REST                                      scope
=========================  ========================================  ======================
figrecipe.figures.render   POST /api/v1/figrecipe/figures/render     figrecipe:figures:read
=========================  ========================================  ======================

``render`` is a read-only action: it stores nothing and returns the image
inline (base64), so it is ``public_eligible`` (a host may enable it for
anonymous callers under the ``figure-inline`` limits profile). The spec is
validated strictly before rendering (:mod:`._spec_validate`): inline data
only, no file paths, built-in styles only, an allow-list of matplotlib
keywords.
"""

from __future__ import annotations

from scitex_sdk.app.api_ops import ApiOperation, build_plugin
from scitex_sdk.app.api_plugin import ApiError, ApiField, ApiSchema

RENDERED = ApiSchema(
    "RenderedFigure",
    (
        ApiField("format", "string", True, "png, svg or pdf"),
        ApiField("media_type", "string", True, "MIME type of the image"),
        ApiField("content_base64", "string", True, "The image, base64-encoded"),
        ApiField("bytes", "integer", True, "Size of the decoded image"),
        ApiField(
            "width_mm", "number", False,
            "Width of the whole image: the axes with their names, ticks and title",
        ),
        ApiField("height_mm", "number", False, "Height of the whole image"),
        ApiField(
            "axes_width_mm", "number", False,
            "Width of the axes of the first panel, which the spec asks for",
        ),
        ApiField(
            "axes_height_mm", "number", False,
            "Height of the axes of the first panel",
        ),
        ApiField("spec_digest", "string", True, "sha256 of the canonical checked spec"),
    ),
)

OPERATIONS = (
    ApiOperation(
        "figrecipe",
        "figures",
        "render",
        "figrecipe._rest._handlers:render_figure",
        summary=(
            "Render a declarative figrecipe spec (inline data) to PNG, SVG or "
            "PDF; nothing is stored, the image is returned inline"
        ),
        item=False,
        read_only=True,
        params=(
            ApiField(
                "spec",
                "object",
                True,
                "Declarative figure spec: figure{width_mm,height_mm,nrows,ncols,"
                "style}, plots[] or axes[]{row,col,plots[]} with at least one plot, "
                "xlabel, ylabel, title; data inline. figure.width_mm and height_mm are "
                "the size of the axes, all panels together; the image is larger",
            ),
            ApiField("format", "string", False, "Output format", ("png", "svg", "pdf")),
            ApiField(
                "dpi", "integer", False, "Raster resolution, 50..600 (default 300)"
            ),
        ),
        response=RENDERED,
        errors=(
            ApiError("figrecipe.invalid_spec", 400, "The spec is not valid"),
            ApiError(
                "figrecipe.limits_exceeded", 413, "The spec exceeds the caller's limits"
            ),
            ApiError(
                "figrecipe.output_too_large", 413, "The rendered image is too large"
            ),
            ApiError("figrecipe.render_failed", 422, "The spec could not be drawn"),
        ),
        compute_cost="standard",
        exposure="public_eligible",
    ),
)

PLUGIN = build_plugin("figrecipe", "FigRecipe API", "1", OPERATIONS)


def register_mcp(mcp) -> list:
    """Register every operation as an MCP tool (``figrecipe_<resource>_<verb>``)."""
    from scitex_sdk.app.api_mcp import register_fastmcp

    return register_fastmcp(mcp, PLUGIN)


__all__ = ["OPERATIONS", "PLUGIN", "register_mcp"]

# EOF
