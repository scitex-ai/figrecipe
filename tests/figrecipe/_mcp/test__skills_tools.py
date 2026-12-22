"""figrecipe's skills_get / skills_list MCP tools, called through a real client.

SciTeX Hub run13 on dev (2026-12-22): every ``figrecipe_skills_get`` call
failed with ``structured_content must be a dict or None. Got str: '---\\nname:
figrecipe…'``. The tool was annotated ``-> Dict[str, Any]`` while
``scitex_dev.ecosystem.get_skill`` returns the page's markdown (a str), so
FastMCP built an object output schema and refused the str result. The page
is text, and it must reach the client as text.
"""


def _text(result) -> str:
    return "".join(getattr(item, "text", "") for item in result.content)


def test_skills_get_without_a_name_is_not_an_error(mcp_call):
    # Arrange
    arguments = {}
    # Act
    result = mcp_call("skills_get", arguments)
    # Assert
    assert result.isError is False, _text(result)


def test_skills_get_returns_the_main_page_as_text(mcp_call):
    # Arrange
    arguments = {}
    # Act
    result = mcp_call("skills_get", arguments)
    # Assert
    assert _text(result).startswith("---\nname: figrecipe")


def test_skills_get_returns_a_named_page_as_text(mcp_call):
    # Arrange
    arguments = {"name": "SKILL"}
    # Act
    result = mcp_call("skills_get", arguments)
    # Assert
    assert _text(result).startswith("---\nname: figrecipe")


def test_skills_get_of_an_unknown_page_is_an_error(mcp_call):
    # Arrange
    arguments = {"name": "no-such-page-xyz"}
    # Act
    result = mcp_call("skills_get", arguments)
    # Assert
    assert result.isError is True


def test_skills_get_of_an_unknown_page_names_the_pages_there_are(mcp_call):
    # Arrange
    arguments = {"name": "no-such-page-xyz"}
    # Act
    result = mcp_call("skills_get", arguments)
    # Assert
    assert "Pages: SKILL" in _text(result)


def test_skills_list_is_not_an_error(mcp_call):
    # Arrange
    arguments = {}
    # Act
    result = mcp_call("skills_list", arguments)
    # Assert
    assert result.isError is False, _text(result)
