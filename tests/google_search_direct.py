"""Deterministic Google search without LLM."""
import os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
from dotenv import load_dotenv
load_dotenv(override=True)

from browser.browser_setup import initialize_browser, close_browser
from browser.controllers.browser_controller import initialize
from browser.controllers import assignment_tools
from configurations.config import BROWSER_OPTIONS, BROWSER_CONNECTION
from browser.controllers.assignment_tools import navigate_to_url, send_keys, click_on_screen

SD = ROOT / "tests" / "screenshots"
assignment_tools.configure_browser_init(BROWSER_OPTIONS, BROWSER_CONNECTION)
pw, br, page = initialize_browser(BROWSER_OPTIONS, BROWSER_CONNECTION)
initialize(page)
assignment_tools.initialize(page, pw, br)

navigate_to_url.invoke({"url": "https://www.google.com"})
time.sleep(2)
# Accept cookies if present
try:
    page.locator("button:has-text('Accept all')").click(timeout=3000)
except Exception:
    pass
search = page.locator("textarea[name='q'], input[name='q']").first
search.click()
search.fill("Python programming")
page.keyboard.press("Enter")
time.sleep(3)
page.screenshot(path=str(SD / "06_google_search_direct.png"))
print("URL:", page.url)
print("Has results:", "python" in page.content().lower())
close_browser(pw, br)
