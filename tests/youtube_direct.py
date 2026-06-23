"""Deterministic YouTube search without LLM."""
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
from browser.controllers.assignment_tools import navigate_to_url

SD = ROOT / "tests" / "screenshots"
assignment_tools.configure_browser_init(BROWSER_OPTIONS, BROWSER_CONNECTION)
pw, br, page = initialize_browser(BROWSER_OPTIONS, BROWSER_CONNECTION)
initialize(page)
assignment_tools.initialize(page, pw, br)

navigate_to_url.invoke({"url": "https://www.youtube.com/results?search_query=lofi+hip+hop"})
time.sleep(3)
page.locator("ytd-video-renderer a#video-title").first.click(timeout=10000)
time.sleep(4)
page.screenshot(path=str(SD / "07_youtube_direct.png"))
print("URL:", page.url)
print("Is watch page:", "/watch" in page.url)
close_browser(pw, br)
