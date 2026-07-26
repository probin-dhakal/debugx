"""Capturing a snapshot at the moment an exception occurs.

Run with:
    python examples/exception_capture.py

This is the pattern to use inside an `except` block, or in a global
exception hook, to get a full environment snapshot alongside the
traceback that caused it.
"""

from debugx import capture


def divide(a: float, b: float) -> float:
    return a / b


if __name__ == "__main__":
    try:
        divide(1, 0)
    except ZeroDivisionError as exc:
        # Pass the exception explicitly so debugx captures it even if this
        # code re-raises or the exception is later swallowed.
        result = capture(exception=exc, output=["html", "json"], output_directory="./crash_reports")
        print(f"Crash report written to: {result.files}")
        raise
