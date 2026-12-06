"""A minimal Playwright MCP server: the browser tools the agents are allowed to use.

Tools take Playwright selectors (`[data-test=login-button]`, `role=button[name="Login"]`)
rather than per-snapshot element references, so a scripted run replays identically.
Every action returns the page's accessibility snapshot, which is what the model reads.
"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp.server.mcpserver import MCPServer
from playwright.async_api import Browser, Page, Playwright, async_playwright
from playwright.async_api import Error as PlaywrightError

ACTION_TIMEOUT_MS = 5_000


class BrowserState:
    playwright: Playwright | None = None
    browser: Browser | None = None
    page: Page | None = None

    async def current_page(self) -> Page:
        if self.page is None:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=os.getenv("HEADED", "0") != "1"
            )
            self.page = await self.browser.new_page()
            self.page.set_default_timeout(ACTION_TIMEOUT_MS)
        return self.page

    async def close(self) -> None:
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()


state = BrowserState()


@asynccontextmanager
async def lifespan(_: MCPServer) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await state.close()


server = MCPServer("playwright-browser", lifespan=lifespan)


async def _snapshot(page: Page) -> str:
    aria = await page.locator("body").aria_snapshot()
    return f"URL: {page.url}\n{aria}"


def _failure(exc: PlaywrightError) -> str:
    # The model gets the first line of the error and the page as it is, so it can retry.
    return f"ACTION FAILED: {exc.message.splitlines()[0]}\n"


@server.tool()
async def navigate(url: str) -> str:
    """Open a URL and return the page's accessibility snapshot."""
    page = await state.current_page()
    await page.goto(url)
    return await _snapshot(page)


@server.tool()
async def snapshot() -> str:
    """Return the current page's URL and accessibility snapshot."""
    return await _snapshot(await state.current_page())


@server.tool()
async def fill(selector: str, text: str) -> str:
    """Fill the input matching a Playwright selector."""
    page = await state.current_page()
    try:
        await page.fill(selector, text)
    except PlaywrightError as exc:
        return _failure(exc) + await _snapshot(page)
    return await _snapshot(page)


@server.tool()
async def click(selector: str) -> str:
    """Click the element matching a Playwright selector, then return the new snapshot."""
    page = await state.current_page()
    try:
        await page.click(selector)
    except PlaywrightError as exc:
        return _failure(exc) + await _snapshot(page)
    await page.wait_for_load_state()
    return await _snapshot(page)


@server.tool()
async def list_test_ids() -> str:
    """List the data-test attributes on the page: the most stable locators available."""
    page = await state.current_page()
    ids = await page.eval_on_selector_all(
        "[data-test]", "els => els.map(e => e.getAttribute('data-test'))"
    )
    return "\n".join(dict.fromkeys(ids))


if __name__ == "__main__":
    server.run("stdio")
