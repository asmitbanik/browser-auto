"""
Centralized logging configuration for the website automation agent.
"""

import logging
import sys
from datetime import datetime
from pathlib import Path


def setup_logging(
    level: str = "INFO",
    log_file: str | None = None,
    logger_name: str = "browser_agent",
) -> logging.Logger:
    """
    Configure hierarchical logging for agent, browser, and CLI components.

    Parameters:
        level: Log level (DEBUG, INFO, WARNING, ERROR).
        log_file: Optional file path; defaults to logs/agent_<timestamp>.log.
        logger_name: Root logger name.

    Returns: Configured root logger.
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    logs_dir = Path("logs")
    logs_dir.mkdir(parents=True, exist_ok=True)

    if log_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = str(logs_dir / f"agent_{timestamp}.log")

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger(logger_name)
    root.setLevel(log_level)
    root.handlers.clear()

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(log_level)
    console.setFormatter(formatter)
    root.addHandler(console)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

    for component in ("agent", "browser", "cli", "assignment"):
        logging.getLogger(f"{logger_name}.{component}").setLevel(log_level)

    root.info("Logging initialized — file: %s", log_file)
    return root
