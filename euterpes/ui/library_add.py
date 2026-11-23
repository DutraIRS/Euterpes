"""Turning an imported file into a library piece: a metadata guess, then the files it needs.

A piece added this way is rendered the same way the bundled seed pieces are: the engraved PDF by
the program's own engraver, the MIDI from the performance, and the audio by the built-in
synthesiser. Nothing here touches the score open in the editor.
"""

from __future__ import annotations

from pathlib import Path

from euterpes.core.library import LibraryPiece, slug_for
from euterpes.core.lilypond import parse
from euterpes.core.midifile import write_midi
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline
from euterpes.dsp.offline import render_score, write_wav
from euterpes.services.library import Library
from euterpes.ui import soundfonts
from euterpes.ui.exporting import export_pdf


def guess_piece(text: str, fallback_title: str) -> LibraryPiece:
    """A first guess at a piece's title and composer, from its LilyPond header if it has one.

    The header is often empty for MIDI and scanned imports; the caller offers this guess for
    the user to correct rather than trusting it outright.
    """
    score = parse(text).score
    title = score.title or fallback_title
    composer = score.header_field("composer")
    return LibraryPiece(slug=slug_for(composer or "unknown", title), title=title, composer=composer)


def unique_slug(library: Library, slug: str) -> str:
    """``slug``, or a numbered variant if the library already has a piece of that slug."""
    if not library.has_piece(slug):
        return slug
    number = 2
    while library.has_piece(f"{slug}-{number}"):
        number += 1
    return f"{slug}-{number}"


def render_piece_files(
    piece: LibraryPiece, text: str, music_font: str, scratch: Path
) -> dict[str, Path]:
    """Write every format of a piece into ``scratch``, from its LilyPond text. Returns the paths.

    Raises:
        OSError: If a file cannot be written.
    """
    score = parse(text).score
    ly_path = scratch / f"{piece.slug}.ly"
    ly_path.write_text(text, encoding="utf-8")
    pdf_path = scratch / f"{piece.slug}.pdf"
    export_pdf(pdf_path, score, music_font)
    notes = performance(score, Timeline(score))
    mid_path = scratch / f"{piece.slug}.mid"
    with mid_path.open("wb") as target:
        write_midi(notes, target, score=score)
    wav_path = scratch / f"{piece.slug}.wav"
    write_wav(wav_path, render_score(score, synth_factory=soundfonts.render_factory()))
    return {"ly": ly_path, "pdf": pdf_path, "mid": mid_path, "wav": wav_path}
