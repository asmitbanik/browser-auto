"""
Assignment-required browser automation tools.

Implements the core tool interface specified for Assignment 04:
take_screenshot, open_browser, navigate_to_url, click_on_screen,
send_keys, scroll, and double_click.
"""

import os
import time
from datetime import datetime
from pathlib import Path

from agent.tools import tool
from browser.utils.input_helpers import click as dom_click, update_cursor

# Module-level browser state
page = None
playwright_instance = None
browser_instance = None
screenshot_dir = Path("screenshots")

# Browser init options (set by runner before agent starts)
_browser_options = None
_browser_connection = None


def configure_browser_init(options: dict, connection: dict):
    """Store browser options for lazy open_browser calls."""
    global _browser_options, _browser_connection
    _browser_options = options
    _browser_connection = connection


def initialize(browser_page, playwright=None, browser=None):
    """Initialize assignment tools with an active Playwright page."""
    global page, playwright_instance, browser_instance
    page = browser_page
    playwright_instance = playwright
    browser_instance = browser
    screenshot_dir.mkdir(parents=True, exist_ok=True)


@tool
def open_browser(headless: bool = False) -> str:
    """
    Initialize and launch a browser instance using Playwright.

    Parameters:
        headless: Run browser without visible window (default False).

    Returns: Status message confirming browser is ready.
    """
    global page, playwright_instance, browser_instance

    try:
        if page is not None:
            return "Browser is already open and ready."

        from browser.browser_setup import initialize_browser
        from configurations.config import BROWSER_OPTIONS, BROWSER_CONNECTION

        options = dict(_browser_options or BROWSER_OPTIONS)
        connection = dict(_browser_connection or BROWSER_CONNECTION)
        options["headless"] = headless

        playwright_instance, browser_instance, page = initialize_browser(options, connection)

        from browser.controllers.browser_controller import initialize as init_controller

        init_controller(page)

        return f"Browser opened successfully (headless={headless})."
    except Exception as e:
        return f"Error opening browser: {e}"


@tool
def navigate_to_url(url: str) -> str:
    """
    Direct the browser to a specific URL.

    Parameters:
        url: Target URL (https:// added automatically if missing).

    Returns: Navigation status with final URL.
    """
    try:
        if page is None:
            return "Error: Browser not open. Call open_browser() first."

        clean_url = url.replace("`", "").strip()
        if not clean_url.startswith(("http://", "https://")):
            clean_url = "https://" + clean_url

        page.goto(clean_url, timeout=60000, wait_until="domcontentloaded")
        time.sleep(1.5)
        return f"Navigated to {clean_url} — current page: {page.url}"
    except Exception as e:
        return f"Error navigating to {url}: {e}"


@tool
def take_screenshot(filename: str = "") -> str:
    """
    Capture the current state of the browser window.

    Parameters:
        filename: Optional screenshot filename (saved under screenshots/).

    Returns: Path to saved screenshot or error message.
    """
    try:
        if page is None:
            return "Error: Browser not open. Call open_browser() first."

        screenshot_dir.mkdir(parents=True, exist_ok=True)
        if not filename:
            filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        if not filename.endswith(".png"):
            filename += ".png"

        path = screenshot_dir / filename
        page.screenshot(path=str(path), full_page=False)
        return f"Screenshot saved to {path.resolve()}"
    except Exception as e:
        return f"Error taking screenshot: {e}"


@tool
def click_on_screen(x: int, y: int) -> str:
    """
    Perform a mouse click at specified screen coordinates.

    Parameters:
        x: Horizontal pixel coordinate.
        y: Vertical pixel coordinate.

    Returns: Click result with element info if available.
    """
    try:
        if page is None:
            return "Error: Browser not open. Call open_browser() first."

        update_cursor(page, x, y)
        dom_click(page, x, y)
        return f"Clicked at coordinates ({x}, {y})"
    except Exception as e:
        return f"Error clicking at ({x}, {y}): {e}"


@tool
def double_click(x: int, y: int) -> str:
    """
    Perform a double-click at specified coordinates.

    Parameters:
        x: Horizontal pixel coordinate.
        y: Vertical pixel coordinate.

    Returns: Double-click result message.
    """
    try:
        if page is None:
            return "Error: Browser not open. Call open_browser() first."

        update_cursor(page, x, y)
        page.mouse.dblclick(x, y)
        return f"Double-clicked at coordinates ({x}, {y})"
    except Exception as e:
        return f"Error double-clicking at ({x}, {y}): {e}"


@tool
def send_keys(text: str) -> str:
    """
    Input text into the currently focused form field or text area.

    Parameters:
        text: Text to type into the focused element.

    Returns: Confirmation or error message.
    """
    try:
        if page is None:
            return "Error: Browser not open. Call open_browser() first."

        if not text:
            return "Error: text parameter is required."

        page.evaluate(
            """
            () => {
                const el = document.activeElement;
                if (el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.isContentEditable)) {
                    if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                        el.value = '';
                    } else {
                        el.textContent = '';
                    }
                    el.focus();
                }
            }
            """
        )
        page.keyboard.type(text)
        return f"Typed '{text}' into the focused element"
    except Exception as e:
        return f"Error sending keys: {e}"


@tool
def scroll(direction: str = "down") -> str:
    """
    Scroll the page to reveal hidden elements.

    Parameters:
        direction: One of "down", "up", "top", or "bottom".

    Returns: Scroll status message.
    """
    try:
        if page is None:
            return "Error: Browser not open. Call open_browser() first."

        direction = (direction or "down").lower().strip("'\"").strip()

        scroll_info = page.evaluate(
            """
            () => ({
                currentY: window.pageYOffset || document.documentElement.scrollTop,
                maxY: Math.max(
                    document.body.scrollHeight,
                    document.documentElement.scrollHeight
                ) - window.innerHeight,
                viewportHeight: window.innerHeight
            })
            """
        )

        current_y = scroll_info["currentY"]
        max_y = scroll_info["maxY"]
        viewport = scroll_info["viewportHeight"]

        if direction == "down":
            if current_y >= max_y - 10:
                return "Already at the bottom of the page"
            amount = min(viewport, max_y - current_y)
            page.evaluate(f"window.scrollBy(0, {amount})")
            return f"Scrolled down {amount}px"
        if direction == "up":
            if current_y <= 10:
                return "Already at the top of the page"
            amount = min(viewport, current_y)
            page.evaluate(f"window.scrollBy(0, -{amount})")
            return f"Scrolled up {amount}px"
        if direction == "top":
            page.evaluate("window.scrollTo(0, 0)")
            return "Scrolled to top of page"
        if direction == "bottom":
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            return "Scrolled to bottom of page"

        page.evaluate("window.scrollBy(0, window.innerHeight)")
        return f"Unknown direction '{direction}', scrolled down instead"
    except Exception as e:
        return f"Error scrolling: {e}"


def get_assignment_tools():
    """Return tools required by Assignment 04 plus page analysis."""
    from browser.analyzers.page_analyzer import analyze_page

    return [
        open_browser,
        navigate_to_url,
        take_screenshot,
        click_on_screen,
        send_keys,
        scroll,
        double_click,
        analyze_page,
    ]
