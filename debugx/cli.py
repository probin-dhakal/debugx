"""debugx's Typer-based command line interface.

Installed as the ``debugx`` console script (see ``pyproject.toml``) and
also runnable via ``python -m debugx``.
"""

from __future__ import annotations

import json
import shutil
import socket
import sys
from pathlib import Path
from typing import Any, Optional

import typer
from rich.console import Console
from rich.table import Table

from debugx.config import CaptureConfig
from debugx.core.capture import capture_with_config
from debugx.core.plugin_manager import PluginManager
from debugx.core.snapshot import Snapshot
from debugx.exceptions import DebugXError
from debugx.outputs import html as html_output
from debugx.outputs import markdown as markdown_output
from debugx.utils.filesystem import ensure_dir
from debugx.version import __version__

app = typer.Typer(
    name="debugx",
    help="Capture a complete, offline debugging snapshot of your Python environment.",
    no_args_is_help=True,
    add_completion=True,
)
console = Console()
err_console = Console(stderr=True)


def _resolve_formats(html_: bool, json_: bool, markdown_: bool, all_: bool) -> tuple[str, ...] | None:
    if all_:
        return ("html", "json", "markdown")
    formats = [name for name, flag in (("html", html_), ("json", json_), ("markdown", markdown_)) if flag]
    return tuple(formats) if formats else None


@app.command()
def capture(
    html: bool = typer.Option(False, "--html", help="Write the HTML report."),
    json_: bool = typer.Option(False, "--json", help="Write the JSON report."),
    markdown: bool = typer.Option(False, "--markdown", help="Write the Markdown report."),
    all_formats: bool = typer.Option(False, "--all", help="Write HTML, JSON, and Markdown (default)."),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Directory to write reports into."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose debugx logging."),
    config_file: Optional[Path] = typer.Option(None, "--config", help="Load a TOML/JSON config file first."),
    compress: bool = typer.Option(False, "--compress", help="Also bundle the reports into a .zip archive."),
    no_git: bool = typer.Option(False, "--no-git", help="Skip git repository collection."),
    no_network: bool = typer.Option(False, "--no-network", help="Skip network/connectivity collection."),
    no_packages: bool = typer.Option(False, "--no-packages", help="Skip installed-package collection."),
    no_logs: bool = typer.Option(False, "--no-logs", help="Skip log file collection."),
    no_processes: bool = typer.Option(False, "--no-processes", help="Skip running-process collection."),
    no_mask: bool = typer.Option(
        False, "--no-mask-secrets", help="Disable secret masking (not recommended)."
    ),
) -> None:
    """Capture a debugging snapshot and write reports to disk."""
    overrides: dict[str, Any] = {}
    formats = _resolve_formats(html, json_, markdown, all_formats)
    if formats is not None:
        overrides["output"] = formats
    if output is not None:
        overrides["output_directory"] = output
    if verbose:
        overrides["verbose"] = True
    if compress:
        overrides["compress"] = True
    if no_git:
        overrides["include_git"] = False
    if no_network:
        overrides["include_network"] = False
    if no_packages:
        overrides["include_packages"] = False
    if no_logs:
        overrides["include_logs"] = False
    if no_processes:
        overrides["include_processes"] = False
    if no_mask:
        overrides["mask_secrets"] = False

    try:
        base_config = CaptureConfig.from_file(config_file) if config_file else CaptureConfig()
        run_config = base_config.merged_with(**overrides)
    except DebugXError as exc:
        err_console.print(f"[bold red]Configuration error:[/] {exc}")
        raise typer.Exit(code=1) from exc

    console.print("[bold cyan]Capturing debug snapshot...[/]")
    try:
        result = capture_with_config(run_config)
    except DebugXError as exc:
        err_console.print(f"[bold red]Capture failed:[/] {exc}")
        raise typer.Exit(code=1) from exc

    table = Table(title="debugx capture complete", show_header=True, header_style="bold cyan")
    table.add_column("Format")
    table.add_column("Path")
    for fmt, path in result.files.items():
        table.add_row(fmt, str(path))
    console.print(table)

    summary = result.snapshot.summary
    console.print(
        f"[green]Done[/] in {result.snapshot.duration_seconds}s -- "
        f"{summary['collectors_run']} collectors run, {summary['collectors_failed']} failed."
    )
    if summary.get("collectors_failed"):
        console.print(f"[yellow]Failed collectors:[/] {', '.join(summary['failed_collector_names'])}")


@app.command()
def report(
    source: Path = typer.Argument(..., help="Path to an existing debug_report.json snapshot file."),
    html: bool = typer.Option(False, "--html", help="Render the HTML report."),
    markdown: bool = typer.Option(False, "--markdown", help="Render the Markdown report."),
    all_formats: bool = typer.Option(False, "--all", help="Render both HTML and Markdown."),
    output: str = typer.Option(".", "--output", "-o", help="Directory to write rendered reports into."),
) -> None:
    """Re-render HTML/Markdown reports from a previously captured JSON snapshot."""
    if not source.is_file():
        err_console.print(f"[bold red]Not found:[/] {source}")
        raise typer.Exit(code=1)

    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        err_console.print(f"[bold red]Invalid JSON snapshot:[/] {exc}")
        raise typer.Exit(code=1) from exc

    snapshot = Snapshot(
        generated_at=raw.get("generated_at", ""),
        schema_version=raw.get("schema_version", ""),
        duration_seconds=raw.get("duration_seconds", 0.0),
        collectors=raw.get("collectors", {}),
        plugins=raw.get("plugins", []),
        summary=raw.get("summary", {}),
        performance=raw.get("performance"),
        config=raw.get("config", {}),
    )

    wanted = (
        {"html", "markdown"} if all_formats else set(filter(None, [html and "html", markdown and "markdown"]))
    )
    if not wanted:
        wanted = {"html", "markdown"}

    directory = ensure_dir(output)
    md_text = markdown_output.render(snapshot)
    written = []
    if "markdown" in wanted:
        path = directory / "debug_report.md"
        path.write_text(md_text, encoding="utf-8")
        written.append(path)
    if "html" in wanted:
        path = directory / "debug_report.html"
        html_output.write(snapshot, path, markdown_text=md_text)
        written.append(path)

    for path in written:
        console.print(f"[green]Wrote[/] {path}")


@app.command()
def doctor() -> None:
    """Run environment sanity checks and report debugx's readiness."""
    checks: list[tuple[str, bool, str]] = []

    py_ok = sys.version_info >= (3, 9)
    checks.append(("Python version >= 3.9", py_ok, sys.version.split()[0]))

    try:
        import psutil  # noqa: F401

        checks.append(("psutil installed (richer CPU/memory/process data)", True, "installed"))
    except ImportError:
        checks.append(
            ("psutil installed (richer CPU/memory/process data)", False, "not installed (optional)")
        )

    git_available = shutil.which("git") is not None
    checks.append(("git executable on PATH", git_available, "found" if git_available else "not found"))

    try:
        cwd_writable = ensure_dir(Path.cwd() / ".debugx_write_test")
        (cwd_writable).rmdir()
        checks.append(("current directory is writable", True, "ok"))
    except OSError as exc:
        checks.append(("current directory is writable", False, str(exc)))

    try:
        socket.gethostbyname("example.com")
        checks.append(("DNS resolution works", True, "ok"))
    except OSError:
        checks.append(("DNS resolution works", False, "no resolution (offline is fine)"))

    table = Table(title="debugx doctor", show_header=True, header_style="bold cyan")
    table.add_column("Check")
    table.add_column("Status")
    table.add_column("Detail")

    all_critical_ok = True
    for name, ok, detail in checks:
        status = "[green]PASS[/]" if ok else "[yellow]WARN[/]"
        table.add_row(name, status, detail)
        if not ok and "optional" not in detail and "offline is fine" not in detail:
            all_critical_ok = False

    console.print(table)
    if not all_critical_ok:
        console.print("[yellow]Some checks did not pass, but debugx should still work.[/]")


@app.command(name="plugins")
def list_plugins() -> None:
    """List all discovered debugx plugins."""
    manager = PluginManager()
    plugins = manager.list_plugins()

    if not plugins:
        console.print("[yellow]No plugins registered.[/] Use @debugx.plugin to create one.")
        return

    table = Table(title="debugx plugins", show_header=True, header_style="bold cyan")
    table.add_column("Name")
    table.add_column("Version")
    table.add_column("Priority")
    table.add_column("Timeout (s)")
    table.add_column("Enabled")
    table.add_column("Source")

    for plugin_meta in plugins:
        table.add_row(
            plugin_meta.name,
            plugin_meta.version,
            str(plugin_meta.priority),
            str(plugin_meta.timeout),
            "yes" if plugin_meta.enabled else "no",
            plugin_meta.source,
        )
    console.print(table)


@app.command()
def version() -> None:
    """Print the debugx version."""
    console.print(f"debugx {__version__} (Python {sys.version.split()[0]})")


@app.command()
def system() -> None:
    """Print a quick summary of the current system, without writing any files."""
    from debugx.collectors.cpu import CPUCollector
    from debugx.collectors.memory import MemoryCollector
    from debugx.collectors.operating_system import OperatingSystemCollector
    from debugx.collectors.python_info import PythonInfoCollector
    from debugx.config import CaptureConfig

    config = CaptureConfig()
    os_info = OperatingSystemCollector(config).collect()
    py_info = PythonInfoCollector(config).collect()
    cpu_info = CPUCollector(config).collect()
    mem_info = MemoryCollector(config).collect()

    table = Table(title="debugx system summary", show_header=True, header_style="bold cyan")
    table.add_column("Key")
    table.add_column("Value")
    rows = {
        "Hostname": os_info.get("hostname"),
        "Platform": os_info.get("platform"),
        "Architecture": os_info.get("architecture"),
        "Python": py_info.get("version"),
        "Executable": py_info.get("executable"),
        "Virtual env active": py_info.get("virtual_environment", {}).get("active"),
        "Logical cores": cpu_info.get("logical_cores"),
        "CPU usage %": cpu_info.get("usage_percent"),
        "Memory used %": mem_info.get("system_used_percent"),
    }
    for key, value in rows.items():
        table.add_row(key, str(value))
    console.print(table)


if __name__ == "__main__":  # pragma: no cover
    app()
