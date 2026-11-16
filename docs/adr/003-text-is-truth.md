# ADR 3: The text is the truth

Status: accepted (2026-11-16)

## Context

A score must be editable both as LilyPond text and through a graphical interface, with one
undo history. LilyPond is a programming language with embedded Scheme; no model the program
holds can cover all of it.

## Decision

A score is a plain `.ly` file and nothing else is stored. The program parses a documented
subset of LilyPond into a score model and leaves everything outside the subset untouched.
Every graphical editing action is a pure function
`(Document, Selection, Command) -> list[TextEdit]` that edits the text precisely; the editor
applies the edits as one undo step and the text is parsed again.

## Consequences

- The text view and the score view are two views of one text and cannot disagree.
- Comments, layout tweaks and Scheme survive every graphical edit by construction.
- The parser must be tolerant: unknown input becomes a diagnostic, never a failure.
- Each graphical edit must be exact. In `\relative` mode an edit also rewrites the octave
  marks of the following note; a removed duration writes the inherited duration on the next
  note first. Property tests check that untouched notes keep pitch and length.
