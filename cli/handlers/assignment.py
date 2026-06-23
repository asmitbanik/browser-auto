"""
Assignment 04 command — run the shadcn form-filling demo.
"""

from argparse import Namespace

from cli.core import print_status_bar, print_section_header


def command_assignment(args: Namespace) -> bool:
    """Run Assignment 04 website automation demo."""
    from assignment_runner import run_assignment

    print_section_header("Assignment 04 — Website Automation Agent")
    print_status_bar("Running Gemini-powered form automation demo...", "PROGRESS")

    success = run_assignment(
        headless=getattr(args, "headless", False),
        log_level=getattr(args, "log_level", "INFO"),
    )

    if success:
        print_status_bar("Assignment demo completed successfully!", "SUCCESS")
    else:
        print_status_bar("Assignment demo finished with issues — check logs/", "WARNING")

    return success
