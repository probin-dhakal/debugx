"""Generating only the HTML dashboard.

Run with:
    python examples/html_generation.py

Useful when you just want the interactive, human-friendly report (with
search, dark mode, and collapsible sections) without the other formats.
"""

from debugx import capture

if __name__ == "__main__":
    result = capture(output=["html"], output_directory="./html_report", compress=False)
    print(f"Open this in a browser: {result.files['html'].resolve()}")
