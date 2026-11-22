"""Tempo words and words at notes survive MusicXML export and import."""

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.lilypond import parse

TEXT = (
    "\\relative c' {\n"
    '  \\time 4/4 \\tempo "Allegro" 4 = 132\n'
    "  c4 -\\markup { \\italic { dolce } } d e f |\n"
    '  \\tempo "Adagio" g4 a -\\markup { \\italic { rit. } } b c\n'
    "}\n"
)


def _round_trip():
    score = parse(TEXT).score
    return score, read_musicxml(write_musicxml(score).encode("utf-8"))


def test_the_tempo_words_come_back_with_their_numbers():
    before, after = _round_trip()
    assert [(m.text, m.per_minute) for m in before.tempos] == [
        ("Allegro", 132),
        ("Adagio", None),
    ]
    assert [(m.position, m.text, m.per_minute) for m in after.tempos] == [
        (m.position, m.text, m.per_minute) for m in before.tempos
    ]


def test_words_at_notes_come_back_in_italics_at_their_notes():
    before, after = _round_trip()

    def words(score):
        return [(e.onset, m.text, m.italic, m.below) for e in score.events() for m in e.texts]

    assert words(before) == words(after)
    assert [text for _, text, _, _ in words(after)] == ["dolce", "rit."]
