r"""A beam gives way to what stands between its stems, as LilyPond's does.

Every number is LilyPond 2.26's, read from its PDF of the same bar: how far under the staff's top
line the middle of the outermost stroke is, at its left and its right end.
"""

import pytest

from euterpes.core.engraving import LayoutOptions, Polygon, layout_score
from euterpes.core.engraving.beam_room import BeamRoom, Obstacle
from euterpes.core.lilypond import parse

PLACE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
)


def _outermost(music, up=True, place=PLACE):
    """The two ends of the longest beam's outermost stroke."""
    system = layout_score(
        parse(f"\\new Staff {{ {place} {music} }}").score, LayoutOptions(width=200.0)
    ).systems[0]
    strokes: list[list[float]] = []
    for item in system.items:
        if not isinstance(item, Polygon):
            continue
        along = sorted(item.points)
        (x1, a), (_, b), (_, c), (x2, d) = along
        left, right = (a + b) / 2 - system.staff_tops[0], (c + d) / 2 - system.staff_tops[0]
        for stroke in strokes:
            if abs(stroke[2] - x1) < 0.01 and abs(stroke[3] - left) < 0.01:
                stroke[2:] = [x2, right]
                break
        else:
            strokes.append([x1, left, x2, right])
    longest = max(end - start for start, _left, end, _right in strokes)
    whole = [stroke for stroke in strokes if stroke[2] - stroke[0] > longest - 0.1]
    _, left, _, right = (min if up else max)(whole, key=lambda stroke: stroke[1] + stroke[3])
    return left, right


def _close(left, right):
    return pytest.approx((left, right), abs=0.08)


@pytest.mark.parametrize(
    ("music", "left", "right"),
    [
        (r"b'16[ b' ees'' b']", -2.81, -2.81),
        (r"b'16[ b' des'' b']", -2.19, -2.19),
        (r"g'16[ g' des'' b']", -2.19, -2.81),
        (r"a'16[ a' ces'' b']", -1.81, -2.19),
        (r"b'16[ b' e''! b']", -2.50, -2.50),
        (r"b'16[ b' eis'' b']", -2.50, -2.50),
        (r"b'16[ b' dis'' b']", -2.00, -2.00),
        (r"b'16[ b' ces'' b']", -1.81, -1.81),
        (r"b'16[ b' cis'' b']", -1.50, -1.50),
        (r"b'8[ b' ees'' b']", -2.00, -2.00),
        (r"b'8[ b' e''! b']", -1.81, -1.81),
        (r"b'32[ ces'' b' b']", -2.50, -2.50),
        (r"b'32[ b' b' ees'']", -3.00, -3.81),
        (r"b'16[ ces'' d'']", -1.81, -2.50),
        (r"b'16[ eeses'' b']", -2.81, -2.81),
    ],
)
def test_a_beam_clears_the_accidentals_between_its_stems(music, left, right):
    assert _outermost(rf"\stemUp {music} r2") == _close(left, right)


@pytest.mark.parametrize(
    ("music", "middle"),
    [
        (r"b'16[ b' f'! b']", 6.50),
        (r"b'16[ b' fis' b']", 6.50),
        (r"b'16[ b' g'! b']", 6.00),
        (r"b'16[ b' aes' b']", 5.50),
        (r"b'8[ b' fis' b']", 5.81),
    ],
)
def test_so_does_one_under_its_notes(music, middle):
    assert _outermost(rf"\stemDown {music} r2", up=False) == _close(middle, middle)


@pytest.mark.parametrize(
    ("music", "middle"),
    [
        (r"b'16[ b' \grace c''8 b'16 b']", -2.50),
        (r"b'16[ b' \grace a'8 b'16 b']", -1.81),
        (r"b'16[ b' \grace f''8 b'16 b']", -3.81),
        (r"b'16[ \grace { e''16 d'' } b' b' b']", -3.50),
        (r"b'8[ \grace e''8 b'8]", -2.50),
        (r"b'8[ \grace c''8 b'8]", -1.81),
    ],
)
def test_a_beam_clears_the_grace_notes_between_its_stems(music, middle):
    assert _outermost(rf"\stemUp {music} r4") == _close(middle, middle)


@pytest.mark.parametrize(
    ("upper", "lower", "middle"),
    [
        ("g'16[ g' g' g']", "e'8 d''", -1.00),
        ("g'16[ g' g' g']", "c'8 bes'", -1.50),
        ("g'16[ g' g' g']", "e'8. e''16", -1.50),
        ("g'16[ g' g' g']", "e'8. c''16", -0.81),
        ("g'8[ g']", "e'8 dis''", -1.19),
        ("g'16[ g' g' g']", "d''4", 0.0),
        ("g'16[ g' g' g']", "ees''8 e'", 0.0),
        ("g'16[ g' g' g']", "c''4", 0.0),
    ],
)
def test_a_beam_clears_the_notes_of_another_voice_but_not_one_at_its_first_stem(
    upper, lower, middle
):
    music = rf"<< {{ \voiceOne {upper} }} \\ {{ \voiceTwo {lower} }} >> r4"
    assert _outermost(music) == _close(middle, middle)


@pytest.mark.parametrize(
    ("other", "beamed", "middle"),
    [
        ("f'4", "d'8[ d']", -0.81),
        ("g'4", "d'8[ d']", -1.19),
        ("a'4", "e'8[ e']", -1.81),
        ("b'4", "g'8[ g']", -2.00),
        ("f'4.", "d'8[ d' d' d']", -0.81),
        # Under the note where there is room for it, though the stems get as short as they may.
        ("a'4", "a8[ a]", 3.81),
        ("e''4", "e'8[ e']", 1.81),
        ("<c'' e''>4", "c'8[ c']", 2.81),
        ("d''4", "d'8[ d']", 2.19),
    ],
)
def test_a_beam_goes_over_another_stem_or_under_its_note(other, beamed, middle):
    r"""Two voices with their stems up, as two of three voices on a staff are."""
    music = rf"<< {{ r8 \stemUp {other} }} \\ {{ \stemUp {beamed} }} >> r4"
    assert _outermost(music) == _close(middle, middle)


@pytest.mark.parametrize(
    ("other", "beamed", "middle"),
    [("g'4", "g''8[ g'']", 1.81), ("f'4", "f''8[ f'']", 2.19), ("d'4", "d''8[ d'']", 3.19)],
)
def test_a_stem_reaches_to_the_far_side_of_its_head(other, beamed, middle):
    music = rf"<< {{ r8 \stemDown {other} }} \\ {{ \stemDown {beamed} }} >> r4"
    assert _outermost(music, up=False) == _close(middle, middle)


def test_a_beam_stays_under_the_chord_of_another_voice_at_its_last_stem():
    upper, lower = "<fis'' a''>4 <d'' fis''>8", r"\stemUp d8[ d' d']"
    music = rf"\key d \major << {{ \stemUp {upper} }} \\ {{ {lower} }} >> r4 r"
    assert _outermost(music) == _close(2.19, 2.00)


def test_a_stem_where_the_beam_begins_is_the_beams_own():
    """Two voices that share the place of their first stem: LilyPond moves one of them aside."""
    alone, shared = (
        r"\stemUp a'8[ d' d'] r r2",
        r"<< { \stemUp <f'' a''>4. } \\ { \stemUp a'8[ d' d'] } >>",
    )
    assert _outermost(shared + " r8 r2") == _outermost(alone)


@pytest.mark.parametrize(
    ("other", "beamed", "ends"),
    [("d''8", "d8[ a d']", (2.50, 2.19)), ("f''4", "e'16[ e' e'8]", (1.19, 1.19))],
)
def test_a_sloped_beam_and_one_of_two_strokes_stay_under_too(other, beamed, ends):
    rest = "r4" if "16" not in beamed else "r8"
    music = rf"<< {{ {rest} \stemUp {other} }} \\ {{ \stemUp {beamed} }} >> r8 r2"
    assert _outermost(music) == _close(*ends)


def test_the_bracket_of_a_rolled_chord_is_no_stem():
    upper = r"r8 \arpeggioBracket <f' f'''>1*3/8\arpeggio"
    music = rf"\time 2/4 << {{ {upper} }} \\ {{ \stemUp d'8[ d' d' d'] }} >>"
    assert _outermost(music) == _close(1.19, 1.19)


@pytest.mark.parametrize(
    ("signs", "depth", "ends", "up", "inward"),
    [
        ([(0.0, 1.0)], 0.0, (0.5, 0.5), True, 1.1),  # to 0.6 under the sign
        ([(0.0, 1.0)], 0.0, (-0.5, -0.5), False, 1.1),  # the same upside down
        ([(0.0, 1.0)], 0.0, (1.7, 1.7), True, 0.0),
        ([(0.0, 1.0)], 0.5, (1.7, 1.7), True, 2.3),  # a second stroke, nearer to the notes
        ([(0.0, 1.0), (-1.5, -0.5)], 0.0, (0.5, 0.5), True, 2.6),  # and on past the next
        ([(0.0, 1.0)], 0.0, (-0.5, 1.5), True, 1.1),  # where the sign is, half way along
    ],
)
def test_how_far_inward_a_beam_passes_what_it_meets(signs, depth, ends, up, inward):
    sided = [(low, high) if up else (-high, -low) for low, high in signs]
    found = [(Obstacle(2.0, 2.0, top=high, bottom=low), depth) for low, high in sided]
    room = BeamRoom(found, span=4.0, half=0.25, up=up)
    assert room.inward(*ends) == pytest.approx(inward)


def test_the_house_manner_does_not_look():
    assert _outermost(r"\stemUp b'16[ b' ees'' b'] r2", place="") == _close(-1.81, -1.81)
