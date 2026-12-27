"""The palette's symbols: what each writes on the staff, its music-font glyph and its name.

Shared by the desktop's palette and the Android app's ribbon, so both offer the same symbols
with the same commands (as :mod:`euterpes.core.lilypond.commands` reads them).
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from euterpes.core.text import N_


@dataclass(frozen=True, slots=True)
class Symbol:
    """One item of the palette.

    Attributes:
        command: What it does, as the staff editor's commands spell it: "value 2", "sharp".
        glyph: The Bravura character, or for a metre its two numbers as "3/4".
        tip: Its name and key, marked for translation.
    """

    command: str
    glyph: str
    tip: str


@dataclass(frozen=True, slots=True)
class SymbolGroup:
    """Symbols that belong together, as one captioned group of a ribbon tab.

    Attributes:
        caption: The group's name, shown under it, marked for translation.
        tab: The desktop ribbon tab it goes on: "notes", "marks" or "score".
        symbols: Its symbols, in order.
    """

    caption: str
    tab: str
    symbols: tuple[Symbol, ...]

    def __iter__(self) -> Iterator[Symbol]:
        return iter(self.symbols)


_EXPLAINED = re.compile(r" ?[(（]|[:：]")


def short_name(tip: str) -> str:
    """A symbol's name as its translated tip gives it, without the key or the explanation."""
    return _EXPLAINED.split(tip)[0]


# Each glyph is the SMuFL code point of the glyph named in its comment.
GROUPS: tuple[SymbolGroup, ...] = (
    SymbolGroup(
        N_("Note"),
        "notes",
        (
            Symbol("value 0", "", N_("Whole note (1)")),  # noteWhole
            Symbol("value 1", "", N_("Half note (2)")),  # noteHalfUp
            Symbol("value 2", "", N_("Quarter note (3)")),  # noteQuarterUp
            Symbol("value 3", "", N_("Eighth note (4)")),  # note8thUp
            Symbol("value 4", "", N_("Sixteenth note (5)")),  # note16thUp
            Symbol("value 5", "", N_("Thirty-second note (6)")),  # note32ndUp
            Symbol("dot", "", N_("Dot (.)")),  # augmentationDot
            Symbol("triplet", "", N_("Triplet: split the note in three")),  # tuplet3
            Symbol("voice", "2nd", N_("Second voice: give the note's bar two voices")),
            # graceNoteAcciaccaturaStemUp, graceNoteAppoggiaturaStemUp
            Symbol("acciaccatura", "", N_("Grace note with a slash, before the note")),
            Symbol("appoggiatura", "", N_("Grace note, before the note")),
        ),
    ),
    SymbolGroup(
        N_("Rests"),
        "notes",
        (
            Symbol("rest", "", N_("Rest of the same length (Delete)")),  # restQuarter
            Symbol("rest 0", "", N_("Whole rest")),  # restWhole
            Symbol("rest 1", "", N_("Half rest")),  # restHalf
            Symbol("rest 2", "", N_("Quarter rest")),  # restQuarter
            Symbol("rest 3", "", N_("Eighth rest")),  # rest8th
            Symbol("rest 4", "", N_("Sixteenth rest")),  # rest16th
            Symbol("rest 5", "", N_("Thirty-second rest")),  # rest32nd
        ),
    ),
    SymbolGroup(
        N_("Accidentals"),
        "notes",
        (
            Symbol("sharp", "", N_("Sharp (+)")),  # accidentalSharp
            Symbol("flat", "", N_("Flat (-)")),  # accidentalFlat
            Symbol("natural", "", N_("Natural (=); on a natural, a reminder")),
            Symbol("double sharp", "", N_("Double sharp")),  # accidentalDoubleSharp
            Symbol("double flat", "", N_("Double flat")),  # accidentalDoubleFlat
            Symbol("reminder", "!", N_("Print the accidental anyway (!)")),
            # accidentalParensLeft, accidentalNatural, accidentalParensRight
            Symbol("courtesy", "", N_("Courtesy accidental, in brackets (?)")),
        ),
    ),
    SymbolGroup(
        N_("Articulations"),
        "marks",
        (
            Symbol("legato", "", N_("Legato")),  # textTie: the curve, for the slur
            Symbol("mark staccato", "", N_("Staccato")),  # articStaccatoAbove
            Symbol("mark staccatissimo", "", N_("Staccatissimo")),  # articStaccatissimoAbove
            Symbol("mark accent", "", N_("Accent")),  # articAccentAbove
            Symbol("mark tenuto", "", N_("Tenuto")),  # articTenutoAbove
            Symbol("mark marcato", "", N_("Marcato")),  # articMarcatoAbove
            Symbol("mark fermata", "", N_("Fermata")),  # fermataAbove
            Symbol("mark shortfermata", "", N_("Short fermata")),  # fermataShortAbove
            Symbol("mark longfermata", "", N_("Long fermata")),  # fermataLongAbove
            Symbol("mark portato", "", N_("Portato")),  # articTenutoStaccatoAbove
        ),
    ),
    SymbolGroup(
        N_("Ornaments"),
        "marks",
        (
            Symbol("mark trill", "", N_("Trill")),  # ornamentTrill
            Symbol("mark mordent", "", N_("Mordent")),  # ornamentMordent
            Symbol("mark prallprall", "", N_("Prall prall trill")),  # ornamentTremblement
            Symbol("mark turn", "", N_("Turn")),  # ornamentTurn
            Symbol("line trill", "tr~", N_("Trill line from the first note to the last")),
            Symbol("mark arpeggio", "", N_("Arpeggio: roll the chord")),  # arpeggiato
            Symbol("mark glissando", "gliss.", N_("Glissando: slide to the next note")),
            Symbol("tremolo 8", "", N_("Tremolo in eighth notes")),  # tremolo1
            Symbol("tremolo 16", "", N_("Tremolo in sixteenth notes")),  # tremolo2
            Symbol(
                "twin",
                "a~b",
                N_(
                    "Tremolo between two notes: click the first, then the second, or the last"
                    " of a run to take it two by two"
                ),
            ),
            Symbol("tremolo 32", "", N_("Tremolo in thirty-second notes")),  # tremolo3
            Symbol("mark caesura", "", N_("Caesura: stop for a moment")),  # caesura
        ),
    ),
    SymbolGroup(
        N_("Dynamics"),
        "marks",
        (
            Symbol("dynamic ppp", "", N_("Pianississimo")),  # dynamicPPP
            Symbol("dynamic pp", "", N_("Pianissimo")),  # dynamicPP
            Symbol("dynamic p", "", N_("Piano")),  # dynamicPiano
            Symbol("dynamic mp", "", N_("Mezzo piano")),  # dynamicMP
            Symbol("dynamic mf", "", N_("Mezzo forte")),  # dynamicMF
            Symbol("dynamic f", "", N_("Forte")),  # dynamicForte
            Symbol("dynamic ff", "", N_("Fortissimo")),  # dynamicFF
            Symbol("dynamic fff", "", N_("Fortississimo")),  # dynamicFFF
            Symbol("dynamic sfz", "", N_("Sforzando: a sudden accent")),  # dynamicSforzato
            Symbol("dynamic fp", "", N_("Loud, then at once soft")),  # dynamicFortePiano
            Symbol("hairpin cresc", "", N_("Crescendo")),  # dynamicCrescendoHairpin
            Symbol("hairpin dim", "", N_("Decrescendo")),  # dynamicDiminuendoHairpin
            Symbol("hairpin cresc text", "cresc.", N_("Crescendo as a word and a dashed line")),
            Symbol("hairpin dim text", "dim.", N_("Diminuendo as a word and a dashed line")),
        ),
    ),
    SymbolGroup(
        N_("Strings and winds"),
        "marks",
        (
            Symbol("mark downbow", "", N_("Down bow")),  # stringsDownBow
            Symbol("mark upbow", "", N_("Up bow")),  # stringsUpBow
            Symbol("mark flageolet", "", N_("Harmonic")),  # stringsHarmonic
            Symbol("mark snappizzicato", "", N_("Snap pizzicato")),  # pluckedSnapPizzicatoAbove
            Symbol("mark stopped", "", N_("Stopped or muted")),  # brassMuteClosed
            Symbol("mark open", "", N_("Open string, or open (no mute)")),  # brassMuteOpen
            Symbol("mark breathe", "", N_("Respiration mark")),  # breathMarkComma
        ),
    ),
    SymbolGroup(
        N_("Fingering"),
        "marks",
        (
            Symbol("finger 1", "", N_("Finger 1")),  # fingering1
            Symbol("finger 2", "", N_("Finger 2")),  # fingering2
            Symbol("finger 3", "", N_("Finger 3")),  # fingering3
            Symbol("finger 4", "", N_("Finger 4")),  # fingering4
            Symbol("finger 5", "", N_("Finger 5")),  # fingering5
            Symbol("finger 0", "", N_("Open string (0)")),  # fingering0
        ),
    ),
    SymbolGroup(
        N_("Octave"),
        "marks",
        (
            Symbol("ottava 1", "8va", N_("8va: sounds an octave above (first, last note)")),
            Symbol("ottava -1", "8vb", N_("8vb: sounds an octave below (first, last note)")),
        ),
    ),
    SymbolGroup(
        N_("Annotations"),
        "marks",
        (
            Symbol("text", "T", N_("Text or emoji above the note")),
            Symbol("emoji", "☺", N_("Emoji above the note…")),
            Symbol("scribble", "✏", N_("Scribble freehand on the score")),
        ),
    ),
    SymbolGroup(
        N_("Expression"),
        "marks",
        (
            Symbol(r"text \italic { dolce }", "dolce", N_("Dolce: sweetly")),
            Symbol(r"text \italic { espressivo }", "espr.", N_("Espressivo: with expression")),
            Symbol(r"text \italic { cantabile }", "cant.", N_("Cantabile: singing")),
            Symbol(r"text \italic { con fuoco }", "fuoco", N_("Con fuoco: with fire")),
            Symbol(r"text \italic { maestoso }", "maest.", N_("Maestoso: majestic")),
            Symbol(r"text \italic { agitato }", "agit.", N_("Agitato: agitated")),
        ),
    ),
    SymbolGroup(
        N_("Tempo"),
        "marks",
        (
            Symbol("tempo", "♩=", N_("Tempo mark: a word, a number or both…")),
            Symbol(r"text \italic { rit. }", "rit.", N_("Ritardando: slowing down")),
            Symbol(r"text \italic { accel. }", "accel.", N_("Accelerando: speeding up")),
            Symbol(r"text \italic { a tempo }", "a tempo", N_("A tempo: back to the tempo")),
        ),
    ),
    SymbolGroup(
        N_("Repeats"),
        "marks",
        (
            # repeatLeft, repeatRight
            Symbol("repeat", "", N_("Repeat the selected bars")),
            Symbol(
                "endings",
                "1. 2.",
                N_("Repeat with two endings: the last selected bar, then the bar after"),
            ),
            # barlineDouble, barlineFinal
            Symbol("barline ||", "", N_("Double bar line at the end of the bar")),
            Symbol("barline |.", "", N_("Final bar line at the end of the bar")),
            Symbol("mark segno", "", N_("Segno")),  # segno
            Symbol("mark coda", "", N_("Coda")),  # coda
            Symbol(
                r"text \italic { D.C. al Fine }", "", N_("Da capo al fine: from the start to Fine")
            ),  # daCapo
            # dalSegno, coda
            Symbol(
                r"text \italic { D.S. al Coda }",
                "",
                N_("Dal segno al coda: from the segno, then to the coda"),
            ),
            Symbol(r"text \italic { Fine }", "Fine", N_("Fine: where the piece ends")),
            Symbol("rehearsal", "A", N_("Rehearsal mark: the next letter, in a box")),
        ),
    ),
    SymbolGroup(
        N_("Pedal"),
        "marks",
        (
            Symbol("pedal down", "", N_("Press the sustain pedal (Ped.)")),  # keyboardPedalPed
            Symbol("pedal up", "", N_("Lift the sustain pedal")),  # keyboardPedalUp
            # keyboardPedalUp, keyboardPedalPed
            Symbol("pedal change", "", N_("Change the pedal: lift it and press it again")),
            Symbol(
                "pedal sostenuto down",
                "Sost.",
                N_("Press the sostenuto pedal: hold the sounding notes"),
            ),
            Symbol("pedal sostenuto up", "*", N_("Lift the sostenuto pedal")),
            Symbol("pedal una corda", "u.c.", N_("Una corda: the soft pedal, quieter")),
            Symbol("pedal tre corde", "t.c.", N_("Tre corde: lift the soft pedal")),
            Symbol("line pedal", "Ped._*", N_("Pedal held from the first note to the last")),
        ),
    ),
    SymbolGroup(
        N_("Clef"),
        "score",
        (
            Symbol("clef treble", "", N_("Treble clef")),  # gClef
            Symbol("clef bass", "", N_("Bass clef")),  # fClef
            Symbol("clef alto", "", N_("Alto clef")),  # cClef
            Symbol("clef tenor", "ten.", N_("Tenor clef")),  # the alto's sign, a line higher
        ),
    ),
    SymbolGroup(
        N_("Key"),
        "score",
        (
            Symbol("key c \\major", "C", N_("C major or A minor: no sharps or flats")),
            Symbol("key g \\major", "G", N_("G major or E minor: one sharp")),
            Symbol("key d \\major", "D", N_("D major or B minor: two sharps")),
            Symbol("key a \\major", "A", N_("A major or F♯ minor: three sharps")),
            Symbol("key f \\major", "F", N_("F major or D minor: one flat")),
            Symbol("key bes \\major", "B♭", N_("B♭ major or G minor: two flats")),
            Symbol("key es \\major", "E♭", N_("E♭ major or C minor: three flats")),
            Symbol("key other", "…", N_("Another key…")),
        ),
    ),
    SymbolGroup(
        N_("Time"),
        "score",
        (
            Symbol("time 2/4", "2/4", N_("Two quarter notes a bar")),
            Symbol("time 3/4", "3/4", N_("Three quarter notes a bar")),
            Symbol("time 4/4", "4/4", N_("Four quarter notes a bar")),
            Symbol("time 6/8", "6/8", N_("Six eighth notes a bar")),
            Symbol("time 5/4", "5/4", N_("Five quarter notes a bar")),
            Symbol("time 7/8", "7/8", N_("Seven eighth notes a bar")),
            Symbol("time other", "…", N_("Another metre…")),
        ),
    ),
)
"""The palette's symbols, in the captioned groups of the ribbon's tabs."""

KEYS = tuple(
    (name, f"key {tonic} \\{mode}")
    for mode, tonics in (
        (
            "major",
            (
                ("C", "c"),
                ("G", "g"),
                ("D", "d"),
                ("A", "a"),
                ("E", "e"),
                ("B", "b"),
                ("F♯", "fis"),
                ("C♯", "cis"),
                ("F", "f"),
                ("B♭", "bes"),
                ("E♭", "es"),
                ("A♭", "as"),
                ("D♭", "des"),
                ("G♭", "ges"),
                ("C♭", "ces"),
            ),
        ),
        (
            "minor",
            (
                ("A", "a"),
                ("E", "e"),
                ("B", "b"),
                ("F♯", "fis"),
                ("C♯", "cis"),
                ("G♯", "gis"),
                ("D♯", "dis"),
                ("A♯", "ais"),
                ("D", "d"),
                ("G", "g"),
                ("C", "c"),
                ("F", "f"),
                ("B♭", "bes"),
                ("E♭", "es"),
                ("A♭", "as"),
            ),
        ),
    )
    for name, tonic in ((f"{letter} {mode}", tonic) for letter, tonic in tonics)
)
"""Every key the Key group's Another key… offers: its name, then the command for the staff."""
