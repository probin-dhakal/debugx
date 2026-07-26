"""Generating only the Markdown report, ready to paste into a GitHub issue.

Run with:
    python examples/markdown_generation.py
"""

from debugx import capture

if __name__ == "__main__":
    result = capture(output=["markdown"], output_directory="./markdown_report")
    text = result.files["markdown"].read_text()
    print(text[:500] + "\n...\n")
    print(f"Full report at: {result.files['markdown'].resolve()}")
