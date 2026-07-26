# Plugin development

debugx plugins are the extension point for anything specific to *your* application that the built-in
collectors can't know about -- most commonly, health checks: "is my database reachable?", "is the message
queue backed up?", "what feature flags are active?".

## The contract

A plugin is any zero-argument callable that returns a JSON-serialisable `dict`. That's it. No base class to
subclass, no interface to implement.

```python
from debugx import plugin

@plugin(name="database", priority=10, timeout=2.0)
def check_database() -> dict:
    return {"status": "healthy", "latency_ms": 4.2}
```

Once imported (decorators register at import time), it runs automatically on every `capture()` call and its
result appears under `plugins` in every output format.

## Decorator options

| Argument | Default | Meaning |
| --- | --- | --- |
| `name` | function name | Identifier shown in reports and `debugx plugins` |
| `version` | `"0.1.0"` | Free-form version string, useful when a plugin evolves |
| `priority` | `100` | Lower numbers are listed first; does not affect execution order (plugins run concurrently) |
| `timeout` | `5.0` | Seconds before the plugin is abandoned and reported as timed out |
| `enabled` | `True` | Set `False` to register a plugin without running it by default |
| `description` | first line of docstring | Shown by `debugx plugins` |

## Failure isolation

If your plugin raises, debugx catches it and records the error -- it never crashes `capture()`:

```python
@plugin(name="flaky")
def flaky() -> dict:
    raise RuntimeError("the query timed out")
```

```json
{"name": "flaky", "success": false, "error": "the query timed out", "timed_out": false}
```

If your plugin takes longer than its `timeout`, it's recorded the same way with `"timed_out": true`. Since
plugins run in a thread, make sure any blocking I/O inside your plugin (HTTP calls, DB queries) has its own
timeout too -- debugx stops *waiting* for you at the timeout, but can't forcibly kill a stuck thread (see
[Architecture](architecture.md) for why).

## Returning rich data

Anything JSON-serialisable works: nested dicts, lists, numbers, booleans. debugx's secret masking does
**not** automatically apply to plugin output (it doesn't know which fields are sensitive), so mask your own
secrets before returning them:

```python
from debugx.utils.masking import mask_object

@plugin(name="config_snapshot")
def config_snapshot() -> dict:
    return mask_object({"database_url": get_database_url(), "debug_mode": False})
```

## Third-party plugins via entry points

A separate, installable package can ship a plugin without importing anything from debugx at import time,
using a standard Python entry point:

```toml
# my_package's pyproject.toml
[project.entry-points."debugx.plugins"]
db_health = "my_package.health:check_database"
```

```python
# my_package/health.py
def check_database() -> dict:
    """One-line description shown by `debugx plugins`."""
    return {"status": "healthy"}
```

debugx discovers these automatically at capture time via `importlib.metadata.entry_points`. A broken
third-party plugin (import error, wrong return type) is skipped with a warning, never a crash.

## Inspecting registered plugins

```bash
debugx plugins
```

```python
from debugx.core.plugin_manager import PluginManager

for meta in PluginManager().list_plugins():
    print(meta.name, meta.version, meta.priority, meta.enabled)
```

## Testing your plugin

Since a plugin is just a function, test it directly:

```python
def test_check_database_reports_healthy():
    assert check_database() == {"status": "healthy", "latency_ms": pytest.approx(4.2, abs=50)}
```
