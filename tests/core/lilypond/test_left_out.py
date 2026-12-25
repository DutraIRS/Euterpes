"""Commands the parser drops are listed by ``check --left-out`` unless they ask for nothing."""

from euterpes.core.lilypond import Severity, parse, parser


def _kept(text: str) -> list[str]:
    """What a text's notes say is kept but not shown, in order."""
    return [
        dict(note.arguments)["what"]
        for note in parse(text).diagnostics
        if note.message.startswith("Kept as written")
    ]


def test_a_line_style_not_followed_is_noted():
    assert _kept(r"{ \slurDashed c'4( d'4) }") == ["slurDashed"]


def test_each_use_is_noted_where_it_stands():
    text = r"{ \tieUp c'2~ c'2 \tieDown d'2~ d'2 }"
    notes = [n for n in parse(text).diagnostics if n.message.startswith("Kept as written")]
    assert [dict(n.arguments)["what"] for n in notes] == ["tieUp", "tieDown"]
    assert text[notes[0].span.start : notes[0].span.end] == r"\tieUp"


def test_a_command_with_nothing_to_show_is_not_noted():
    assert _kept(r"{ \pointAndClickOff \once c'4 }") == []


def test_the_notes_are_information_not_problems():
    notes = parse(r"{ \slurDashed c'4( d'4) }").diagnostics
    assert notes
    assert all(note.severity is Severity.INFO for note in notes)


def test_every_layout_only_name_is_in_one_of_the_two_sets():
    assert parser.NOTHING_TO_SHOW | parser.NOT_FOLLOWED == parser.LAYOUT_ONLY
    assert not parser.NOTHING_TO_SHOW & parser.NOT_FOLLOWED
