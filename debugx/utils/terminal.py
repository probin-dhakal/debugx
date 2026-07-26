"""Minimal terminal/ANSI helpers for the CLI.

debugx keeps its own tiny ANSI helper instead of depending on a heavy
terminal-rendering library, in line with the "minimise dependencies" goal.
Rich formatting for the CLI's nicer output is handled by Typer/rich, which
are already required dependencies of the CLI; this module is used for the
few places debugx prints outside of a Typer/rich context.
"""

from __future__ import annotations

import os
import sys

_RESET = "\033[0m"
_CODES = {
    "bold": "\033[1m",
    "dim": "\033[2m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
}


def supports_color(stream: object = sys.stdout) -> bool:
    """Best-effort detection of ANSI color support."""
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("FORCE_COLOR") is not None:
        return True
    is_a_tty = bool(getattr(stream, "isatty", lambda: False)())
    return is_a_tty and os.environ.get("TERM") != "dumb"


def colorize(text: str, color: str, *, stream: object = sys.stdout) -> str:
    """Wrap ``text`` in an ANSI color code if the stream supports it."""
    if color not in _CODES or not supports_color(stream):
        return text
    return f"{_CODES[color]}{text}{_RESET}"


def terminal_width(default: int = 100) -> int:
    """Return the current terminal width, falling back to ``default``."""
    try:
        return os.get_terminal_size().columns
    except OSError:
        return default
