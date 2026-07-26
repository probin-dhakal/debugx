# API reference

## `debugx.capture(**kwargs) -> CaptureResult`

The primary entry point. Runs every enabled collector and plugin, builds a `Snapshot`, writes the requested
report files, and returns a `CaptureResult`.

```python
from debugx import capture

result = capture()
```

### Parameters

All parameters are optional keyword arguments; unrecognised keys are stored on `CaptureConfig.extra` instead
of raising, so plugins can define their own capture-time options.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `output` | `list[str] \| str` | `["html", "json", "markdown"]` | Which formats to write. Accepts `"md"` as an alias for `"markdown"`. |
| `output_directory` | `str` | `"."` | Directory reports are written into (created if missing). |
| `compress` | `bool` | `False` | Also bundle the written reports into `debug_report.zip`. |
| `verbose` | `bool` | `False` | Emit debugx's own debug-level logs to stderr during capture. |
| `include_packages` | `bool` | `True` | Installed package names/versions. |
| `include_git` | `bool` | `True` | Git branch, commit, status. |
| `include_network` | `bool` | `True` | Hostname, local IP, DNS status, internet reachability. |
| `include_processes` | `bool` | `True` | Running processes (via `psutil` if installed). |
| `include_ports` | `bool` | `True` | Locally listening ports. |
| `include_logs` | `bool` | `True` | Tail of recently modified log files. |
| `include_runtime` | `bool` | `True` | PID, uptime, GC stats, warnings filters. |
| `include_docker` | `bool` | `True` | Docker container detection. |
| `include_kubernetes` | `bool` | `True` | Kubernetes namespace/pod/node detection. |
| `include_project` | `bool` | `True` | `pyproject.toml`/Poetry/uv detection, project structure. |
| `include_environment` | `bool` | `True` | Environment variables (masked). |
| `include_stacktrace` | `bool` | `True` | Current call stack and active exception, if any. |
| `include_performance` | `bool` | `True` | Per-collector/plugin timing summary. |
| `include_threads` | `bool` | `True` | Active Python threads. |
| `mask_secrets` | `bool` | `True` | Replace detected secrets with `********` everywhere. |
| `exception` | `BaseException \| None` | `None` | Capture a specific exception instead of (or in addition to) an active one. |
| `plugins_enabled` | `bool` | `True` | Run registered `@plugin` functions and entry-point plugins. |

### Returns

`CaptureResult`:

- `snapshot: Snapshot` -- the structured data (see below), useful for asserting on results in tests or code.
- `files: dict[str, Path]` -- paths written, keyed by format (`"html"`, `"json"`, `"markdown"`, and `"zip"`
  if `compress=True`).

## `debugx.CaptureConfig`

The validated, immutable configuration object built from `capture(**kwargs)`. Useful when you want to build
a config once and reuse it, or load one from a file:

```python
from debugx import CaptureConfig
from debugx.core.capture import capture_with_config

config = CaptureConfig.from_file("debugx.toml")
result = capture_with_config(config)
```

- `CaptureConfig.from_kwargs(**kwargs) -> CaptureConfig`
- `CaptureConfig.from_file(path) -> CaptureConfig` -- loads TOML (including a `[tool.debugx]` table in
  `pyproject.toml`) or JSON.
- `config.merged_with(**overrides) -> CaptureConfig` -- returns a new config with only non-`None` overrides
  applied.

## `debugx.Snapshot`

```python
result.snapshot.summary            # dict of headline facts (python_version, git_branch, ...)
result.snapshot.collectors         # {"git": {"success": True, "data": {...}, "execution_time": 0.01}, ...}
result.snapshot.plugins            # [{"name": "database", "success": True, "data": {...}}, ...]
result.snapshot.performance        # per-collector/plugin timing, if include_performance=True
result.snapshot.to_dict()          # the exact structure written to debug_report.json
```

## `debugx.plugin`

See [Plugin development](plugin-development.md).

## Exceptions

All exceptions raised intentionally by debugx's lower-level building blocks inherit from
`debugx.exceptions.DebugXError`. `capture()` itself does not raise these for collector/plugin failures --
those are recorded in the snapshot instead -- but configuration and output errors (e.g. an invalid
`output_directory`) do raise:

- `ConfigError` -- invalid or unreadable config file.
- `ValidationError` -- invalid `capture()` argument (e.g. unsupported output format).
- `OutputError` -- a report file could not be written.
- `CollectorError`, `PluginError`, `PluginTimeoutError` -- used internally; not raised out of `capture()`.

## CLI

See `debugx --help` and `debugx <command> --help`, or the [README](../README.md#cli) for a quick reference.
