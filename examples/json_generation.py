"""Generating only the machine-readable JSON report and reading it back.

Run with:
    python examples/json_generation.py

Useful for feeding a snapshot into other tooling (a bug tracker, a CI
artifact, an internal dashboard) without depending on debugx at all --
the JSON schema is versioned via `schema_version`.
"""

import json

from debugx import capture

if __name__ == "__main__":
    result = capture(output=["json"], output_directory="./json_report")

    with open(result.files["json"]) as fh:
        data = json.load(fh)

    print("Schema version:", data["schema_version"])
    print("Summary:", json.dumps(data["summary"], indent=2))
