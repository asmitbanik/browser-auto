"""
Assignment 04 — Website Automation Agent runner.

Demonstrates the target task:
  Navigate to shadcn react-hook-form docs and fill Name + Description fields.

Usage:
    uv run python assignment_runner.py
    uv run python assignment_runner.py --headless
"""

import argparse
import logging
import sys
import traceback

from configurations.logging_config import setup_logging
from configurations.config import BROWSER_OPTIONS, BROWSER_CONNECTION

ASSIGNMENT_TASK = (
    "The browser is already on the shadcn react-hook-form docs page. "
    "Use analyze_page() to find the Name input and Description textarea in the demo form. "
    "Click each field using click_on_screen(x, y) then send_keys() to fill: "
    "Name = 'Automation Agent', "
    "Description = 'This form was filled automatically by a Gemini-powered browser agent using Playwright.' "
    "Take take_screenshot('form_filled.png') when done and confirm success."
)


def run_assignment(headless: bool = False, log_level: str = "INFO") -> bool:
    """Execute the assignment demo end-to-end."""
    logger = setup_logging(level=log_level)
    assignment_logger = logging.getLogger("browser_agent.assignment")

    from browser.browser_setup import initialize_browser, close_browser
    from browser.controllers.browser_controller import initialize as init_controller
    from browser.controllers import assignment_tools
    from agent.agent import create_assignment_agent

    options = dict(BROWSER_OPTIONS)
    options["headless"] = headless

    assignment_tools.configure_browser_init(options, BROWSER_CONNECTION)

    assignment_logger.info("Starting Assignment 04 — Website Automation Agent")
    assignment_logger.info("LLM provider: gemini (set GEMINI_API_KEY in .env)")

    playwright = browser = page = None

    try:
        assignment_logger.info("Initializing browser...")
        playwright, browser, page = initialize_browser(options, BROWSER_CONNECTION)
        init_controller(page)
        assignment_tools.initialize(page, playwright, browser)

        assignment_logger.info("Navigating to target page...")
        from browser.controllers.assignment_tools import navigate_to_url, scroll

        nav_result = navigate_to_url.invoke(
            {"url": "https://ui.shadcn.com/docs/forms/react-hook-form"}
        )
        assignment_logger.info(nav_result)
        scroll.invoke({"direction": "down"})
        scroll.invoke({"direction": "down"})

        assignment_logger.info("Creating Gemini-powered assignment agent...")
        agent = create_assignment_agent()

        assignment_logger.info("Executing assignment task...")
        result = agent.invoke(ASSIGNMENT_TASK)

        output = result.get("output", "No output")
        assignment_logger.info("Agent output: %s", output)
        print("\n" + "=" * 60)
        print("ASSIGNMENT RESULT")
        print("=" * 60)
        print(output)
        print("=" * 60)

        from browser.controllers.assignment_tools import take_screenshot

        screenshot_result = take_screenshot.invoke({"filename": "assignment_final.png"})
        assignment_logger.info(screenshot_result)
        print(f"\n{screenshot_result}")

        success = "completed" in output.lower() or "filled" in output.lower()
        if success:
            assignment_logger.info("Assignment task completed successfully")
        else:
            assignment_logger.warning("Agent finished but success could not be confirmed from output")

        return success

    except Exception as e:
        assignment_logger.error("Assignment failed: %s", e)
        traceback.print_exc()
        return False

    finally:
        if playwright and browser:
            try:
                close_browser(playwright, browser)
            except Exception:
                pass


def main():
    parser = argparse.ArgumentParser(
        description="Assignment 04 — Website Automation Agent (Gemini + Playwright)"
    )
    parser.add_argument("--headless", action="store_true", help="Run browser headless")
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity",
    )
    args = parser.parse_args()

    success = run_assignment(headless=args.headless, log_level=args.log_level)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
