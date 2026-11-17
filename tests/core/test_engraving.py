"""Tests for the live engraver."""

from __future__ import annotations

from fractions import Fraction

import pytest

from euterpes.core.engraving import DisplayList, Glyph, Line, engraver
from euterpes.core.model import Clef, Event, EventKind, Pitch, Score
from tests.builders import melody, simple_score


class TestGlyph:
    """Glyph representation."""

    def test_glyph_creation(self) -> None:
        """Create a glyph."""
        g = Glyph(x=10.0, y=20.0, codepoint="🎵")
        assert g.x == 10.0
        assert g.y == 20.0
        assert g.codepoint == "🎵"
        assert g.scale == 1.0

    def test_glyph_with_scale(self) -> None:
        """Glyph with custom scale."""
        g = Glyph(x=0, y=0, codepoint="♪", scale=1.5)
        assert g.scale == 1.5


class TestDisplayList:
    """Display list structure."""

    def test_empty_display_list(self) -> None:
        """Create an empty display list."""
        dl = DisplayList(
            glyphs=[],
            lines=[],
            width=1000,
            height=600,
            note_positions={},
        )
        assert dl.glyphs == []
        assert dl.lines == []
        assert dl.width == 1000
        assert dl.height == 600


class TestEngraver:
    """Engraving a score to a display list."""

    def test_engrave_empty_score(self) -> None:
        """Engrave an empty score."""
        score = Score()
        dl = engraver(score)
        assert isinstance(dl, DisplayList)
        assert dl.width == 1000
        assert dl.height == 600

    def test_engrave_simple_score(self) -> None:
        """Engrave a score with one note."""
        score = melody("C4:1/4")
        dl = engraver(score)
        assert isinstance(dl, DisplayList)
        # Phase 1: should have glyphs for the note
        # For now, just verify it returns a valid display list

    def test_engrave_with_custom_size(self) -> None:
        """Engrave with custom width and height."""
        score = melody("C4:1/4 D4:1/4")
        dl = engraver(score, width=800, height=400)
        assert dl.width == 800
        assert dl.height == 400

    def test_display_list_invariants(self) -> None:
        """Layout invariants for display list."""
        score = melody("C4:1/4 D4:1/4 E4:1/4")
        dl = engraver(score)
        # Invariant: width and height are positive
        assert dl.width > 0
        assert dl.height > 0
        # Invariant: note positions are non-negative
        for x in dl.note_positions.values():
            assert x >= 0
