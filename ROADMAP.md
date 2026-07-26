# Roadmap

This roadmap is directional, not a commitment with dates. Priorities shift based on user feedback and
security considerations always come first.

## Near term (0.2.x)

- YAML output format for tooling that prefers it over JSON.
- `debugx capture --watch`: re-capture on file change, useful while debugging a flaky local issue.
- Richer HTML diffing: compare two `debug_report.json` snapshots and highlight what changed.
- Optional structured-logging integration (read from `structlog`/`loguru` buffers, not just files).

## Mid term (0.3.x+)

- First-class framework middleware: automatic exception capture for FastAPI/Flask/Django (see
  `examples/`) as installable, opt-in middleware rather than snippets to copy.
- Plugin marketplace-style discovery: `debugx plugins search` against a community index (still fully
  optional and never required for offline use).
- Windows-specific collectors (WMI-based CPU/memory detail) to reduce reliance on `psutil` there.

## Always in scope

- Never uploading data, ever.
- Keeping the dependency footprint minimal (`typer`, `rich`, and stdlib only; `psutil` remains optional).
- Sub-2-second capture time as the collector count grows.
- 95%+ test coverage on every release.

Have a request? Open an issue -- see [CONTRIBUTING.md](CONTRIBUTING.md).
