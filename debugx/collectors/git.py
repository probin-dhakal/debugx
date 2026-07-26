"""Collects git repository information via the ``git`` executable.

All git invocations use a fixed argument list (never ``shell=True``, never
user-controlled command strings) so this collector cannot be used as a
command-injection vector.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

from debugx.core.collector import Collector
from debugx.utils.filesystem import find_file_upwards

_GIT_TIMEOUT = 3


class GitCollector(Collector):
    """Current branch, commit, and working tree status."""

    name = "git"

    def collect(self) -> dict[str, Any]:
        git_dir = find_file_upwards(".git")
        if git_dir is None:
            return {"is_repository": False}

        repo_root = git_dir.parent
        git_bin = shutil.which("git")
        if git_bin is None:
            return {
                "is_repository": True,
                "repository_root": str(repo_root),
                "note": "git executable not found on PATH",
            }

        data: dict[str, Any] = {"is_repository": True, "repository_root": str(repo_root)}
        data["branch"] = self._run(git_bin, repo_root, ["rev-parse", "--abbrev-ref", "HEAD"])
        data["commit"] = self._run(git_bin, repo_root, ["rev-parse", "HEAD"])
        data["commit_short"] = self._run(git_bin, repo_root, ["rev-parse", "--short", "HEAD"])
        data["last_commit_message"] = self._run(git_bin, repo_root, ["log", "-1", "--pretty=%s"])
        data["last_commit_author"] = self._run(git_bin, repo_root, ["log", "-1", "--pretty=%an"])
        data["last_commit_date"] = self._run(git_bin, repo_root, ["log", "-1", "--pretty=%aI"])
        data["remote_url"] = self._sanitise_remote(
            self._run(git_bin, repo_root, ["remote", "get-url", "origin"])
        )

        status_lines = self._run_lines(git_bin, repo_root, ["status", "--porcelain"])
        data["is_dirty"] = bool(status_lines)
        data["modified_files"] = [line[3:] for line in status_lines if line[:2].strip() in {"M", "MM"}][:100]
        data["untracked_files"] = [line[3:] for line in status_lines if line.startswith("??")][:100]
        data["staged_files"] = [line[3:] for line in status_lines if line[:1] in {"A", "M", "D", "R"}][:100]
        data["total_changed_files"] = len(status_lines)

        tags = self._run(git_bin, repo_root, ["describe", "--tags", "--always"])
        data["describe"] = tags

        return data

    @staticmethod
    def _sanitise_remote(url: str | None) -> str | None:
        """Strip embedded credentials from a remote URL, e.g. https://user:token@host."""
        if not url or "@" not in url or "://" not in url:
            return url
        scheme, rest = url.split("://", 1)
        if "@" in rest:
            _, host_and_path = rest.split("@", 1)
            return f"{scheme}://{host_and_path}"
        return url

    @staticmethod
    def _run(git_bin: str, cwd: Path, args: list[str]) -> str | None:
        try:
            result = subprocess.run(  # noqa: S603
                [git_bin, *args],
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=_GIT_TIMEOUT,
                check=False,
            )
            output = result.stdout.strip()
            return output or None
        except (subprocess.SubprocessError, OSError):
            return None

    @classmethod
    def _run_lines(cls, git_bin: str, cwd: Path, args: list[str]) -> list[str]:
        output = cls._run(git_bin, cwd, args)
        if not output:
            return []
        return output.splitlines()
