"""Collects project structure and build-tool metadata.

Detects common Python project markers (pyproject.toml, requirements.txt,
Poetry/uv lockfiles) and, where possible, the declared project name and
version -- all from static files on disk, never executed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from debugx.core.collector import Collector
from debugx.utils.filesystem import find_file_upwards

try:  # pragma: no cover
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]

_IGNORED_DIR_NAMES = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
}


class ProjectCollector(Collector):
    """Project root markers, declared metadata, and a shallow file tree."""

    name = "project"

    def collect(self) -> dict[str, Any]:
        pyproject_path = find_file_upwards("pyproject.toml")
        root = pyproject_path.parent if pyproject_path else Path.cwd()

        metadata: dict[str, Any] = {}
        if pyproject_path:
            metadata = self._parse_pyproject(pyproject_path)

        return {
            "root": str(root),
            "name": metadata.get("name"),
            "version": metadata.get("version"),
            "has_pyproject_toml": pyproject_path is not None,
            "has_requirements_txt": (root / "requirements.txt").exists(),
            "has_setup_py": (root / "setup.py").exists(),
            "has_poetry_lock": (root / "poetry.lock").exists(),
            "has_uv_lock": (root / "uv.lock").exists(),
            "uses_poetry": metadata.get("uses_poetry", False),
            "uses_uv": (root / "uv.lock").exists() or metadata.get("uses_uv", False),
            "build_backend": metadata.get("build_backend"),
            "structure": self._shallow_tree(root),
        }

    @staticmethod
    def _parse_pyproject(path: Path) -> dict[str, Any]:
        try:
            with path.open("rb") as fh:
                data = tomllib.load(fh)
        except (OSError, tomllib.TOMLDecodeError):
            return {}

        project = data.get("project", {})
        poetry = data.get("tool", {}).get("poetry", {})
        build_system = data.get("build-system", {})

        return {
            "name": project.get("name") or poetry.get("name"),
            "version": project.get("version") or poetry.get("version"),
            "uses_poetry": bool(poetry),
            "uses_uv": "uv" in build_system.get("build-backend", ""),
            "build_backend": build_system.get("build-backend"),
        }

    @staticmethod
    def _shallow_tree(root: Path, max_entries: int = 100) -> list[str]:
        try:
            entries = sorted(root.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        except OSError:
            return []

        result = []
        for entry in entries:
            if entry.name in _IGNORED_DIR_NAMES or entry.name.startswith("."):
                continue
            result.append(entry.name + ("/" if entry.is_dir() else ""))
            if len(result) >= max_entries:
                break
        return result
