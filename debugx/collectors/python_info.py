"""Collects Python interpreter and virtual environment information."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from importlib.metadata import version as pkg_version
from typing import Any

from debugx.core.collector import Collector


class PythonInfoCollector(Collector):
    """Python version, executable path, and virtual environment details."""

    name = "python_info"

    def is_enabled(self) -> bool:  # always run -- this is foundational info
        return True

    def collect(self) -> dict[str, Any]:
        return {
            "version": platform.python_version(),
            "version_info": {
                "major": sys.version_info.major,
                "minor": sys.version_info.minor,
                "micro": sys.version_info.micro,
                "releaselevel": sys.version_info.releaselevel,
            },
            "implementation": platform.python_implementation(),
            "executable": sys.executable,
            "prefix": sys.prefix,
            "base_prefix": getattr(sys, "base_prefix", sys.prefix),
            "compiler": platform.python_compiler(),
            "build": platform.python_build(),
            "virtual_environment": self._venv_info(),
            "pip_version": self._pip_version(),
            "path_entry_count": len(sys.path),
        }

    @staticmethod
    def _venv_info() -> dict[str, Any]:
        in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
        venv_path = os.environ.get("VIRTUAL_ENV")
        conda_env = os.environ.get("CONDA_DEFAULT_ENV")
        return {
            "active": bool(in_venv or venv_path or conda_env),
            "type": "conda" if conda_env else ("venv" if in_venv or venv_path else None),
            "path": venv_path,
            "conda_environment": conda_env,
        }

    @staticmethod
    def _pip_version() -> str | None:
        try:
            return pkg_version("pip")
        except Exception:  # noqa: BLE001, S110 -- pip metadata lookup is best-effort
            pass
        pip_path = shutil.which("pip") or shutil.which("pip3")
        if not pip_path:
            return None
        try:
            output = subprocess.run(  # noqa: S603
                [sys.executable, "-m", "pip", "--version"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            return output.stdout.strip() or None
        except Exception:  # noqa: BLE001
            return None
