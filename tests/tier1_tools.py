"""Tier 1 tool tests only."""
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
from browser.controllers.assignment_tools import navigate_to_url, scroll, take_screenshot, click_on_screen, send_keys
from browser.analyzers.page_analyzer import analyze_page, page_elements

SD = ROOT / "tests" / "screenshots"
SD.mkdir(parents=True, exist_ok=True)

assignment_tools.configure_browser_init(BROWSER_OPTIONS, BROWSER_CONNECTION)
pw, br, page = initialize_browser(BROWSER_OPTIONS, BROWSER_CONNECTION)
initialize(page)
assignment_tools.initialize(page, pw, br)

navigate_to_url.invoke({"url": "https://ui.shadcn.com/docs/forms/react-hook-form"})
time.sleep(2)
yb = page.evaluate("() => window.pageYOffset")
scroll.invoke({"direction": "down"})
scroll.invoke({"direction": "down"})
time.sleep(1)
ya = page.evaluate("() => window.pageYOffset")
page.screenshot(path=str(SD / "03_scroll.png"))
print(f"T3 scroll before={yb} after={ya} OK={ya > yb}")

r = take_screenshot.invoke({"filename": "test_capture.png"})
print(f"T4 screenshot: {r}")

analyze_page.invoke({})
name_el = desc_el = None
for el in page_elements:
    t = (el.get("text") or "").lower()
    ph = (el.get("attributes", {}).get("placeholder") or "").lower()
    c = t + " " + ph
    if el.get("type") in ("input", "textarea") and "name" in c and "description" not in c:
        name_el = el
    if el.get("type") in ("input", "textarea") and "description" in c:
        desc_el = el
print(f"Found name={bool(name_el)} desc={bool(desc_el)}")

if name_el:
    click_on_screen.invoke({"x": int(name_el["center_x"]), "y": int(name_el["center_y"])})
    time.sleep(0.5)
    send_keys.invoke({"text": "E2E Test User"})
if desc_el:
    click_on_screen.invoke({"x": int(desc_el["center_x"]), "y": int(desc_el["center_y"])})
    time.sleep(0.5)
    send_keys.invoke({"text": "Automated end-to-end test description."})

time.sleep(1)
page.screenshot(path=str(SD / "05_form_fill_direct.png"))
vals = page.evaluate("() => Array.from(document.querySelectorAll('input,textarea')).map(e => e.value).filter(Boolean)")
print(f"T5 values={vals}")
close_browser(pw, br)
