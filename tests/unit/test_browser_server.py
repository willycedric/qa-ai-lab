"""The MCP server, driven through a real MCP client over stdio, on a local page."""

from pathlib import Path

from qa_ai_lab.mcp_tools import browser_tools

PAGE = """<!doctype html>
<html><body>
  <h1>Demo</h1>
  <input data-test="name" aria-label="Name">
  <button data-test="greet" onclick="document.querySelector('#out').textContent =
    'Hello ' + document.querySelector('[data-test=name]').value">Greet</button>
  <p id="out" data-test="output"></p>
</body></html>"""


async def test_tools_drive_a_page(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text(PAGE)
    async with browser_tools() as tools:
        names = {t["name"] for t in await tools.schemas()}
        assert {"navigate", "snapshot", "fill", "click", "list_test_ids"} <= names

        first = await tools.call("navigate", {"url": page.as_uri()})
        assert 'heading "Demo"' in first
        assert (await tools.call("list_test_ids", {})).split() == ["name", "greet", "output"]

        await tools.call("fill", {"selector": "[data-test=name]", "text": "Ada"})
        after = await tools.call("click", {"selector": "[data-test=greet]"})
        assert "Hello Ada" in after


async def test_failed_action_returns_the_error_and_the_page(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text(PAGE)
    async with browser_tools() as tools:
        await tools.call("navigate", {"url": page.as_uri()})
        result = await tools.call("click", {"selector": "[data-test=missing]"})
        assert result.startswith("ACTION FAILED")
        assert 'heading "Demo"' in result
