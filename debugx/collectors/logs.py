"""Collects recent entries from common log file locations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from debugx.constants import LOG_SEARCH_GLOBS, LOG_TAIL_LINES
from debugx.core.collector import Collector
from debugx.utils.filesystem import find_file_upwards, is_within_size_limit, safe_glob, tail_lines
from debugx.utils.masking import mask_string


class LogsCollector(Collector):
    """Tail of recently modified log files found near the project root."""

    name = "logs"

    def collect(self) -> dict[str, Any]:
        pyproject = find_file_upwards("pyproject.toml")
        root = pyproject.parent if pyproject else Path.cwd()

        files = safe_glob(root, LOG_SEARCH_GLOBS)
        files = [f for f in files if is_within_size_limit(f)]
        files.sort(key=lambda f: f.stat().st_mtime, reverse=True)

        logs: list[dict[str, Any]] = []
        for file_path in files[:10]:
            try:
                lines = tail_lines(file_path, LOG_TAIL_LINES)
            except OSError as exc:
                logs.append({"path": str(file_path), "error": str(exc)})
                continue

            masked_lines = [mask_string(line) if self.config.mask_secrets else line for line in lines]
            logs.append(
                {
                    "path": (
                        str(file_path.relative_to(root)) if file_path.is_relative_to(root) else str(file_path)
                    ),
                    "size_bytes": file_path.stat().st_size,
                    "line_count_shown": len(masked_lines),
                    "lines": masked_lines,
                }
            )

        return {
            "search_root": str(root),
            "files_found": len(files),
            "logs": logs,
        }
