"""Markdown output renderer, optimised for pasting into GitHub issues."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from debugx.core.snapshot import Snapshot
from debugx.exceptions import OutputError


def _kv_table(data: dict[str, Any]) -> str:
    if not data:
        return "_no data_\n"
    lines = ["| Key | Value |", "| --- | --- |"]
    for key, value in data.items():
        rendered = _render_value(value)
        lines.append(f"| `{key}` | {rendered} |")
    return "\n".join(lines) + "\n"


def _render_value(value: Any, max_len: int = 300) -> str:
    text = json.dumps(value, default=str) if isinstance(value, (dict, list)) else str(value)
    text = text.replace("|", "\\|").replace("\n", " ")
    if len(text) > max_len:
        text = text[:max_len] + "…"
    return text


def _details(summary: str, body: str, *, open_by_default: bool = False) -> str:
    open_attr = " open" if open_by_default else ""
    return f"<details{open_attr}>\n<summary>{summary}</summary>\n\n{body}\n\n</details>\n"


def render(snapshot: Snapshot) -> str:
    """Render a snapshot to a GitHub-flavoured Markdown document."""
    parts: list[str] = []
    parts.append("# debugx Debug Report\n")
    parts.append(f"**Generated:** {snapshot.generated_at}  ")
    parts.append(f"**Schema version:** {snapshot.schema_version}  ")
    parts.append(f"**Capture duration:** {snapshot.duration_seconds}s\n")

    summary = snapshot.summary
    parts.append("## Summary\n")
    parts.append(_kv_table(summary))

    if snapshot.summary.get("has_active_exception"):
        parts.append(
            "\n> **An active exception was captured in this report -- see the Exception section below.**\n"
        )

    parts.append("\n## Collectors\n")
    for name, entry in snapshot.collectors.items():
        if entry.get("skipped"):
            parts.append(_details(f"`{name}` (skipped)", "_This collector was disabled for this capture._"))
            continue

        status = "OK" if entry.get("success") else "FAILED"
        summary_line = f"`{name}` -- {status} ({entry.get('execution_time')}s)"

        if not entry.get("success"):
            body = f"**Error:** `{entry.get('exception')}`\n\n```\n{entry.get('error')}\n```"
        elif name == "exception" and entry.get("data", {}).get("present"):
            tb = entry["data"].get("formatted_traceback", "")
            body = f"```python\n{tb}\n```"
        elif name == "stacktrace":
            code = entry.get("data", {}).get("formatted", "")
            body = f"```python\n{code}\n```"
        else:
            body = _kv_table(entry.get("data", {}))

        parts.append(_details(summary_line, body))

    if snapshot.plugins:
        parts.append("\n## Plugins\n")
        for plugin_entry in snapshot.plugins:
            status = "OK" if plugin_entry.get("success") else "FAILED"
            summary_line = f"`{plugin_entry['name']}` v{plugin_entry.get('version')} -- {status}"
            if plugin_entry.get("success"):
                body = _kv_table(plugin_entry.get("data", {}))
            else:
                body = f"```\n{plugin_entry.get('error')}\n```"
            parts.append(_details(summary_line, body))

    if snapshot.performance:
        parts.append("\n## Performance\n")
        parts.append(f"Total duration: **{snapshot.performance['total_duration_seconds']}s**\n")
        parts.append("\n### Slowest collectors\n")
        parts.append("| Collector | Time (s) |\n| --- | --- |")
        for item in snapshot.performance["slowest_collectors"]:
            parts.append(f"| `{item['name']}` | {item['execution_time']} |")
        parts.append("")

    parts.append(
        "\n---\n_Generated offline by [debugx](https://pypi.org/project/debugx/). No data was uploaded._\n"
    )
    return "\n".join(parts)


def write(snapshot: Snapshot, path: Path) -> Path:
    """Write a snapshot to ``path`` as Markdown, returning the path written."""
    try:
        path.write_text(render(snapshot), encoding="utf-8")
    except OSError as exc:
        raise OutputError("markdown", str(exc)) from exc
    return path
