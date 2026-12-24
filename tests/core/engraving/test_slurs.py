"""Slurs as LilyPond sets them, in a file that places its own lines of music.

The numbers are LilyPond 2.26's own for the same notes, in staff spaces: the heights of the four
points of each slur over the middle line of its staff, and how far it goes across.
"""

import pytest

from euterpes.core.engraving import Curve, LayoutOptions, layout_score
from euterpes.core.engraving.slurs import THICKNESS
from euterpes.core.lilypond import parse

PLACE = "NonMusicalPaperColumn.line-break-system-details"
AT = rf"\once \override Score.{PLACE} = #'((Y-offset . 30) (alignment-distances . (10)))"


def _slurs(text, width):
    """Each slur of a file, from left to right: the heights of its points and its length."""
    found = []
    for system in layout_score(parse(text).score, LayoutOptions(width=width)).systems:
        middle = system.staff_tops[0] + 2
        curves = [item for item in system.items if isinstance(item, Curve)]
        for curve in sorted(curves, key=lambda curve: curve.start[0]):
            points = curve.start, curve.control1, curve.control2, curve.end
            heights = tuple(middle - y for _x, y in points)
            found.append((heights, curve.end[0] - curve.start[0], curve.thickness))
    return found


def _alike(slur, heights, length):
    found, across, thickness = slur
    return (
        thickness == THICKNESS
        and found == pytest.approx(heights, abs=0.1)
        and (length is None or across == pytest.approx(length, abs=0.15))
    )


@pytest.mark.parametrize(
    ("music", "slurs", "lengths"),
    [
        # beside the stems and level
        (r"\slurUp a'2( g'4 a'4)", [(2.54, 3.7, 3.7, 2.54)], [6.47]),
        # a phrase round a slur
        (
            r"d'8(_\( c'8) c'8 c'4\)",
            [(-3.54, -4.26, -4.49, -4.04), (-4.04, -5.45, -5.45, -4.04)],
            [2.5, 7.51],
        ),
        # up to the stem of a longer note
        (r"\slurDown f'8 a'8( b'4. b'8) c''4", [(-2.54, -4.05, -5.02, -4.2)], [6.84]),
        # away from the staff lines
        (r"\slurDown b'2( a'2-_)", [(-1.27, -2.54, -2.72, -1.62)], [4.5]),
        # past a beam
        (
            r"e''8_\( f''8( b''4 g''4)\)",
            [(-2.08, -3.11, -1.85, -0.04), (3.54, 4.67, 4.67, 3.54)],
            [8.24, 6.21],
        ),
        # over the heads when short
        (r"\slurUp b'8~ b'4 f'8~( f'8) f'4", [(2.04, 2.64, 2.64, 2.04)], [2.57]),
        # steep
        (r"\slurNeutral d'4 e'8 a'8( d''2)", [(1.14, 1.93, 2.44, 2.29)], [1.49]),
        # bowed out to a note
        (
            r"c''8\( c''4( f''4 c''8)\)",
            [(1.54, 4.64, 4.64, 1.54), (2.04, 3.28, 3.28, 2.04)],
            [9.91, 7.41],
        ),
        # past an accent and a portato
        (r"\slurUp c'2( f'8-_ d'8->) c'4", [(1.7, 3.01, 3.25, 2.1)], [7.41]),
        # under a grace note
        (r"e'4 \grace { c'16( c' } c'4) f'", [(-3.89, -4.62, -4.69, -4.04)], [None]),
        # slanting with its notes
        (r"\slurUp b'4 c''2( f''8 c''8 b'2)", [(2.04, 3.43, 3.2, 1.7)], [11.01]),
        # a phrase within a slur
        (r"f'4( f'\( g'\) b')", [(2.04, 3.36, 3.45, 2.19), (-2.54, -3.3, -3.13, -2.19)], [8.14, 3]),
        # short of a staff line
        (r"\slurUp g'2( a'2-_)", [(0.14, 0.79, 0.96, 0.49)], [3.55]),
        # not against its notes
        (r"\slurDown d''2( c''2 g'8)", [(-2.69, -4.15, -4.15, -2.69)], [11.11]),
        # round a wedge
        (r"\slurDown d'4 c'4( c'2-!)", [(-5.04, -5.73, -5.73, -5.04)], [3.04]),
        # by a flat
        (r"\slurDown d''4( g' aes' a')", [(-1.2, -2.7, -3.24, -2.04)], [9.13]),
        # level over one height
        (
            r"d''8(^\( d''8) e''8( d''4)\)",
            [(2.19, 2.78, 2.78, 2.19), (2.69, 4.1, 4.1, 2.69), (2.54, 3.03, 2.87, 2.19)],
            [2.5, 7.51, 2.5],
        ),
        # by a sharp
        (r"\slurUp f'8 eis'8 a'4( bis'2)", [(1.04, 1.72, 1.79, 1.2)], [2.77]),
        # as high as its other end
        (r"\slurUp e'8( d' f'' e' d') r8", [(5.24, 6.45, 5.67, 4.04)], [10.4]),
        # round a dash
        (r"\slurUp e''4 d''2( c''8 b'8--)", [(2.19, 3.43, 3.43, 2.19)], [7.44]),
        # over two high notes
        (r"\slurUp e'4( d' g'' f'' e') r4", [(2.69, 4.22, 4.22, 2.69)], [13.15]),
        # round a hat
        (r"\slurUp f''8-^( f''-! b'-! f''-^) r2", [(4.54, 5.79, 5.79, 4.54)], [7.51]),
        # under a sharp
        (r"\slurNeutral d'4( cis'4 c'4 c'8) ees'8", [(-4.04, -5.5, -5.5, -4.04)], [11.11]),
        # past rests
        (r"\slurDown a''2( c'''16 r16 r16 g''16 g''4)", [(-1.2, -2.86, -3.11, -1.54)], [16.24]),
        # over a tie
        (
            r"\slurUp c''2 a'8~ a'4 d''8 d''8~ d''4( f''4~ f''4 d''2~) d''4",
            [(2.69, 4.15, 4.15, 2.69)],
            [11.15],
        ),
        # round the figures of tuplets
        (
            r"\slurDown \tuplet 3/2 { f''4( a''4 a''4 } \tuplet 3/2 { b''4 f''4 g''4) } a''4",
            [(-3.69, -5.18, -5.08, -3.54)],
            [12.52],
        ),
        # from a stopped note
        (
            r"d''16 c'' g' c'' d''2 g''8 f'' d''16-^ e''-+( f''-!) b''-- c'''2 c'''4",
            [(4.04, 4.63, 4.63, 4.04)],
            [2.5],
        ),
        # on the next line
        (
            r"\stemUp \slurUp g'4 f'4 a'4 a'4( \break g'4 d'4 c'4) c'4",
            [(3, 3.68, 1.6, -0.3)],
            [None],
        ),
        # to the first note of a line
        (
            r"\stemUp \slurUp c'4 c'4 c'4( c'4 \break f'4) e'4 d'4 c'4",
            [(-0.46, 0.19, 0.19, -0.46)],
            [None],
        ),
        # steep in two voices
        (
            r"<< { e''8 c''4 e''8( g''4) } \\ { f'4 f'8 c'8( c''8) } >>",
            [(4.04, 4.78, 5.02, 4.54), (-4.04, -3.99, -2.74, -1.54)],
            [2.63, 2.63],
        ),
        # never through a head
        (r"\stemDown \slurUp c'4( b'' b'' c')", [(2.19, 5.4, 5.4, 2.19)], [9.01]),
        # not close to a head
        (r"\slurUp c'4( b'' a'' c')", [(1.7, 4.67, 4.67, 1.7)], [8.94]),
        # not close to a rest
        (r"\slurUp a'16( r c'' r g'4) r2", [(1.02, 2.15, 1.94, 0.67)], [8.38]),
        # by a natural
        (r"\slurDown g'4( g'! a'!) r", [(-2.19, -3.16, -2.79, -1.54)], [6]),
        # a phrase inside goes last
        (r"b'4( f'\( b'\) g')", [(1.7, 3.05, 3.05, 1.7), (-0.37, 0.74, 1.51, 1.28)], [9.14, 1.95]),
        # round a figure of two digits
        (
            r"\slurDown \tuplet 12/8 { f''16( e'' d'' c'' b' c'' d'' e'' f'' e'' d'' c'') } r4 r",
            [(-3.24, -5.11, -5.91, -4.24)],
            [27.55],
        ),
        # over a new key, which is one sign
        (
            r"\slurUp \time 3/4 g'2 e'4( \key ces \major e''4 g'4) r",
            [(2.19, 3.94, 4.66, 3.19)],
            [None],
        ),
        # from a note whose sign it starts over
        (
            r"\slurUp f'8 g'-+( g'16-! f' c') c' f'4 b'16-+ d'' a' d''",
            [(4.2, 5.09, 3.8, 2.11)],
            [None],
        ),
        # with no thought for a phrase under it
        (
            r"\slurUp a'4( b'^\( f''\) b')",
            [(2.04, 3.36, 3.45, 2.19), (1.2, 2.51, 3.44, 3.04)],
            [None, None],
        ),
        # of a grace note without a mark
        (r"\acciaccatura d''8 c''4 r r2", [(0.11, -0.57, -0.86, -0.55)], [None]),
        # wholly under a beam, from or to a grace note between its stems
        (r"\voiceOne c''8[ \acciaccatura e'' c'' d''] r r2", [(3.89, 3.98, 3.36, 2.55)], [None]),
        (r"\voiceTwo g'8[ \acciaccatura d' e' f'] r r2", [(-3.39, -3.71, -3.56, -3.05)], [None]),
        (r"\voiceOne c''8[ d''( \grace c'') e'' d''] r2", [(2.24, 2.51, 2.16, 1.44)], [None]),
        (r"\voiceOne c''8[ \grace f''( d'' e'') c''] r2", [(5.89, 6.37, 5.68, 4.55)], [None]),
        # over a beam that begins after the grace note
        (r"\voiceOne \grace f''8( c''[ d'') e''] r r2", [(4.39, 5.11, 5.03, 4.24)], [None]),
        # over the grace notes' own beam, and over those between its ends
        (r"\voiceOne \grace { a''16 g''( f'' } e''8) r r4 r2", [(5.51, 5.61, 4.64, 3.54)], [None]),
        (
            r"\voiceTwo \appoggiatura { g'16 c' g' } f'4 r r2",
            [(-5.55, -6.55, -6.80, -6.05)],
            [None],
        ),
        (r"\appoggiatura { g'16 f' e' } d'4 r r2", [(-1.89, -3.17, -4.05, -3.55)], [None]),
        (r"\appoggiatura { g'16 c' g' } f'4 r r2", [(-2.89, -3.95, -4.29, -3.55)], [None]),
    ],
)
def test_a_slur_is_where_lilypond_has_it(music, slurs, lengths):
    width = 100.0 if "break" in music else 200.0
    found = _slurs(f"\\new Staff {{ {AT} {music} }}", width)
    for heights, length in zip(slurs, lengths, strict=True):
        assert any(_alike(slur, heights, length) for slur in found), found


@pytest.mark.parametrize(
    ("music", "heights", "length"),
    [
        (r"\slurUp e''4( d'' DOWN e' f')", (2.55, 3.02, 0.11, -1.95), 9.26),
        (r"\slurDown e''4( c'' DOWN e' c')", (-8.05, -9.82, -11.48, -10.7), 8.52),
        (r"\slurUp g'4( c' DOWN g g)", (2.19, 2.27, -1.73, -3.96), 8.42),
    ],
)
def test_a_slur_from_staff_to_staff_slants_as_it_likes(music, heights, length):
    music = music.replace("DOWN", r'\change Staff = "low"')
    upper = f"\\new Staff {{ {AT} {music} }}"
    text = f'\\new PianoStaff << {upper} \\new Staff = "low" {{ \\clef bass s1 }} >>'
    (found,) = _slurs(text, 200.0)
    assert found[0] == pytest.approx(heights, abs=0.05)
    assert found[1] == pytest.approx(length, abs=0.3)


def test_a_file_that_leaves_its_lines_to_the_house_keeps_its_slurs():
    (slur,) = _slurs(r"\new Staff { \slurUp a'2( g'4 a'4) }", 200.0)
    assert not _alike(slur, (2.54, 3.7, 3.7, 2.54), None)
