r"""What a file says of its arpeggios: ``\arpeggioBracket`` and its like, ``connectArpeggios``."""

from __future__ import annotations

import pytest

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import parse


def _said(text: str) -> list[tuple[str, bool]]:
    events = [e for e in parse(text).score.events() if "arpeggio" in e.articulations]
    return [(event.arpeggio_shape, event.arpeggio_joined) for event in events]


@pytest.mark.parametrize(
    ("command", "shape"),
    [
        ("arpeggioArrowUp", "up"),
        ("arpeggioArrowDown", "down"),
        ("arpeggioBracket", "bracket"),
        ("arpeggioParenthesis", "parenthesis"),
    ],
)
def test_a_command_changes_the_sign_until_another_does(command, shape):
    text = rf"{{ \{command} <c' e'>4\arpeggio q\arpeggio \arpeggioNormal q\arpeggio r }}"
    assert _said(text) == [(shape, False), (shape, False), ("", False)]


def test_once_is_for_the_next_chord_only():
    text = r"{ \once \arpeggioBracket <c' e'>4\arpeggio q\arpeggio r2 }"
    assert _said(text) == [("bracket", False), ("", False)]


_BRACE = r"\new PianoStaff %s << \new Staff { %s } \new Staff { \clef bass %s } >>"
_CHORDS = r"<c' e'>2\arpeggio <c' e'>2\arpeggio"


def test_a_brace_joins_its_arpeggios_from_where_it_is_told():
    joined = r"<c' e'>2\arpeggio \set PianoStaff.connectArpeggios = ##t <c' e'>2\arpeggio"
    said = _said(_BRACE % ("", joined, _CHORDS))
    assert [on for _shape, on in said] == [False, True, False, True]


@pytest.mark.parametrize("off", ["", r"\layout { \context { \PianoStaff } }"])
def test_a_brace_joins_none_unless_it_is_told(off):
    assert not any(
        on for _shape, on in _said(rf"\score {{ {_BRACE % ('', _CHORDS, _CHORDS)} {off} }}")
    )


def test_a_with_and_a_layout_join_them_from_the_start():
    asked = r"\with { connectArpeggios = ##t }"
    assert all(on for _shape, on in _said(_BRACE % (asked, _CHORDS, _CHORDS)))
    layout = r"\layout { \context { \PianoStaff connectArpeggios = ##t } }"
    whole = rf"\score {{ {_BRACE % ('', _CHORDS, _CHORDS)} {layout} }}"
    assert all(on for _shape, on in _said(whole))


_ALL = _BRACE % (
    "",
    r"<c' e'>4\arpeggio \set PianoStaff.connectArpeggios = ##t q\arpeggio"
    r" \set PianoStaff.connectArpeggios = ##f \arpeggioArrowDown q\arpeggio"
    r" \arpeggioBracket q\arpeggio",
    r"<c e>4\arpeggio q\arpeggio q\arpeggio q\arpeggio",
)


def test_a_score_is_written_with_what_it_says_of_them():
    score = parse(_ALL).score
    assert _said(write_score(score)) == _said(_ALL)


def test_musicxml_keeps_arrows_brackets_and_joined_lines():
    written = write_musicxml(parse(_ALL).score)
    assert written.count("<arpeggiate") == 7
    assert [written.count(f'<non-arpeggiate type="{end}"') for end in ("top", "bottom")] == [1, 1]
    back = read_musicxml(written.encode("utf-8"))
    events = [e for e in back.events() if "arpeggio" in e.articulations]
    assert [(e.arpeggio_shape, e.arpeggio_joined) for e in events] == _said(_ALL)
