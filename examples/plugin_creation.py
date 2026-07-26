"""Writing and registering a custom debugx plugin.

Run with:
    python examples/plugin_creation.py

Plugins are just zero-argument callables returning a dict, decorated with
`@plugin`. Register as many as you like before calling capture() -- they
all run automatically, concurrently, and in isolation from each other.
"""

import random
import time

from debugx import capture, plugin


@plugin(name="database", priority=10, timeout=2.0)
def check_database() -> dict:
    """Simulates checking database connectivity."""
    start = time.perf_counter()
    time.sleep(0.05)  # simulate a quick health-check query
    return {"status": "healthy", "latency_ms": round((time.perf_counter() - start) * 1000, 2)}


@plugin(name="feature_flags", priority=20)
def feature_flags() -> dict:
    """Reports which feature flags are currently active."""
    return {"new_checkout_flow": True, "beta_dashboard": random.choice([True, False])}


@plugin(name="always_fails", priority=99, timeout=1.0)
def always_fails() -> dict:
    """Demonstrates that a broken plugin never crashes capture()."""
    raise RuntimeError("simulated plugin failure -- this is expected in the example")


if __name__ == "__main__":
    result = capture(output=["json"], output_directory="./plugin_example_reports")
    for plugin_result in result.snapshot.plugins:
        status = "ok" if plugin_result["success"] else f"FAILED ({plugin_result.get('error')})"
        print(f"{plugin_result['name']}: {status}")
