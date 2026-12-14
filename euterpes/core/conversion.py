"""What a score loses in each format it can be exported to.

LilyPond's own text keeps everything. Every other format keeps part of it: MusicXML the notation
but not the words set under the music, MIDI the notes and the sound but not slurs or clefs, a
picture what is drawn but no pitches until it is read again, a recording nothing but the sound.
:func:`losses` names, for one score and one format, what that score has and the format cannot
hold, so the user is told before exporting. (A file Euterpes exports also carries a copy of the
score, :mod:`euterpes.core.carrier`, so Euterpes itself gets everything back from it.)

The labels are marked for translation and translated where they are shown.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from euterpes.core.model import Barline, Clef, GroupKind, Score
from euterpes.core.text import N_

PICTURES = frozenset({"pdf", "png", "jpg", "svg"})
"""Formats that hold the music as it is drawn."""

RECORDINGS = frozenset({"wav", "mp3", "flac", "ogg"})
"""Formats that hold only the sound."""


@dataclass(frozen=True, slots=True)
class Feature:
    """Something a score may have that some formats cannot hold.

    Attributes:
        key: Its name in :data:`KEEPS`.
        label: What it is called when it would be lost, marked for translation.
        found: Whether a score has it.
    """

    key: str
    label: str
    found: Callable[[Score], bool]


def _any_event(test: Callable[..., bool]) -> Callable[[Score], bool]:
    return lambda score: any(test(event) for event in score.events())


FEATURES: tuple[Feature, ...] = (
    Feature("text", N_("the text as you wrote it, with its comments"), lambda score: True),
    Feature(
        "paragraphs", N_("the words set under the music"), lambda score: bool(score.paragraphs)
    ),
    Feature(
        "pictures",
        N_("the pictures in the titles"),
        lambda score: any(name.startswith("image:") for name, _value in score.header),
    ),
    Feature(
        "credits",
        N_("the subtitle, composer and the other header fields"),
        lambda score: any(name != "title" and value for name, value in score.header),
    ),
    Feature("lyrics", N_("the lyrics"), _any_event(lambda event: bool(event.lyrics))),
    Feature(
        "slurs",
        N_("the slurs"),
        _any_event(lambda event: bool(event.slur_starts or event.phrase_starts)),
    ),
    Feature(
        "dynamics",
        N_("the dynamics and hairpins"),
        _any_event(lambda event: bool(event.dynamic or event.hairpin_start)),
    ),
    Feature(
        "articulations",
        N_("the articulations (staccato, accents)"),
        _any_event(lambda event: bool(event.articulations)),
    ),
    Feature("words", N_("the words written at notes"), _any_event(lambda e: bool(e.texts))),
    Feature("pedal", N_("the pedal marks"), _any_event(lambda event: bool(event.pedal))),
    Feature(
        "tuplets",
        N_("triplets and other tuplets"),
        _any_event(lambda event: bool(event.tuplets)),
    ),
    Feature("grace", N_("the grace notes"), _any_event(lambda event: event.grace)),
    Feature(
        "spelling",
        N_("how the notes are spelled (G sharp or A flat)"),
        _any_event(lambda event: any(note.pitch.alter for note in event.notes)),
    ),
    Feature(
        "clefs",
        N_("the clefs"),
        lambda score: any(
            len(staff.clefs) > 1 or staff.clefs[0].clef is not Clef.TREBLE for staff in score.staves
        ),
    ),
    Feature(
        "voices",
        N_("the voices within a staff"),
        lambda score: any(len(staff.voices) > 1 for staff in score.staves),
    ),
    Feature(
        "fingerings",
        N_("the fingerings"),
        _any_event(lambda event: any(note.finger is not None for note in event.notes)),
    ),
    Feature(
        "ottava",
        N_("the 8va and 8vb signs (the notes keep their sound)"),
        _any_event(lambda event: bool(event.ottava)),
    ),
    Feature(
        "trill_lines",
        N_("the wavy lines of long trills"),
        _any_event(lambda event: bool(event.trill_span)),
    ),
    Feature("tremolos", N_("the tremolo strokes"), _any_event(lambda event: bool(event.tremolo))),
    Feature(
        "stems",
        N_("the stem directions you set"),
        _any_event(lambda event: bool(event.stem)),
    ),
    Feature(
        "brackets",
        N_("the brackets joining staves"),
        lambda score: any(group.kind is GroupKind.BRACKET for group in score.groups),
    ),
    Feature(
        "barlines",
        N_("the double and final bar lines"),
        lambda score: any(bar.barline in (Barline.DOUBLE, Barline.FINAL) for bar in score.bars),
    ),
    Feature(
        "repeats",
        N_("the repeats, which are written out in full"),
        lambda score: bool(score.voltas) or len(score.play_order) > 1,
    ),
)
"""Everything :func:`losses` looks for, in the order it is reported."""

_ALL = frozenset(feature.key for feature in FEATURES)

KEEPS: dict[str, frozenset[str]] = {
    "ly": _ALL,
    "musicxml": _ALL
    - {"text", "paragraphs", "pictures", "ottava", "trill_lines", "stems", "brackets"},
    "midi": frozenset({"lyrics", "dynamics"}),
    **{form: _ALL - {"text"} for form in PICTURES},
    **{form: frozenset() for form in RECORDINGS},
}
"""What each format can hold, by the keys of :data:`FEATURES`.

MIDI keeps dynamics only as loudness, and the first verse of lyrics (later verses on repeats).
A picture keeps whatever is drawn; reading it back is another matter, said apart."""


def losses(score: Score, form: str) -> list[str]:
    """The labels of what ``score`` has that ``form`` cannot hold, in report order."""
    keeps = KEEPS.get(form, frozenset())
    return [
        feature.label for feature in FEATURES if feature.key not in keeps and feature.found(score)
    ]
