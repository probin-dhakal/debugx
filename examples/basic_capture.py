"""The simplest possible debugx usage.

Run with:
    python examples/basic_capture.py

Writes debug_report.html, debug_report.json, and debug_report.md to the
current directory.
"""

from debugx import capture

if __name__ == "__main__":
    result = capture()
    print(f"Wrote {len(result.files)} report(s):")
    for fmt, path in result.files.items():
        print(f"  {fmt}: {path}")
    print(f"Python: {result.snapshot.summary['python_version']}")
    print(f"Collectors run: {result.snapshot.summary['collectors_run']}")
