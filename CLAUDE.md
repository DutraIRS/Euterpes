# CLAUDE.md

Commands and rules for working on Euterpes with an AI coding agent.

## Commands

```
.venv/Scripts/python -m pytest                      # all tests (Windows; .venv/bin/ elsewhere)
.venv/Scripts/python -m pytest -m "not lilypond"    # skip tests that need LilyPond installed
.venv/Scripts/python -m pytest -m hardware          # only tests that need real devices
.venv/Scripts/python -m ruff check .                # lint (docstrings, complexity cap 10)
.venv/Scripts/python -m ruff format .               # format
.venv/Scripts/python -m mypy                        # strict, over core/ and services/
.venv/Scripts/python -m euterpes                    # run the app
```

## Hard rules

1. **Layering.** `core` = standard library only. `dsp` = numpy + core. `adapters` = their
   third-party library + core + dsp, never Qt. `services` = core only. Nothing imports `ui`
   except `app.py`. `tests/test_architecture.py` enforces all of this — run it after adding
   any import.
2. **The text is the truth.** A score is a `.ly` file. GUI edits are pure functions that
   return text edits; never mutate a score model and write it back.
3. **Exact time.** Written positions and lengths are `Fraction`s of a whole note. Convert to
   float seconds only at the edge.
4. **Ports, not hardware.** Every outside dependency is a `Protocol` in `core/ports.py`;
   tests use fakes. Add a port together with its first user.
5. **Style.** Google-style docstring on every public thing (ruff D), max complexity 10,
   line length 100, British spelling in interface text, concise docstrings, no defensive
   padding.
6. **Do not commit or push** unless asked. Do not install anything outside `.venv`. Do not
   run downloaded programs.

## Conventions

- Frozen `slots` dataclasses in the model. Immutable by default.
- Tests mirror the package: `tests/core/test_model.py` for `core/model.py`.
- Shared score builders live in `tests/builders.py` (`melody("C4:1/4 D4:1/2")`,
  `simple_score(...)`); do not hand-build scores elsewhere.
- Names and URLs live only in `euterpes/__init__.py`.
- `PLAN.md` is the authoritative plan; decision records in `docs/adr/` explain why.
- Milestones in PLAN.md section 7. When you finish a milestone item, add a CHANGELOG entry.
