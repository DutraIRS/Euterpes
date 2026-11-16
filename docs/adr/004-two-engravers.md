# ADR 4: Two engravers

Status: accepted (2026-11-16)

## Context

The interactive score must appear instantly, work without external programs, run on phones
and support constant-speed layout and practice marks. LilyPond starts a new process per
change, is 127 MB and does not run on the platforms the mobile milestones target.

## Decision

Two engravers. A built-in live engraver (`core/engraving/`, pure Python) turns the score
into a display list that `ui/score_view.py` paints with the Bravura font. LilyPond, run as
an external program (`adapters/lilypond.py`), produces the print-quality PDF and an engraved
preview.

## Consequences

- The first note appears with no download and no installation.
- The live view follows typing and playing in real time.
- Full control of geometry makes constant-speed layout and practice marks possible.
- The live engraver is the largest single module, so its scope is deliberately small and
  grows piece by piece; LilyPond stays the reference for anything on paper.
