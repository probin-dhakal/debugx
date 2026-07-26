# Architecture

debugx is built around a small number of composable pieces, each with one job. This document explains how
they fit together and why.

```
capture(**kwargs)
      |
      v
CaptureConfig  ---------------------------+
      |                                   |
      v                                   v
 collectors/*.py  (Strategy)        plugins (@plugin / entry points)
      |                                   |
      v                                   v
CollectorRunner (isolation)        PluginManager (isolation + timeout)
      |                                   |
      +-----------------+-----------------+
                        v
              SnapshotFormatter
                        |
                        v
                    Snapshot
                        |
                        v
                    Reporter
                    /    |    \
                html   json  markdown
```

## Design principles

- **Strategy pattern for collectors.** Every collector implements the same `Collector.collect() -> dict`
  contract (`debugx/core/collector.py`). Adding a new data source never touches the engine -- it's a new
  file in `debugx/collectors/` registered in `debugx/collectors/__init__.py`.
- **Total isolation.** `CollectorRunner.run()` and `PluginManager` catch every exception a collector or
  plugin can raise and convert it into a recorded error, never letting it propagate to the caller's
  program. This is *the* non-negotiable guarantee of the library: calling `capture()` must never be able to
  crash the host application.
- **Concurrency, bounded.** Collectors are I/O- and syscall-heavy (subprocess calls, filesystem reads,
  socket connects) rather than CPU-bound, so they run in a `ThreadPoolExecutor` -- this is why a full
  snapshot with 20 collectors typically finishes in well under 100ms rather than the sum of each
  collector's latency. Plugins get the same treatment, with an additional per-plugin timeout enforced via
  `Future.result(timeout=...)`.
- **One config object, not a pile of kwargs.** `CaptureConfig` (`debugx/config.py`) is built once at the top
  of `capture()` and threaded through everything downstream. This is what makes `--config debugx.toml` on
  the CLI and `capture(**kwargs)` in code two thin adapters over the same code path
  (`core.capture.capture_with_config`), rather than two divergent implementations.
- **One schema, three renderers.** `Snapshot` (`debugx/core/snapshot.py`) is the single source of truth.
  `outputs/json.py` is a direct serialisation of it; `outputs/markdown.py` and `outputs/html.py` both read
  the exact same structure. There is no separate "HTML data model" to keep in sync.
- **Masking happens at the collector, not the renderer.** `EnvironmentCollector` and `LogsCollector` mask
  secrets as they collect, using `debugx.utils.masking`. This means an output renderer can never
  accidentally skip masking -- there's only one place secrets ever get read from disk/environment, and it's
  already safe by the time it reaches a `Snapshot`.
- **The Reporter is the only thing that touches disk for output.** Collectors are read-only. Writing files,
  creating directories, and zipping reports is centralised in `debugx/core/reporter.py`, making it the one
  auditable place file I/O happens.

## Module map

| Module | Responsibility |
| --- | --- |
| `debugx/config.py` | `CaptureConfig`: validated, immutable capture options |
| `debugx/core/collector.py` | `Collector` base class, `CollectorRunner` (isolation + timing) |
| `debugx/core/plugin_manager.py` | Runs `@plugin`-registered and entry-point plugins with timeouts |
| `debugx/core/snapshot.py` | The `Snapshot` data model, the schema every output format shares |
| `debugx/core/formatter.py` | Turns raw collector/plugin results into a `Snapshot` + summary cards |
| `debugx/core/reporter.py` | Writes HTML/JSON/Markdown (and optionally a zip) to disk |
| `debugx/core/capture.py` | Orchestrates the whole pipeline; the `capture()` you import |
| `debugx/collectors/*.py` | One file per data source (git, docker, network, ...) |
| `debugx/outputs/*.py` | One renderer per output format |
| `debugx/plugins/*.py` | The `@plugin` decorator, registry, and entry-point loader |
| `debugx/utils/*.py` | Masking, filesystem, terminal, validation helpers -- no debugx-specific logic |
| `debugx/cli.py` | Typer CLI wrapping the same `capture_with_config` engine |

## Why threads, not asyncio?

Collectors call blocking APIs that have no async equivalents in the standard library (`subprocess.run`,
`socket.create_connection`, `Path.read_text`, `psutil`). A thread pool gets the same "run these 20 things
concurrently" benefit without requiring every collector, and every third-party plugin, to be written as
async code. Given debugx's <2s budget and I/O-bound workload, threads are simpler and just as fast.

## Why can plugin timeouts not force-kill a hung plugin?

CPython cannot forcibly terminate a thread. `PluginManager` stops *waiting* for a plugin once its timeout
elapses and reports a timeout result immediately, but if a plugin is truly stuck (e.g. a blocking call with
no timeout of its own), its thread is abandoned in the background rather than blocking `capture()`. This is
a well-known, accepted limitation of any thread-based timeout mechanism in Python -- write plugins that
respect their own timeouts internally (e.g. pass a timeout to your database client) for a clean abort.
