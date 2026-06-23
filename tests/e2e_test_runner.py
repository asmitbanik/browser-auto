"""
End-to-end test harness with screenshot capture for visual verification.
Run: uv run python tests/e2e_test_runner.py
"""

import json
import os
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

# Ensure project root is on path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from dotenv import load_dotenv

load_dotenv(override=True)

SCREENSHOT_DIR = ROOT / "tests" / "screenshots"
REPORT_PATH = ROOT / "tests" / "TEST_REPORT.json"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def save_result(results: list, name: str, passed: bool, steps: list, expected: str, actual: str, screenshot: str = "", error: str = ""):
    results.append({
        "test": name,
        "passed": passed,
        "steps": steps,
        "expected": expected,
        "actual": actual,
        "screenshot": screenshot,
        "error": error,
        "timestamp": datetime.now().isoformat(),
    })
    status = "PASS" if passed else "FAIL"
    print(f"\n[{status}] {name}")
    print(f"  Expected: {expected}")
    print(f"  Actual:   {actual}")
    if screenshot:
        print(f"  Screenshot: {screenshot}")
    if error:
        print(f"  Error: {error}")


def run_tool_tests(results: list):
    """Tier 1: Direct Playwright tool tests (no LLM)."""
    from browser.browser_setup import initialize_browser, close_browser
    from browser.controllers.browser_controller import initialize
    from browser.controllers import assignment_tools
    from configurations.config import BROWSER_OPTIONS, BROWSER_CONNECTION

    assignment_tools.configure_browser_init(BROWSER_OPTIONS, BROWSER_CONNECTION)
    playwright = browser = page = None

    try:
        # TEST 1: Browser initialization
        steps = ["initialize_browser()", "Verify page object exists", "take_screenshot"]
        playwright, browser, page = initialize_browser(BROWSER_OPTIONS, BROWSER_CONNECTION)
        initialize(page)
        assignment_tools.initialize(page, playwright, browser)
        shot = SCREENSHOT_DIR / "01_browser_init.png"
        page.screenshot(path=str(shot))
        passed = page is not None and browser is not None
        save_result(
            results, "T1: Browser opens and connects to Chrome",
            passed, steps,
            "Chrome launches/connects; blank or initial page visible",
            f"Browser connected. URL: {page.url}",
            str(shot.relative_to(ROOT)),
        )

        # TEST 2: Navigation
        steps = ["navigate_to_url('https://example.com')", "take_screenshot", "verify URL"]
        from browser.controllers.assignment_tools import navigate_to_url
        nav = navigate_to_url.invoke({"url": "https://example.com"})
        time.sleep(2)
        shot = SCREENSHOT_DIR / "02_navigation_example_com.png"
        page.screenshot(path=str(shot))
        passed = "example.com" in page.url.lower()
        save_result(
            results, "T2: Navigate to URL (example.com)",
            passed, steps,
            "Page shows Example Domain with heading and paragraph",
            f"URL={page.url}, nav_result={nav}",
            str(shot.relative_to(ROOT)),
        )

        # TEST 3: Scroll
        steps = ["navigate to tall page", "scroll down", "verify scroll position changed"]
        navigate_to_url.invoke({"url": "https://ui.shadcn.com/docs/forms/react-hook-form"})
        time.sleep(2)
        y_before = page.evaluate("() => window.pageYOffset")
        from browser.controllers.assignment_tools import scroll
        scroll.invoke({"direction": "down"})
        time.sleep(1)
        y_after = page.evaluate("() => window.pageYOffset")
        shot = SCREENSHOT_DIR / "03_scroll_down.png"
        page.screenshot(path=str(shot))
        passed = y_after > y_before
        save_result(
            results, "T3: Scroll down reveals more content",
            passed, steps,
            "Page scrolls down; different content visible than at top",
            f"scrollY before={y_before}, after={y_after}",
            str(shot.relative_to(ROOT)),
        )

        # TEST 4: Screenshot tool
        steps = ["take_screenshot('test_capture.png')"]
        from browser.controllers.assignment_tools import take_screenshot
        result = take_screenshot.invoke({"filename": "test_capture.png"})
        shot_path = ROOT / "screenshots" / "test_capture.png"
        passed = shot_path.exists() and shot_path.stat().st_size > 1000
        save_result(
            results, "T4: take_screenshot saves file",
            passed, steps,
            "PNG file saved under screenshots/",
            result,
            str(shot_path.relative_to(ROOT)) if shot_path.exists() else "",
        )

        # TEST 5: Form fill via tools (deterministic, no LLM)
        steps = [
            "navigate to shadcn form page",
            "scroll down twice",
            "analyze_page to find inputs",
            "click_on_screen + send_keys for Name and Description",
            "screenshot",
        ]
        navigate_to_url.invoke({"url": "https://ui.shadcn.com/docs/forms/react-hook-form"})
        time.sleep(2)
        scroll.invoke({"direction": "down"})
        scroll.invoke({"direction": "down"})
        time.sleep(1)

        from browser.analyzers.page_analyzer import analyze_page, page_elements
        analyze_page.invoke({})

        name_el = desc_el = None
        for el in page_elements:
            text = (el.get("text") or "").lower()
            placeholder = (el.get("attributes", {}).get("placeholder") or "").lower()
            label = (el.get("attributes", {}).get("aria-label") or "").lower()
            combined = f"{text} {placeholder} {label}"
            if el.get("type") in ("input", "textarea") and "name" in combined and "description" not in combined:
                name_el = el
            if el.get("type") in ("input", "textarea") and "description" in combined:
                desc_el = el

        from browser.controllers.assignment_tools import click_on_screen, send_keys

        if name_el:
            click_on_screen.invoke({"x": int(name_el["center_x"]), "y": int(name_el["center_y"])})
            time.sleep(0.5)
            send_keys.invoke({"text": "E2E Test User"})
        if desc_el:
            click_on_screen.invoke({"x": int(desc_el["center_x"]), "y": int(desc_el["center_y"])})
            time.sleep(0.5)
            send_keys.invoke({"text": "Automated end-to-end test description."})

        time.sleep(1)
        shot = SCREENSHOT_DIR / "05_form_fill_direct.png"
        page.screenshot(path=str(shot), full_page=False)

        values = page.evaluate("""
            () => {
                const inputs = Array.from(document.querySelectorAll('input, textarea'));
                return inputs.map(i => i.value).filter(v => v.length > 0);
            }
        """)
        passed = bool(name_el and desc_el) and any("E2E Test User" in v for v in values) and any("Automated end-to-end" in v for v in values)
        save_result(
            results, "T5: Direct form fill (Name + Description)",
            passed, steps,
            "Name shows 'E2E Test User' and Description shows test text in form fields",
            f"Found name_el={name_el is not None}, desc_el={desc_el is not None}, values={values}",
            str(shot.relative_to(ROOT)),
        )

        return page, playwright, browser

    except Exception as e:
        save_result(results, "T1-T5: Tool tests", False, [], "All tool tests pass", str(e), error=traceback.format_exc())
        return None, playwright, browser


def run_agent_test(results: list, name: str, task: str, screenshot_name: str, verify_fn):
    """Tier 2: LLM agent-driven test."""
    from browser.browser_setup import initialize_browser, close_browser
    from browser.controllers.browser_controller import initialize
    from browser.controllers import assignment_tools
    from agent.agent import create_agent
    from configurations.config import BROWSER_OPTIONS, BROWSER_CONNECTION

    steps = [f"create_agent()", f"invoke('{task[:80]}...')", "take screenshot", "visual verify"]
    playwright = browser = page = None

    try:
        assignment_tools.configure_browser_init(BROWSER_OPTIONS, BROWSER_CONNECTION)
        playwright, browser, page = initialize_browser(BROWSER_OPTIONS, BROWSER_CONNECTION)
        initialize(page)
        assignment_tools.initialize(page, playwright, browser)

        agent = create_agent()
        result = agent.invoke(task)
        output = result.get("output", "")
        time.sleep(2)

        shot = SCREENSHOT_DIR / screenshot_name
        page.screenshot(path=str(shot), full_page=False)

        passed, actual = verify_fn(page, output)
        save_result(results, name, passed, steps, verify_fn.__doc__ or "Agent completes task", actual, str(shot.relative_to(ROOT)))
    except Exception as e:
        save_result(results, name, False, steps, "Agent completes task", str(e), error=traceback.format_exc())
    finally:
        if playwright and browser:
            try:
                close_browser(playwright, browser)
            except Exception:
                pass


def verify_google(page, output):
    """Google search results page visible with search query reflected."""
    url = page.url.lower()
    title = page.title().lower()
    on_google = "google" in url
    has_results = page.evaluate("""
        () => {
            const body = document.body.innerText.toLowerCase();
            return body.includes('python') || document.querySelector('#search, #rso, .g') !== null;
        }
    """)
    passed = on_google and has_results
    return passed, f"url={page.url}, title={page.title()}, output={output[:200]}"


def verify_youtube(page, output):
    """YouTube watch or results page with video content."""
    url = page.url.lower()
    on_yt = "youtube.com" in url
    has_video = page.evaluate("""
        () => {
            return window.location.pathname.includes('/watch') ||
                   document.querySelector('ytd-video-renderer, #video-title, video') !== null;
        }
    """)
    passed = on_yt and has_video
    return passed, f"url={page.url}, title={page.title()}, output={output[:200]}"


def verify_form_agent(page, output):
    """Shadcn form fields contain agent-filled values."""
    values = page.evaluate("""
        () => Array.from(document.querySelectorAll('input, textarea')).map(e => e.value).filter(Boolean)
    """)
    has_name = any("Automation Agent" in v or "automation" in v.lower() for v in values)
    has_desc = any("Playwright" in v or "Gemini" in v or "automatically" in v.lower() for v in values)
    passed = has_name and has_desc
    return passed, f"values={values}, output={output[:200]}"


def main():
    results = []
    print("=" * 60)
    print("E2E TEST RUNNER")
    print("=" * 60)

    page, playwright, browser = run_tool_tests(results)

    if playwright and browser:
        from browser.browser_setup import close_browser
        try:
            close_browser(playwright, browser)
        except Exception:
            pass

    print("\n--- Agent-driven tests (Gemini) ---\n")

    run_agent_test(
        results,
        "T6: Agent Google search for 'Python programming'",
        "Go to Google, search for 'Python programming', and open the first search result.",
        "06_agent_google_search.png",
        verify_google,
    )

    run_agent_test(
        results,
        "T7: Agent YouTube video search",
        "Go to YouTube, search for 'lofi hip hop', and open the first video.",
        "07_agent_youtube.png",
        verify_youtube,
    )

    run_agent_test(
        results,
        "T8: Agent form fill (shadcn)",
        "Navigate to https://ui.shadcn.com/docs/forms/react-hook-form, scroll to the demo form, fill Name with 'Automation Agent' and Description with 'Filled by Gemini agent'.",
        "08_agent_form_fill.png",
        verify_form_agent,
    )

    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    print("\n" + "=" * 60)
    print(f"SUMMARY: {passed}/{total} passed")
    print("=" * 60)

    REPORT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Report saved to {REPORT_PATH}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
