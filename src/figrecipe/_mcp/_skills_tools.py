#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""figrecipe's skill-page MCP tools: ``skills_list`` and ``skills_get``.

§5 audit-mcp-tools: every package's MCP server exposes both, so agents can
discover and read its skill pages. A page is markdown, so ``skills_get``
returns it as text (``-> str``); annotated as a dict, FastMCP refused every
page with "structured_content must be a dict or None. Got str".
"""

from typing import Any, Dict, Optional

PACKAGE = "figrecipe"


def _page_names() -> list:
    from scitex_dev.ecosystem import list_skills

    return [entry["name"] for entry in list_skills(package=PACKAGE).get(PACKAGE, [])]


def register_skills_tools(mcp) -> None:
    """Add ``skills_list`` and ``skills_get`` to *mcp*."""

    @mcp.tool
    async def skills_list() -> Dict[str, Any]:
        """List available skill pages for figrecipe."""
        from scitex_dev.ecosystem import list_skills

        return list_skills(package=PACKAGE)

    @mcp.tool
    async def skills_get(name: Optional[str] = None) -> str:
        """Get a figrecipe skill page's markdown by name (``SKILL`` when name is None).

        Call ``skills_list`` for the names.
        """
        from scitex_dev.ecosystem import get_skill

        page = get_skill(package=PACKAGE, name=name)
        if page is None:
            raise ValueError(
                f"No figrecipe skill page named {name!r}. Pages: "
                + ", ".join(["SKILL", *_page_names()])
            )
        return page


# EOF
