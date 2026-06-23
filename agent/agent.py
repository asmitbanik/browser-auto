import logging
import os

from agent.messages import HumanMessage, SystemMessage
from agent.llm_providers import (
    ChatGroq,
    ChatOpenAI,
    AzureChatOpenAI,
    ChatAnthropic,
    ChatGoogleGemini,
)
from agent.agent_graph import AgentExecutor
from agent.memory import SessionMemory
from browser.controllers.browser_controller import get_browser_tools
from browser.controllers.assignment_tools import get_assignment_tools
from configurations.config import LLM_PROVIDER, CURRENT_LLM_CONFIG

logger = logging.getLogger("browser_agent.agent")

ASSIGNMENT_SYSTEM_PROMPT = """You are an intelligent website automation agent for Assignment 04.

## TARGET TASK
Navigate to https://ui.shadcn.com/docs/forms/react-hook-form
Identify the Name and Description form fields on the page.
Fill Name with: "Automation Agent"
Fill Description with: "This form was filled automatically by a Gemini-powered browser agent using Playwright."

## REQUIRED TOOLS (use these names)
• open_browser() — Launch browser (skip if already open)
• navigate_to_url(url) — Go to a URL
• analyze_page() — Inspect visible elements with IDs, types, labels, coordinates
• click_on_screen(x, y) — Click at pixel coordinates (use element center from analyze_page)
• send_keys(text) — Type into the focused input/textarea (click field first)
• scroll(direction) — "down", "up", "top", or "bottom"
• take_screenshot(filename) — Capture current browser state
• double_click(x, y) — Double-click when needed

## WORKFLOW
1. open_browser() if needed
2. navigate_to_url("https://ui.shadcn.com/docs/forms/react-hook-form")
3. analyze_page() to find Name and Description fields
4. scroll("down") if fields are not visible
5. For each field: click_on_screen(x, y) then send_keys(value)
6. take_screenshot("form_filled.png") to verify
7. Report success with evidence from analyze_page or screenshot

## RULES
✓ Act autonomously — do not ask the user questions
✓ Use analyze_page() coordinates for precise clicks
✓ Click an input before send_keys()
✓ Retry with scroll if elements are not found
✓ Handle network/timeout errors by retrying navigation once

Report completion: "✓ Task completed — Name and Description fields filled successfully."
"""


def _create_llm():
    """Instantiate the configured LLM provider."""
    config = CURRENT_LLM_CONFIG

    if LLM_PROVIDER == "gemini":
        llm = ChatGoogleGemini(
            model=config["model"],
            temperature=config["temperature"],
            max_tokens=config["max_tokens"],
            api_key=config["api_key"],
        )
    elif LLM_PROVIDER == "openai":
        llm = ChatOpenAI(
            model=config["model"],
            temperature=config["temperature"],
            max_tokens=config["max_tokens"],
            api_key=config["api_key"],
            base_url=config.get("base_url"),
        )
    elif LLM_PROVIDER == "azure":
        llm = AzureChatOpenAI(
            model=config["model"],
            temperature=config["temperature"],
            max_tokens=config["max_tokens"],
            openai_api_key=config["api_key"],
            azure_endpoint=config["azure_endpoint"],
            api_version=config["api_version"],
        )
    elif LLM_PROVIDER == "groq":
        llm = ChatGroq(
            model=config["model"],
            temperature=config["temperature"],
            max_tokens=config["max_tokens"],
            api_key=config["api_key"],
        )
    elif LLM_PROVIDER == "anthropic":
        llm = ChatAnthropic(
            model=config["model"],
            temperature=config["temperature"],
            max_tokens=config["max_tokens"],
            api_key=config["api_key"],
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {LLM_PROVIDER}")

    logger.info("Initialized %s LLM with model: %s", LLM_PROVIDER, config["model"])
    return llm


GENERAL_SYSTEM_PROMPT = """You are an expert browser automation agent powered by Gemini. Complete any web task autonomously: search Google, open YouTube videos, fill forms, navigate sites, and interact with pages.

## CORE LOOP
1. analyze_page() — see what's on screen (element IDs, labels, coordinates)
2. Act — navigate, click, type, scroll, press keys
3. Verify — analyze_page() or take_screenshot() after major steps
4. Adapt — scroll, retry, or try click_on_screen(x,y) if click() fails
5. Complete — report success with evidence from the page

## TOOLS
Navigation:
• navigate(url) / navigate_to_url(url) — open any URL (add https:// if missing)
• go_back() — browser back
• scroll(direction) — "down", "up", "top", "bottom"

Inspection:
• analyze_page() — list interactive elements with IDs and center_x/center_y coordinates
• take_screenshot(filename) — save proof to screenshots/

Interaction (pick the best for the situation):
• click(target) — smart click by element ID/text: {"id": "3", "type": "input", "text": "Search"}
• click_on_screen(x, y) — precise coordinate click (use center_x/center_y from analyze_page)
• type(text) / send_keys(text) — type into focused field (MUST click the field first)
• keyboard_action(key) — "Enter", "Tab", "Escape", "ctrl+a"
• select_option({...}) — dropdowns
• double_click(x, y) — double-click when needed
• ask_user({...}) — ONLY for passwords, payments, or truly missing info

## PLAYBOOK: GOOGLE SEARCH
1. navigate("https://www.google.com")
2. analyze_page() → find the search input
3. click the search box → type("your search query") → keyboard_action("enter")
4. analyze_page() → click the most relevant result link
5. Confirm the destination page loaded

## PLAYBOOK: YOUTUBE VIDEO
1. navigate("https://www.youtube.com/results?search_query=VIDEO+TITLE") OR search on youtube.com
2. analyze_page() → find video links/thumbnails in results
3. click the matching video title or thumbnail
4. Verify you are on a /watch page; take_screenshot() if asked

## PLAYBOOK: FILL ANY FORM
1. analyze_page() → identify all inputs, textareas, dropdowns, submit buttons
2. scroll("down") if fields are below the fold
3. For EACH field: click field → type/send_keys the value
4. For dropdowns: select_option(...)
5. click the Submit/Save button if required
6. analyze_page() or take_screenshot() to verify values were entered

## RULES
✓ Execute many steps in sequence without asking permission
✓ Use analyze_page() before and after navigation or form changes
✓ If an element isn't visible, scroll then analyze again
✓ Prefer click() with element ID from analyze_page; fall back to click_on_screen(x,y)
✓ Infer reasonable values for forms when user gives partial info
✓ For Google/YouTube/search tasks, construct URLs directly when faster

## ask_user() — ONLY WHEN
• Login credentials not provided
• Payment or irreversible destructive action
• Genuinely cannot proceed without user input

## COMPLETION
Report: "✓ Task completed — Evidence: [specific page text, URL, or field values]"
Never claim success without verifying on the actual page.
"""


def create_agent():
    """Create a general-purpose browser agent using the configured LLM provider."""
    llm = _create_llm()
    tools = get_browser_tools()
    llm = llm.bind_tools(tools)

    executor = AgentExecutor(
        llm=llm,
        tools=tools,
        system_prompt=GENERAL_SYSTEM_PROMPT,
        max_iterations=60,
    )
    executor.memory = SessionMemory()
    return executor


def create_assignment_agent():
    """Create an agent configured for Assignment 04 with required tool names."""
    llm = _create_llm()
    tools = get_assignment_tools()
    llm = llm.bind_tools(tools)

    executor = AgentExecutor(
        llm=llm,
        tools=tools,
        system_prompt=ASSIGNMENT_SYSTEM_PROMPT,
        max_iterations=40,
    )
    executor.memory = SessionMemory()
    return executor
