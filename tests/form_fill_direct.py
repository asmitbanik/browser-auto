"""Direct form fill with correct shadcn field selectors."""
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
from browser.controllers.assignment_tools import navigate_to_url, scroll

SD = ROOT / "tests" / "screenshots"
assignment_tools.configure_browser_init(BROWSER_OPTIONS, BROWSER_CONNECTION)
pw, br, page = initialize_browser(BROWSER_OPTIONS, BROWSER_CONNECTION)
initialize(page)
assignment_tools.initialize(page, pw, br)

navigate_to_url.invoke({"url": "https://ui.shadcn.com/docs/forms/react-hook-form"})
time.sleep(2)
scroll.invoke({"direction": "top"})
for _ in range(2):
    scroll.invoke({"direction": "down"})
    time.sleep(0.5)

# Target the first demo form (Bug Title + Description)
page.locator("#form-rhf-demo-title").click()
page.locator("#form-rhf-demo-title").fill("E2E Test User")
page.locator("#form-rhf-demo-description").click()
page.locator("#form-rhf-demo-description").fill("Automated end-to-end test description.")
time.sleep(1)
page.screenshot(path=str(SD / "05_form_fill_direct.png"))

vals = page.evaluate("""
    () => ({
        title: document.querySelector('#form-rhf-demo-title')?.value,
        description: document.querySelector('#form-rhf-demo-description')?.value,
    })
""")
print("FILLED:", vals)
close_browser(pw, br)
