# ADR 2: The layers

Status: accepted (2026-11-16)

## Context

Sound cards, MIDI ports and external programs must not appear inside the domain logic, and
the tests must run without hardware. Android and iOS need a second front end over the same
use cases.

## Decision

Five layers, checked by a test that reads every import statement
(`tests/test_architecture.py`):

- `core/`: the domain, pure Python, standard library only.
- `dsp/`: signal processing; numpy and `core` only.
- `adapters/`: hardware and external programs; their own third-party library plus `core`
  and `dsp`; never Qt.
- `services/`: use cases; `core` only; adapters arrive as constructor arguments.
- `ui/`: Qt widgets; may import anything; nothing imports it except `app.py`, the
  composition root.

Every outside dependency is a small `Protocol` in `core/ports.py`, added together with its
first user.

## Consequences

- Unit tests replace hardware with fakes; contract tests keep the fakes honest.
- A phone port rewrites `adapters/` and `ui/` and keeps `core/` and `services/`.
- The architecture test fails the build on a forbidden import, so the rule survives time
  pressure.
