"""Single agent task test. Usage: uv run python tests/agent_task_test.py "task" output.png"""
import os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
from dotenv import load_dotenv
load_dotenv(override=True)

task = sys.argv[1] if len(sys.argv) > 1 else "Go to example.com"
shot_name = sys.argv[2] if len(sys.argv) > 2 else "agent_result.png"

from browser.browser_setup import initialize_browser, close_browser
from browser.controllers.browser_controller import initialize
from browser.controllers import assignment_tools
from agent.agent import create_agent
from configurations.config import BROWSER_OPTIONS, BROWSER_CONNECTION

SD = ROOT / "tests" / "screenshots"
SD.mkdir(parents=True, exist_ok=True)

assignment_tools.configure_browser_init(BROWSER_OPTIONS, BROWSER_CONNECTION)
pw, br, page = initialize_browser(BROWSER_OPTIONS, BROWSER_CONNECTION)
initialize(page)
assignment_tools.initialize(page, pw, br)

agent = create_agent()
print("TASK:", task)
result = agent.invoke(task)
print("OUTPUT:", result.get("output", ""))
time.sleep(2)
path = SD / shot_name
page.screenshot(path=str(path))
print("URL:", page.url)
print("TITLE:", page.title())
print("SCREENSHOT:", path)
close_browser(pw, br)
