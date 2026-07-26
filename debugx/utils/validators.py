"""Input validation helpers shared by :mod:`debugx.config` and the CLI."""

from __future__ import annotations

from pathlib import Path

from debugx.constants import OUTPUT_FORMAT_ALIASES, SUPPORTED_OUTPUT_FORMATS
from debugx.exceptions import ValidationError


def validate_output_formats(formats: tuple[str, ...] | list[str] | str) -> tuple[str, ...]:
    """Normalise and validate requested output formats.

    Accepts a single string, a list/tuple of strings, and common aliases
    (``"md"`` -> ``"markdown"``). Duplicates are removed while preserving
    the first-seen order.
    """
    if isinstance(formats, str):
        formats = [formats]

    normalised: list[str] = []
    for raw in formats:
        key = raw.strip().lower()
        canonical = OUTPUT_FORMAT_ALIASES.get(key)
        if canonical is None:
            raise ValidationError(
                f"unsupported output format '{raw}'. "
                f"Supported formats: {', '.join(SUPPORTED_OUTPUT_FORMATS)}"
            )
        if canonical not in normalised:
            normalised.append(canonical)

    if not normalised:
        raise ValidationError("at least one output format must be requested")

    return tuple(normalised)


def validate_output_directory(directory: str | Path) -> str:
    """Validate that ``directory`` is usable as an output location.

    The directory does not need to exist yet (it is created lazily by the
    reporter) but it must not point at an existing file.
    """
    path = Path(directory).expanduser()
    if path.exists() and path.is_file():
        raise ValidationError(f"output_directory '{path}' points to an existing file")
    return str(path)


def validate_port(port: int) -> int:
    """Validate a TCP/UDP port number."""
    if not isinstance(port, int) or not (0 < port < 65536):
        raise ValidationError(f"invalid port number: {port!r}")
    return port
