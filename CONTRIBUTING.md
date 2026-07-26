# Contributing to debugx

Thanks for considering a contribution. debugx aims to stay dependency-light, fully offline, and safe by
default -- please keep that in mind for any change.

## Getting set up

```bash
git clone https://github.com/debugx/debugx.git
cd debugx
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
```

## Running checks locally

```bash
pytest                     # tests + coverage report
ruff check debugx tests    # lint
black --check debugx tests # formatting
mypy debugx                # type checking
```

All four run in CI on every pull request; please make sure they pass locally first.

## Adding a collector

1. Create `debugx/collectors/your_thing.py` with a class subclassing `debugx.core.collector.Collector`.
2. Give it a unique `name` and implement `collect() -> dict`. Never let it raise for expected failure modes
   (missing binaries, permission errors, offline networks) -- catch and represent those as `None`/empty
   values within the returned dict; unexpected exceptions are still caught by `CollectorRunner`, but a
   collector that always raises isn't useful.
3. Register it in `debugx/collectors/__init__.py`'s `ALL_COLLECTORS` tuple.
4. If it should be individually toggleable, add an `include_<name>` field to `CaptureConfig` in
   `debugx/config.py` and document it in the README/API reference.
5. Add tests in `tests/test_collectors.py` -- at minimum, that `collect()` never raises, plus any
   collector-specific behaviour.

## Adding an output format

Add `debugx/outputs/your_format.py` exposing `render(snapshot) -> str` and `write(snapshot, path) -> Path`,
following the pattern in `outputs/markdown.py`. Wire it into `debugx/core/reporter.py` and
`debugx/utils/validators.py`'s format list.

## Security-sensitive changes

Anything touching `debugx/utils/masking.py`, network access, or subprocess invocation gets extra scrutiny --
please explain in the PR description exactly what data could be exposed and why the change is safe. See
[SECURITY.md](SECURITY.md).

## Commit and PR conventions

- Keep PRs focused; unrelated cleanup belongs in a separate PR.
- Write commit messages that explain *why*, not just *what*.
- Add or update tests for any behavioural change.
- Update the [CHANGELOG](CHANGELOG.md) under "Unreleased".

## Code of conduct

Participation in this project is governed by our [Code of Conduct](CODE_OF_CONDUCT.md).
