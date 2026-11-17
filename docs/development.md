# Development

## Set up

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

(On Linux and macOS: `.venv/bin/pip`.)

Python 3.12 or later. Everything installs inside `.venv`; nothing goes into the system
Python.

## Run

```
.venv\Scripts\python -m euterpes
```

## The checks

Run all of these before every commit; CI runs exactly the same set.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest: unit, property (Hypothesis), golden, architecture and contract tests, with branch
  coverage (gate: 85% overall, 90% in `core`).
- ruff: linting with docstring rules and a complexity cap of 10 per function.
- mypy: strict, over `euterpes/core` and `euterpes/services`.

Marks: `lilypond` tests run only where LilyPond is installed; `hardware` tests need a real
device and run only when selected with `-m hardware`.

The documentation source lives in `docs/` and the static Rational Web site is generated from those Markdown pages. Regenerate it with `.venv\Scripts\python -m tools.build_site`; commit the resulting `website/` tree with documentation or site changes. Do not edit generated HTML by hand. The Pages workflow deploys `website/` after rebuilding it. Contributions should keep claims limited to features verified in code and tests; the project plan is not a feature list.
## Layout

See [architecture.md](architecture.md). The one rule that catches new contributors: `core/`
is standard library only, and each layer may import only what
`tests/test_architecture.py` allows.

## A module walkthrough

Adding a feature usually touches, in order:

1. `core/` — the domain logic, with its unit and property tests.
2. `services/` — the use case that composes it, with fakes in the tests.
3. `adapters/` — the real hardware or external program, with contract tests against the
   fake.
4. `ui/` — the widgets, tested offscreen.
5. `docs/` and `CHANGELOG.md`.

## Building the Windows packages

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Produces the PyInstaller folder, the portable zip, the Inno Setup installer and the MSIX
package, each checked by the packaged program's `--self-test`.
