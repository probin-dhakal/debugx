# Changelog

All notable changes to this project are documented in this file. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-07-26

### Added

- Initial release of debugx.
- `capture()` API with 20 concurrent, fully isolated collectors: Python runtime, packages, OS, CPU, memory,
  disk, process runtime/GC, threads, loaded modules, environment (masked), git, Docker, Kubernetes, network,
  ports, processes, project structure, logs, call stack, and active exception.
- HTML, Markdown, and JSON output renderers, all generated from a single versioned `Snapshot` schema.
- Secret detection and masking across dicts, lists, dataclasses, and arbitrary objects.
- Plugin system: `@plugin` decorator, priority/timeout/enable-disable, and third-party discovery via
  `debugx.plugins` entry points.
- Typer-based CLI: `capture`, `report`, `doctor`, `plugins`, `system`, `version`.
- Full test suite (pytest, >95% coverage) and documentation set.

[Unreleased]: https://github.com/debugx/debugx/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/debugx/debugx/releases/tag/v0.1.0
