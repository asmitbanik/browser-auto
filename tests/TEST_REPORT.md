# End-to-End Test Report

**Date:** 2026-06-23  
**Environment:** Windows 10, Chrome 148, Python 3.11, Gemini `gemini-2.5-flash-lite`  
**Tester:** Automated + visual screenshot inspection  

Screenshots: `tests/screenshots/` and `screenshots/`

---

## Expected Tasks & User Flows

| ID | User Flow | How User Runs It |
|----|-----------|------------------|
| F1 | Browser opens and connects to Chrome | `uv run python assignment_runner.py` or `uv run main.py run` |
| F2 | Navigate to any URL | Agent or tools: `navigate` / `navigate_to_url` |
| F3 | Scroll to reveal hidden content | Agent: `scroll("down")` |
| F4 | Capture screenshot | `take_screenshot()` |
| F5 | Fill any web form | Agent task or click + send_keys |
| F6 | Google search | Agent: "Search Google for X" |
| F7 | Open YouTube video | Agent: "Open YouTube and play X" |
| F8 | Assignment demo (shadcn form) | `uv run python assignment_runner.py` |
| F9 | Interactive CLI agent | `uv run main.py run` |
| F10 | CLI diagnostics | `uv run main.py diagnose` |

---

## Test Results

### T1 — Browser opens and connects to Chrome

| | |
|---|---|
| **Steps** | Run `initialize_browser()` → screenshot |
| **Expected** | Chrome connects; page ready |
| **Actual** | Connected to `localhost:9222`. URL `about:blank`. Red agent cursor dot visible. |
| **Screenshot** | `tests/screenshots/01_browser_init.png` |
| **Result** | **PASS** |

---

### T2 — Navigate to URL (example.com)

| | |
|---|---|
| **Steps** | `navigate_to_url("https://example.com")` → screenshot |
| **Expected** | Example Domain page with heading and "Learn more" link |
| **Actual** | URL `https://example.com/`. Heading "Example Domain" and body text visible in browser. |
| **Screenshot** | `tests/screenshots/02_navigation.png` |
| **Result** | **PASS** |

---

### T3 — Scroll down reveals more content

| | |
|---|---|
| **Steps** | Open shadcn form docs → `scroll("down")` twice → compare scrollY |
| **Expected** | Page scrolls; different section visible |
| **Actual** | `scrollY` changed from `0` → `1212`. Screenshot shows "Approach" / code section instead of hero. |
| **Screenshot** | `tests/screenshots/03_scroll.png` |
| **Result** | **PASS** |

---

### T4 — take_screenshot saves PNG file

| | |
|---|---|
| **Steps** | Call `take_screenshot("test_capture.png")` |
| **Expected** | PNG saved under `screenshots/` |
| **Actual** | File saved at `screenshots/test_capture.png` (valid image of shadcn docs page). |
| **Screenshot** | `screenshots/test_capture.png` |
| **Result** | **PASS** |

---

### T5 — Form fill via agent tools (analyze_page + click_on_screen + send_keys)

| | |
|---|---|
| **Steps** | Navigate to shadcn form page → scroll 2x → `analyze_page()` → find Name/Description → click + type |
| **Expected** | Name and Description fields filled |
| **Actual** | `analyze_page()` did **not** find Name/Description fields (`Found name=False desc=False`). Wrong checkboxes got values (`on`, `starter`, `pro`). Form remained empty. |
| **Screenshot** | `tests/screenshots/05_form_fill_direct.png` (failed attempt) |
| **Result** | **FAIL** |

**Bug:** `analyze_page()` misses form fields when they are below the fold or when labels don't match "name"/"description" (page uses **"Bug Title"** not **"Name"**).

---

### T6 — Form fill via direct Playwright selectors (workaround)

| | |
|---|---|
| **Steps** | Scroll to demo form → fill `#form-rhf-demo-title` and `#form-rhf-demo-description` |
| **Expected** | Bug Title = "E2E Test User", Description = test text |
| **Actual** | Values confirmed in DOM. Screenshot shows both fields filled; character counter shows `38/100`. |
| **Screenshot** | `tests/screenshots/05_form_fill_direct.png` |
| **Result** | **PASS** (proves browser layer works; agent tool chain does not) |

---

### T7 — Google search (browser tools, no LLM)

| | |
|---|---|
| **Steps** | Navigate google.com → type "Python programming" → Enter |
| **Expected** | Google results page for query |
| **Actual** | URL contains `search?q=Python+programming`. Results page with AI Overview and Python links visible. |
| **Screenshot** | `tests/screenshots/06_google_search_direct.png` |
| **Result** | **PASS** |

---

### T8 — YouTube video open (browser tools, no LLM)

| | |
|---|---|
| **Steps** | Open YouTube search results for "lofi hip hop" → click first video |
| **Expected** | YouTube `/watch` page with video playing |
| **Actual** | URL `youtube.com/watch?v=lTRiuFIWV54`. "1 A.M Study Session [lofi hip hop]" by Lofi Girl playing. |
| **Screenshot** | `tests/screenshots/07_youtube_direct.png` |
| **Result** | **PASS** |

---

### T9 — Agent-driven navigation (Gemini)

| | |
|---|---|
| **Steps** | `create_agent()` → task: "Go to example.com" |
| **Expected** | Agent navigates to example.com |
| **Actual** | Gemini returned `429 RESOURCE_EXHAUSTED` (free tier limit: 20 requests/day for `gemini-2.5-flash-lite`). Browser stayed on `about:blank`. |
| **Screenshot** | `tests/screenshots/06_agent_example.png` (blank page) |
| **Result** | **FAIL** (blocked by API quota, not verified in browser) |

---

### T10 — Agent Google search

| | |
|---|---|
| **Steps** | Agent task: "Search Google for Python programming" |
| **Expected** | Google results visible |
| **Actual** | Not run — Gemini daily quota exhausted during T9/T11. |
| **Result** | **NOT TESTED** (blocked by API quota) |

---

### T11 — Agent YouTube video

| | |
|---|---|
| **Steps** | Agent task: "Open YouTube and play lofi hip hop" |
| **Expected** | YouTube watch page |
| **Actual** | Not run — API quota exhausted. |
| **Result** | **NOT TESTED** (blocked by API quota) |

---

### T12 — Assignment runner (full Gemini agent flow)

| | |
|---|---|
| **Steps** | `uv run python assignment_runner.py` |
| **Expected** | Navigate to shadcn page, fill Name + Description, screenshot proof |
| **Actual** | Browser navigated to shadcn page successfully. Agent hit `429 RESOURCE_EXHAUSTED` after ~2.5 min. Form **not** filled. Screenshot shows docs page at top with empty form area. |
| **Screenshot** | `screenshots/assignment_final.png` |
| **Result** | **FAIL** |

---

### T13 — CLI diagnose command

| | |
|---|---|
| **Steps** | `uv run main.py diagnose` |
| **Expected** | System diagnostics printed |
| **Actual** | `UnicodeEncodeError` in `print_banner()` — emoji/box-drawing chars fail on Windows `cp1252` console. |
| **Result** | **FAIL** |

---

## Summary

| Category | Pass | Fail | Not Tested |
|----------|------|------|------------|
| Browser tools (no LLM) | 6 | 1 | 0 |
| Agent / Gemini flows | 0 | 2 | 2 |
| CLI | 0 | 1 | 0 |
| **Total** | **6** | **4** | **2** |

---

## Bugs & Issues Found

1. **Gemini API quota** — Free tier `gemini-2.5-flash-lite` allows only ~20 requests/day. All agent-driven flows fail with `429 RESOURCE_EXHAUSTED`. Browser never receives agent commands when quota is hit.

2. **`analyze_page()` misses off-screen form fields** — Does not auto-scroll. Returns empty/wrong elements when demo form is not in viewport.

3. **Assignment spec mismatch** — Assignment says "Name" field; shadcn page now uses **"Bug Title"** (`#form-rhf-demo-title`). Agent prompt references outdated field names.

4. **Windows Unicode crashes** — CLI banner (`print_banner`) and some log messages crash on `cp1252` encoding.

5. **Agent failure leaves browser unchanged** — When Gemini errors, browser stays on initial page; no graceful fallback.

6. **`click_on_screen` + `send_keys` without correct analyze** — Can type into wrong elements (checkboxes) when field detection fails.

---

## Recommendations

1. Upgrade Gemini API plan or switch model/key with higher quota before viva.
2. Auto-scroll before `analyze_page()` when few interactive elements found.
3. Update assignment prompt to use "Bug Title" or scroll-to-form logic.
4. Replace Unicode in CLI banner/logs on Windows (`PYTHONIOENCODING=utf-8` or ASCII-only).
5. Add deterministic fallback in assignment runner when Gemini fails.

---

## Visual Evidence Index

| Screenshot | Proves |
|------------|--------|
| `tests/screenshots/01_browser_init.png` | Browser connects |
| `tests/screenshots/02_navigation.png` | example.com loads |
| `tests/screenshots/03_scroll.png` | Scroll works |
| `screenshots/test_capture.png` | Screenshot tool works |
| `tests/screenshots/05_form_fill_direct.png` | Form fields filled correctly |
| `tests/screenshots/06_google_search_direct.png` | Google search works |
| `tests/screenshots/07_youtube_direct.png` | YouTube video opens |
| `screenshots/assignment_final.png` | Assignment agent did NOT fill form |
