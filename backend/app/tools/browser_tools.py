"""
Browser automation (spec section 11) using Playwright.

One persistent browser instance is shared across tool calls.
Tools: open, navigate, search, click, type, scroll, tabs, get_text,
       screenshot, back, forward, new_tab, close_tab, switch_tab.
"""
from __future__ import annotations

import asyncio
import base64
import logging
from typing import Any

from app.tools.registry import Tool, ToolResult

logger = logging.getLogger("nova.tools.browser")

# Global shared browser + page (one-at-a-time operation model)
_browser = None
_playwright = None
_pages: list = []      # All open pages
_current_page_idx = 0  # Index into _pages


async def _get_page():
    """Return the currently active page, starting the browser if needed."""
    global _browser, _playwright, _pages, _current_page_idx

    if _playwright is None:
        from playwright.async_api import async_playwright  # type: ignore[import]
        _playwright = await async_playwright().start()
        _browser = await _playwright.chromium.launch(headless=False, args=["--start-maximized"])
        ctx = await _browser.new_context(no_viewport=True)
        page = await ctx.new_page()
        _pages = [page]
        _current_page_idx = 0
        logger.info("Browser started.")

    if not _pages:
        ctx = await _browser.new_context(no_viewport=True)
        page = await ctx.new_page()
        _pages = [page]
        _current_page_idx = 0

    return _pages[_current_page_idx]


async def _close_browser():
    global _browser, _playwright, _pages
    if _browser:
        await _browser.close()
        _browser = None
    if _playwright:
        await _playwright.stop()
        _playwright = None
    _pages = []


# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------

class BrowserOpen(Tool):
    name = "browser_open"
    description = "Open the browser (or bring it to focus). Optionally open a URL."
    parameters = {
        "type": "object",
        "properties": {"url": {"type": "string", "description": "Optional URL to open."}},
        "required": [],
    }
    timeout_s = 20.0

    async def run(self, url: str | None = None) -> ToolResult:
        page = await _get_page()
        if url:
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
        return ToolResult(True, self.name, message=f"Browser open. URL: {page.url}", data={"url": page.url})


class BrowserNavigate(Tool):
    name = "browser_navigate"
    description = "Navigate to a URL."
    parameters = {
        "type": "object",
        "properties": {"url": {"type": "string"}},
        "required": ["url"],
    }
    timeout_s = 20.0

    async def run(self, url: str) -> ToolResult:
        page = await _get_page()
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        await page.goto(url, wait_until="domcontentloaded", timeout=15000)
        return ToolResult(True, self.name, message=f"Navigated to {page.url}", data={"url": page.url})


class BrowserSearch(Tool):
    name = "browser_search"
    description = "Search Google for a query."
    parameters = {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    }
    timeout_s = 20.0

    async def run(self, query: str) -> ToolResult:
        import urllib.parse
        url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)
        page = await _get_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=15000)
        return ToolResult(True, self.name, message=f"Searched for: {query}", data={"url": page.url})


class BrowserClick(Tool):
    name = "browser_click"
    description = (
        "Click a page element using a CSS selector or visible text. "
        "Prefer text-based selectors like 'text=Settings'."
    )
    parameters = {
        "type": "object",
        "properties": {
            "selector": {"type": "string", "description": "CSS selector or 'text=...' locator."},
        },
        "required": ["selector"],
    }
    timeout_s = 10.0

    async def run(self, selector: str) -> ToolResult:
        page = await _get_page()
        try:
            await page.click(selector, timeout=8000)
            return ToolResult(True, self.name, message=f"Clicked: {selector}")
        except Exception as e:
            return ToolResult(False, self.name, error_type="click_failed", message=str(e))


class BrowserType(Tool):
    name = "browser_type"
    description = "Type text into a focused input field (uses CSS selector to focus)."
    parameters = {
        "type": "object",
        "properties": {
            "selector": {"type": "string"},
            "text": {"type": "string"},
        },
        "required": ["selector", "text"],
    }
    timeout_s = 10.0

    async def run(self, selector: str, text: str) -> ToolResult:
        page = await _get_page()
        try:
            await page.fill(selector, text, timeout=8000)
            return ToolResult(True, self.name, message=f"Typed into {selector}.")
        except Exception as e:
            return ToolResult(False, self.name, error_type="type_failed", message=str(e))


class BrowserScroll(Tool):
    name = "browser_scroll"
    description = "Scroll the page up or down."
    parameters = {
        "type": "object",
        "properties": {
            "direction": {"type": "string", "enum": ["up", "down"]},
            "amount": {"type": "integer", "description": "Pixels to scroll (default 500)."},
        },
        "required": ["direction"],
    }
    timeout_s = 5.0

    async def run(self, direction: str, amount: int = 500) -> ToolResult:
        page = await _get_page()
        delta = amount if direction == "down" else -amount
        await page.evaluate(f"window.scrollBy(0, {delta})")
        return ToolResult(True, self.name, message=f"Scrolled {direction} by {amount}px.")


class BrowserBack(Tool):
    name = "browser_back"
    description = "Go back in the browser history."
    parameters = {"type": "object", "properties": {}, "required": []}
    timeout_s = 10.0

    async def run(self) -> ToolResult:
        page = await _get_page()
        await page.go_back(timeout=8000)
        return ToolResult(True, self.name, message=f"Went back. Now at: {page.url}")


class BrowserForward(Tool):
    name = "browser_forward"
    description = "Go forward in the browser history."
    parameters = {"type": "object", "properties": {}, "required": []}
    timeout_s = 10.0

    async def run(self) -> ToolResult:
        page = await _get_page()
        await page.go_forward(timeout=8000)
        return ToolResult(True, self.name, message=f"Went forward. Now at: {page.url}")


class BrowserNewTab(Tool):
    name = "browser_new_tab"
    description = "Open a new browser tab, optionally navigating to a URL."
    parameters = {
        "type": "object",
        "properties": {"url": {"type": "string"}},
        "required": [],
    }
    timeout_s = 15.0

    async def run(self, url: str | None = None) -> ToolResult:
        global _pages, _current_page_idx
        await _get_page()  # ensure browser is open
        ctx = _browser.contexts[0]
        page = await ctx.new_page()
        _pages.append(page)
        _current_page_idx = len(_pages) - 1
        if url:
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
            await page.goto(url, wait_until="domcontentloaded", timeout=12000)
        return ToolResult(True, self.name, message=f"New tab opened. URL: {page.url}", data={"tab_index": _current_page_idx})


class BrowserCloseTab(Tool):
    name = "browser_close_tab"
    description = "Close the current browser tab."
    parameters = {"type": "object", "properties": {}, "required": []}
    timeout_s = 5.0

    async def run(self) -> ToolResult:
        global _pages, _current_page_idx
        if not _pages:
            return ToolResult(False, self.name, error_type="no_tabs", message="No open tabs.")
        page = _pages.pop(_current_page_idx)
        await page.close()
        _current_page_idx = max(0, _current_page_idx - 1)
        return ToolResult(True, self.name, message="Tab closed.")


class BrowserSwitchTab(Tool):
    name = "browser_switch_tab"
    description = "Switch to a tab by index (0-based)."
    parameters = {
        "type": "object",
        "properties": {"index": {"type": "integer"}},
        "required": ["index"],
    }
    timeout_s = 5.0

    async def run(self, index: int) -> ToolResult:
        global _current_page_idx
        if index < 0 or index >= len(_pages):
            return ToolResult(False, self.name, error_type="invalid_index",
                              message=f"Tab {index} does not exist (have {len(_pages)} tabs).")
        _current_page_idx = index
        page = _pages[_current_page_idx]
        await page.bring_to_front()
        return ToolResult(True, self.name, message=f"Switched to tab {index}. URL: {page.url}")


class BrowserGetPageText(Tool):
    name = "browser_get_page_text"
    description = "Get visible text content of the current page (useful for reading web pages)."
    parameters = {"type": "object", "properties": {}, "required": []}
    timeout_s = 15.0

    async def run(self) -> ToolResult:
        page = await _get_page()
        try:
            text = await page.inner_text("body")
            # Trim to first 4000 chars to avoid huge context
            excerpt = text.strip()[:4000]
            return ToolResult(True, self.name, message=f"Page text ({len(excerpt)} chars).", data={"text": excerpt, "url": page.url})
        except Exception as e:
            return ToolResult(False, self.name, error_type="extract_failed", message=str(e))


class BrowserScreenshot(Tool):
    name = "browser_screenshot"
    description = "Take a screenshot of the current browser page."
    parameters = {"type": "object", "properties": {}, "required": []}
    timeout_s = 10.0

    async def run(self) -> ToolResult:
        page = await _get_page()
        try:
            png_bytes = await page.screenshot(type="png")
            b64 = base64.b64encode(png_bytes).decode()
            return ToolResult(True, self.name, message="Browser screenshot captured.",
                              data={"screenshot_b64": b64, "url": page.url})
        except Exception as e:
            return ToolResult(False, self.name, error_type="screenshot_failed", message=str(e))


def build_browser_tools() -> list[Tool]:
    return [
        BrowserOpen(),
        BrowserNavigate(),
        BrowserSearch(),
        BrowserClick(),
        BrowserType(),
        BrowserScroll(),
        BrowserBack(),
        BrowserForward(),
        BrowserNewTab(),
        BrowserCloseTab(),
        BrowserSwitchTab(),
        BrowserGetPageText(),
        BrowserScreenshot(),
    ]
