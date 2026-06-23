# Assignment 04 — Architecture Document

## Overview

This project implements an **intelligent website automation agent** that uses **Google Gemini** for decision-making and **Playwright** for browser control. It fulfills Assignment 04 requirements: autonomous navigation, element detection, and form filling on the [shadcn react-hook-form docs](https://ui.shadcn.com/docs/forms/react-hook-form).

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Gemini as LLM** | Strong function-calling support; free tier available via Google AI Studio |
| **Playwright over Puppeteer** | Better Python ecosystem, reliable cross-browser automation |
| **Modular tools** | Each capability is a composable `@tool` the agent can chain |
| **DOM analysis + coordinates** | `analyze_page()` maps elements with IDs and pixel centers; agent clicks precisely |
| **Reference repo pattern** | Built on existing browser-agent architecture (agent loop, controllers, CLI) |

## System Architecture

```
┌──────────────────────────────────────────────────────────────┐
│  assignment_runner.py / CLI: assignment                      │
├──────────────────────────────────────────────────────────────┤
│  Agent Layer (agent/)                                        │
│    AgentExecutor → ChatGoogleGemini → tool selection loop    │
├──────────────────────────────────────────────────────────────┤
│  Tools Layer (browser/controllers/assignment_tools.py)       │
│    open_browser | navigate_to_url | take_screenshot          │
│    click_on_screen | send_keys | scroll | double_click       │
│    analyze_page (intelligent element detection)              │
├──────────────────────────────────────────────────────────────┤
│  Browser Layer (Playwright + browser_setup.py)               │
├──────────────────────────────────────────────────────────────┤
│  Target: ui.shadcn.com/docs/forms/react-hook-form            │
└──────────────────────────────────────────────────────────────┘
```

## Agent Workflow

```mermaid
sequenceDiagram
    participant User
    participant Runner
    participant Agent
    participant Gemini
    participant Tools
    participant Browser

    User->>Runner: assignment_runner.py
    Runner->>Browser: initialize_browser()
    Runner->>Agent: create_assignment_agent()
    Agent->>Gemini: task + system prompt
    loop Until task complete
        Gemini->>Agent: tool_calls
        Agent->>Tools: invoke (navigate, analyze, click, send_keys...)
        Tools->>Browser: Playwright actions
        Browser-->>Tools: page state / result
        Tools-->>Agent: tool result
        Agent->>Gemini: conversation + results
    end
    Agent-->>Runner: completion message
    Runner->>Tools: take_screenshot()
```

## Required Tools Implementation

| Tool | Module | Behavior |
|------|--------|----------|
| `open_browser` | `assignment_tools.py` | Launches/connects Chrome via Playwright CDP |
| `navigate_to_url` | `assignment_tools.py` | `page.goto()` with timeout handling |
| `take_screenshot` | `assignment_tools.py` | Saves PNG to `screenshots/` |
| `click_on_screen(x, y)` | `assignment_tools.py` | Coordinate click via DOM + visual cursor |
| `send_keys(text)` | `assignment_tools.py` | Clears focused field, types text |
| `scroll(direction)` | `assignment_tools.py` | Viewport scroll up/down/top/bottom |
| `double_click(x, y)` | `assignment_tools.py` | `page.mouse.dblclick()` |
| `analyze_page` | `page_analyzer.py` | DOM scan → element IDs, labels, coordinates |

## Element Detection Strategy

1. **Primary**: `analyze_page()` runs JavaScript in the browser to collect visible interactive elements.
2. **Identification**: Elements matched by label text ("Name", "Description"), placeholder, aria-label, and type.
3. **Interaction**: Agent uses `center_x` / `center_y` from analysis → `click_on_screen` → `send_keys`.
4. **Fallback**: `scroll("down")` and re-analyze if fields are below the fold.

## Error Handling

- **Network/timeouts**: `navigate_to_url` catches exceptions and returns error strings to the agent for retry.
- **Browser not open**: Every tool checks `page is None` before acting.
- **Element not found**: Agent re-runs `analyze_page()` and scrolls per system prompt instructions.
- **LLM errors**: `ChatGoogleGemini` returns error messages instead of crashing the loop.

## Logging

`configurations/logging_config.py` writes structured logs to:

- **Console** — real-time agent actions
- **`logs/agent_<timestamp>.log`** — full session trace for viva demonstration

## Configuration

Environment variables (`.env`):

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.0-flash
BROWSER_HEADLESS=false
LOG_LEVEL=INFO
```

## How to Run (Viva Demo)

```bash
# Install
uv sync
uv run playwright install chromium

# Configure API key
cp .env.example .env
# Edit GEMINI_API_KEY

# Run assignment demo
uv run python assignment_runner.py

# Or via CLI
uv run main.py assignment
```

Screenshots are saved to `screenshots/assignment_final.png` after completion.
