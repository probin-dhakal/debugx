# CLI usage examples

```bash
# Write html + json + markdown to the current directory (the default)
debugx capture

# Only HTML, into a specific directory
debugx capture --html -o ./reports

# Everything, bundled into a zip too
debugx capture --all --compress -o ./reports

# Skip slower/less relevant collectors for a quick capture
debugx capture --no-network --no-processes --no-logs

# Verbose logging while capturing (useful when debugging debugx itself)
debugx capture --verbose

# Load defaults from a config file, still overridable by flags
debugx capture --config debugx.toml --html

# Re-render HTML/Markdown from a previously saved JSON snapshot
debugx report debug_report.json --html --markdown -o ./rendered

# Environment sanity check
debugx doctor

# See what plugins are registered/discovered
debugx plugins

# Quick system summary without writing any files
debugx system

debugx version
```

## Example `debugx.toml`

```toml
output = ["html", "json"]
output_directory = "./reports"
mask_secrets = true
include_processes = false
include_ports = false
compress = true
```

This can also live under a `[tool.debugx]` table inside your project's existing `pyproject.toml`.
