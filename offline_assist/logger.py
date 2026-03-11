"""
Centralised colour logger for Jarvis.

Usage in every module:
    from logger import get_logger
    log = get_logger(__name__)

Output:
  • Console (stdout) — colour-coded, visible over SSH in real time
  • logs/jarvis.log  — plain text rotating file (no ANSI codes)

Colour scheme (SSH terminal):
  DEBUG  → grey
  INFO   → green
  WARNING→ yellow
  ERROR  → red / bold
"""

import logging
import logging.handlers
import os
import config

# ── ANSI colour codes ─────────────────────────────────────
_RESET  = "\033[0m"
_GREY   = "\033[38;5;240m"
_GREEN  = "\033[32m"
_YELLOW = "\033[33m"
_RED    = "\033[31;1m"
_CYAN   = "\033[36m"
_BOLD   = "\033[1m"

_LEVEL_COLOURS = {
    "DEBUG":    _GREY,
    "INFO":     _GREEN,
    "WARNING":  _YELLOW,
    "ERROR":    _RED,
    "CRITICAL": _RED,
}

class _ColourFormatter(logging.Formatter):
    """Formatter that adds ANSI colour to level name and message."""
    _BASE_FMT = "%(asctime)s | {colour}%(levelname)-7s{reset} | {cyan}%(shortname)-18s{reset} | %(message)s"

    def format(self, record):
        colour = _LEVEL_COLOURS.get(record.levelname, "")
        # Shorten logger name for display
        record.shortname = record.name.replace("jarvis.", "")[-18:]
        formatter = logging.Formatter(
            fmt=self._BASE_FMT.format(colour=colour, reset=_RESET, cyan=_CYAN),
            datefmt="%H:%M:%S",
        )
        return formatter.format(record)

class _PlainFormatter(logging.Formatter):
    """Plain formatter for log file — no ANSI codes."""
    def format(self, record):
        record.shortname = record.name.replace("jarvis.", "")[-18:]
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-7s | %(shortname)-18s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        return formatter.format(record)

_initialised = False

def _init():
    global _initialised
    if _initialised:
        return
    _initialised = True

    os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)

    console = logging.StreamHandler()
    console.setLevel(logging.DEBUG)
    console.setFormatter(_ColourFormatter())

    fh = logging.handlers.RotatingFileHandler(
        config.LOG_FILE,
        maxBytes=config.LOG_MAX_BYTES,
        backupCount=config.LOG_BACKUP_COUNT,
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(_PlainFormatter())

    root = logging.getLogger("jarvis")
    root.setLevel(logging.DEBUG)
    root.addHandler(console)
    root.addHandler(fh)
    root.propagate = False  

def get_logger(name: str) -> logging.Logger:
    _init()
    short = name.replace("offline_assistant.", "")
    return logging.getLogger(f"jarvis.{short}")
