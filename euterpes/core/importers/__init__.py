"""Bringing music in from other formats: MusicXML, MIDI and LilyPond inside TeX.

Every importer builds the program's own score model, and :func:`write_score` turns any score
into LilyPond text, which then becomes the document like any score typed by hand. Recognition
of scanned pages goes through an external engine that writes MusicXML (see
``euterpes.adapters.omr``), so it ends up here too.
"""

from euterpes.core.importers.midi import read_midi
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.tex import lilypond_fragments
from euterpes.core.importers.writing import write_score

__all__ = ["lilypond_fragments", "read_midi", "read_musicxml", "write_score"]
