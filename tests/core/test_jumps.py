"""Da capo and dal segno played as written (A11)."""

from fractions import Fraction

from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline


def _order(text):
    return [(s.start, s.end) for s in parse(text).score.play_order]


def _bars(text):
    """The bars played, numbered from 1, in the order they sound."""
    return [n + 1 for start, end in _order(text) for n in range(int(start), int(end))]


def _words(words):
    return r"^\markup \italic { " + words + " }"


def test_da_capo_al_fine_goes_back_to_the_start_and_stops_at_fine():
    text = "{ c'1 | d'1" + _words("Fine") + " | e'1" + _words("D.C. al Fine") + " }"
    assert _bars(text) == [1, 2, 3, 1, 2]


def test_dal_segno_al_coda_leaves_at_the_first_coda_sign_for_the_second():
    text = (
        r"{ c'1 | d'1\segno | e'1 | f'1\coda | g'1"
        + _words("D.S. al Coda")
        + r" | a'1\coda | b'1 }"
    )
    assert _bars(text) == [1, 2, 3, 4, 5, 2, 3, 4, 6, 7]


def test_after_a_da_capo_a_repeat_is_played_once_with_its_last_ending():
    text = r"{ \repeat volta 2 { c'1 } \alternative { { d'1 } { e'1 } } f'1" + _words("D.C.") + " }"
    assert _bars(text) == [1, 2, 1, 3, 4, 1, 3, 4]


def test_a_repeat_ending_with_the_da_capo_is_played_out_before_going_back():
    minuet = r"{ \repeat volta 2 { c'1 | d'1" + _words("Fine") + " } "
    trio = r"\repeat volta 2 { e'1 | f'1" + _words("D.C. al Fine") + " } }"
    assert _bars(minuet + trio) == [1, 2, 1, 2, 3, 4, 3, 4, 1, 2]


def test_a_da_capo_in_the_last_ending_is_reached_once():
    text = r"{ c'1 \repeat volta 2 { d'1 } \alternative { { e'1 } { f'1" + _words("D.C.") + " } } }"
    assert _bars(text) == [1, 2, 3, 2, 4, 1, 2, 4]


def test_a_dal_segno_without_a_segno_and_plain_words_play_as_written():
    assert _bars("{ c'1 | d'1" + _words("D.S. al Fine") + " }") == [1, 2]
    assert _bars("{ c'1 | d'1" + _words("dolce") + " }") == [1, 2]


def test_the_return_is_heard():
    text = "{ c'1 | d'1" + _words("Fine") + " | e'1" + _words("D.C. al Fine") + " }"
    timeline = Timeline(parse(text).score)
    bar = timeline.seconds(Fraction(1))  # one bar at the default tempo
    assert timeline.duration == 5 * bar
    assert timeline.occurrences(Fraction(0)) == (0.0, 3 * bar)


def test_a_score_without_a_jump_is_not_put_in_order_to_say_so(monkeypatch):
    from euterpes.core import jumps

    def refuse(*_args, **_kwargs):
        raise AssertionError("the events were put in order though no word of them is a jump")

    score = parse("{ c'1 | d'1" + _words("dolce") + " | e'1 }").score
    monkeypatch.setattr(jumps, "sorted", refuse, raising=False)  # in place of the built-in
    assert jumps.find_jump(list(score.events()), score.bars, score.length) is None
