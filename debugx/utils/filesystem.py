"""Filesystem helpers used by collectors.

Every function here is read-only and bounded (size caps, depth caps) so a
misbehaving project (e.g. a multi-gigabyte log file) can never turn a
debug snapshot into a slow or memory-hungry operation.
"""

from __future__ import annotations

from pathlib import Path

from debugx.constants import LOG_MAX_BYTES


def find_file_upwards(filename: str, start: Path | str | None = None, max_levels: int = 8) -> Path | None:
    """Search for ``filename`` in ``start`` and its ancestors.

    Used to locate project markers like ``.git`` or ``pyproject.toml``
    without assuming the current working directory is the project root.
    """
    current = Path(start or Path.cwd()).resolve()
    for _ in range(max_levels):
        candidate = current / filename
        if candidate.exists():
            return candidate
        if current.parent == current:
            break
        current = current.parent
    return None


def ensure_dir(path: Path | str) -> Path:
    """Create ``path`` (and parents) if it doesn't exist, returning it."""
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def human_readable_size(num_bytes: float) -> str:
    """Format a byte count as a human-readable string, e.g. ``"1.5 GB"``."""
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if abs(value) < 1024.0:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} {unit}"
        value /= 1024.0
    return f"{value:.1f} EB"


def tail_lines(path: Path | str, num_lines: int, max_bytes: int = LOG_MAX_BYTES) -> list[str]:
    """Return up to ``num_lines`` trailing lines of a text file.

    Reads at most ``max_bytes`` from the end of the file to avoid loading
    huge log files into memory just to grab the last few lines.
    """
    file_path = Path(path)
    size = file_path.stat().st_size
    read_size = min(size, max_bytes)

    with file_path.open("rb") as fh:
        if size > read_size:
            fh.seek(-read_size, 2)
        else:
            fh.seek(0)
        data = fh.read()

    text = data.decode("utf-8", errors="replace")
    lines = text.splitlines()
    return lines[-num_lines:]


def safe_glob(root: Path | str, patterns: tuple[str, ...], max_matches: int = 20) -> list[Path]:
    """Glob for ``patterns`` under ``root``, capped at ``max_matches`` files."""
    root_path = Path(root)
    matches: list[Path] = []
    for pattern in patterns:
        for match in root_path.glob(pattern):
            if match.is_file():
                matches.append(match)
            if len(matches) >= max_matches:
                return matches
    return matches


def is_within_size_limit(path: Path | str, max_bytes: int = LOG_MAX_BYTES * 50) -> bool:
    """Guard against accidentally reading enormous files."""
    try:
        return Path(path).stat().st_size <= max_bytes
    except OSError:
        return False
