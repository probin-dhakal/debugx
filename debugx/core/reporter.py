"""Writes a :class:`Snapshot` to one or more files on disk.

The Reporter is the only part of debugx that touches the filesystem for
output -- collectors are read-only, and this is the single, auditable
place where files get created and (optionally) compressed.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

from debugx.config import CaptureConfig
from debugx.constants import DEFAULT_OUTPUT_BASENAME
from debugx.core.snapshot import Snapshot
from debugx.logger import get_logger
from debugx.outputs import html as html_output
from debugx.outputs import json as json_output
from debugx.outputs import markdown as markdown_output
from debugx.utils.filesystem import ensure_dir

logger = get_logger("core.reporter")

_EXTENSIONS = {"html": ".html", "json": ".json", "markdown": ".md"}


class Reporter:
    """Renders and writes reports for every format requested in the config."""

    def __init__(self, config: CaptureConfig) -> None:
        self.config = config

    def write(self, snapshot: Snapshot) -> dict[str, Path]:
        """Write every requested output format, returning name -> path written."""
        directory = ensure_dir(self.config.output_directory)
        written: dict[str, Path] = {}

        markdown_text = None
        if "markdown" in self.config.output or "html" in self.config.output:
            markdown_text = markdown_output.render(snapshot)

        for fmt in self.config.output:
            path = directory / f"{DEFAULT_OUTPUT_BASENAME}{_EXTENSIONS[fmt]}"
            if fmt == "json":
                json_output.write(snapshot, path)
            elif fmt == "markdown":
                path.write_text(markdown_text or markdown_output.render(snapshot), encoding="utf-8")
            elif fmt == "html":
                html_output.write(snapshot, path, markdown_text=markdown_text)
            written[fmt] = path
            logger.debug("wrote %s report to %s", fmt, path)

        if self.config.compress:
            written["zip"] = self._compress(directory, written)

        return written

    @staticmethod
    def _compress(directory: Path, written: dict[str, Path]) -> Path:
        archive_path = directory / f"{DEFAULT_OUTPUT_BASENAME}.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path in written.values():
                zf.write(path, arcname=path.name)
        return archive_path
