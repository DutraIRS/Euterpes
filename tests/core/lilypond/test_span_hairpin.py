"""One hairpin across several chosen notes (and p < f over them)."""

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.commands import run
from euterpes.core.lilypond.note_edits import span_hairpin


def _ids(text, *indices):
    events = list(parse(text).score.events())
    return [events[i].id for i in indices]


def _span(text, kind, *indices):
    return span_hairpin(parse(text), _ids(text, *indices), kind).apply(text)


def test_one_hairpin_runs_from_the_first_chosen_note_to_the_last():
    text = _span(r"{ c'4 d' e' f' }", "dim", 0, 1, 2, 3)
    assert text == r"{ c'4\> d' e' f'\! }"


def test_the_same_hairpin_again_takes_it_away():
    text = r"{ c'4\> d' e' f'\! }"
    assert _span(text, "dim", 0, 1, 2, 3) == r"{ c'4 d' e' f' }"


def test_the_other_hairpin_replaces_it():
    text = r"{ c'4\> d' e' f'\! }"
    assert _span(text, "cresc", 0, 1, 2, 3) == r"{ c'4\< d' e' f'\! }"


def test_hairpins_inside_the_run_are_taken_away():
    text = _span(r"{ c'4\< d'\> e' f' }", "cresc", 0, 1, 2, 3)
    assert text == r"{ c'4\< d' e' f'\! }"


def test_a_dynamic_on_the_last_note_ends_it():
    assert _span(r"{ c'4\p d' e' f'\f }", "cresc", 0, 1, 2, 3) == r"{ c'4\p\< d' e' f'\f }"


def test_a_dynamic_set_afterwards_gives_p_to_f():
    text = r"{ c'4 d' e' f' }"
    ids = _ids(text, 0, 1, 2, 3)
    text = run(text, "hairpin cresc", ids).text
    text = run(text, "dynamic p", _ids(text, 0)).text
    text = run(text, "dynamic f", _ids(text, 3)).text
    events = list(parse(text).score.events())
    assert events[0].dynamic == "p" and events[0].hairpin_start == "cresc"
    assert events[3].dynamic == "f" and events[3].hairpin_end
    assert not any(e.hairpin_start for e in events[1:])
