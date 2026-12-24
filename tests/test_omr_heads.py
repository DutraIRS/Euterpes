"""Which printed head each note homr read is, by the order both come in."""

from __future__ import annotations

from dataclasses import dataclass

from euterpes.omr_heads import at_their_heads, columns_of, heads_of

SPACE = 20


def _head(x: int, y: int) -> tuple[int, int, int, int]:
    return x - 13, y - 9, x + 13, y + 9


def test_notes_seen_nearer_to_the_next_ones_head_are_put_back_in_their_order():
    """As homr errs over a run of semiquavers: more and more along a beam, then back again."""
    heads = [_head(100 + 28 * at, 100) for at in range(16)]
    seen = [[(100.0 + 28 * at + (at % 8) * 5 - 14, 100.0)] for at in range(16)]
    nearest = [min(heads, key=lambda head: abs(head[0] + 13 - note[0][0])) for note in seen]
    assert nearest != heads
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]


def test_a_white_note_takes_no_other_notes_head():
    heads = [_head(100, 100), _head(260, 100)]
    seen = [[(100.0, 100.0)], [(180.0, 60.0)], [(260.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [heads[1]]]


def test_the_notes_of_a_chord_take_the_heads_over_each_other():
    low, high = _head(100, 140), _head(102, 80)
    assert heads_of([[(110.0, 82.0), (110.0, 138.0)]], [low, high], SPACE) == [[high, low]]


def test_a_stray_blot_between_two_notes_is_passed_over():
    heads = [_head(100, 100), _head(140, 104), _head(180, 100)]
    seen = [[(100.0, 100.0)], [(180.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [heads[2]]]


@dataclass
class _Symbol:
    rhythm: str
    image_coordinates: tuple[float, float] | None = None
    pitch: str = "."
    position: str = "."


def test_each_note_is_seen_at_a_head_of_its_own_line():
    voice = [_Symbol("note_8", (110, 100)), _Symbol("barline"), _Symbol("note_8", (110, 500))]
    placed = at_their_heads(
        voice,
        [[symbol] for symbol in voice],
        [(60, 140), (460, 540)],
        [_head(100, 104), _head(100, 498)],
        SPACE,
    )
    assert [each.image_coordinates for each in placed] == [(100, 104), None, (100, 498)]
    assert voice[0].image_coordinates == (110, 100)  # what homr read is not changed


def _seen(notes, heads, white):
    """Where the notes of one line of music, each its rhythm and place, are seen at last."""
    voice = [_Symbol(rhythm, place) for rhythm, place in notes]
    chords = [[symbol] for symbol in voice]
    placed = at_their_heads(voice, chords, [(60, 140)], heads, SPACE, white)
    return [each.image_coordinates for each in placed]


def test_a_half_note_is_seen_at_its_own_white_head():
    notes = [("note_4", (102, 100)), ("note_2", (205, 90)), ("note_4", (398, 100))]
    heads = [_head(100, 100), _head(400, 100)]
    assert _seen(notes, heads, [_head(260, 90)]) == [(100, 100), (260, 90), (400, 100)]


def test_a_half_note_in_a_chord_with_a_quarter_is_seen_at_its_own_white_head():
    """Two voices a step apart that homr has in one; over them a ring that is no head."""
    chord = [_Symbol("note_2", (106, 92)), _Symbol("note_4", (120, 102))]
    voice = [_Symbol("note_4", (30, 100)), *chord, _Symbol("note_4", (200, 100))]
    heads = [_head(x, 100) for x in (30, 124, 200)]
    white = [_head(98, 90), _head(98, 70), _head(20, 90), _head(240, 90)]
    placed = at_their_heads(voice, [voice[:1], chord, voice[3:]], [(60, 140)], heads, SPACE, white)
    seen = [each.image_coordinates for each in placed]
    assert seen == [(30, 100), (98, 90), (124, 100), (200, 100)]


def test_a_half_note_takes_no_white_head_beyond_the_notes_beside_it():
    notes = [("note_4", (102, 100)), ("note_2.", (170, 90)), ("note_4", (198, 100))]
    heads = [_head(100, 100), _head(200, 100)]
    assert _seen(notes, heads, [_head(60, 90), _head(240, 90)])[1] == (170, 90)


def test_long_notes_in_a_row_take_the_white_heads_in_their_order():
    notes = [("note_2", (150, 90)), ("note_1", (180, 90)), ("note_2", (330, 90))]
    white = [_head(120, 90), _head(220, 90), _head(320, 90)]
    assert [x for x, _y in _seen(notes, [], white)] == [120, 220, 320]


def test_a_half_note_seen_far_off_takes_the_one_white_head_between_its_neighbours():
    notes = [("note_4", (100, 100)), ("note_2", (165, 90)), ("note_4", (400, 100))]
    heads = [_head(100, 100), _head(400, 100)]
    assert _seen(notes, heads, [_head(260, 90)])[1] == (260, 90)


def test_the_heads_of_another_staff_stand_between_no_two_notes_of_this_one():
    notes = [("note_4", (100, 100)), ("note_4", (120, 90)), ("note_4", (400, 100))]
    heads = [_head(100, 100), _head(260, 90), _head(400, 100), _head(180, 330), _head(330, 330)]
    assert _seen(notes, heads, [])[1] == (260, 90)


def test_a_quarter_note_takes_no_white_head_nor_a_half_note_a_filled_one():
    assert _seen([("note_4", (100, 100))], [], [_head(120, 100)]) == [(100, 100)]
    assert _seen([("note_2", (100, 100))], [_head(120, 100)], []) == [(100, 100)]


def test_a_single_note_seen_far_off_takes_the_one_head_left_between_its_neighbours():
    heads = [_head(x, 100) for x in (100, 180, 260)]
    seen = [[(102.0, 100.0)], [(110.0, 100.0)], [(258.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]


def test_heights_tell_the_notes_of_a_run_that_was_seen_bunched():
    """A run up a scale, as homr saw one: the third note nearer to the second one's head."""
    heads = [_head(100, 118), _head(159, 108), _head(214, 97), _head(270, 87), _head(328, 77)]
    seen = [[(78.0, 121.0)], [(91.0, 111.0)], [(175.0, 100.0)], [(268.0, 90.0)], [(312.0, 80.0)]]
    assert heads_of(seen, heads, 20.75) == [[head] for head in heads]


def test_a_note_seen_near_the_head_before_its_own_takes_the_one_at_its_height():
    """The last of a run, seen three spaces from its head, with a rest's blot after it."""
    heads = [_head(100, 122), _head(153, 113), _head(206, 102), _head(263, 379)]
    seen = [[(83.0, 124.0)], [(138.0, 114.0)], [(148.0, 103.0)]]
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads[:3]]


def test_a_note_whose_head_was_missed_takes_no_other():
    """Two notes and one head between two that are sure: which of them it is, nothing says."""
    heads = [_head(x, 100) for x in (100, 210, 300)]
    seen = [[(100.0, 100.0)], [(150.0, 100.0)], [(152.0, 100.0)], [(300.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [None], [heads[2]]]


def test_where_homr_is_far_off_all_along_the_heights_and_the_order_tell():
    """On a coarse picture the notes were seen up to nine spaces before their heads."""
    heights = [100, 90, 80, 100, 110, 90, 100]
    heads = [_head(100 + 90 * at, y) for at, y in enumerate(heights)]
    seen = [[(100.0 + 60 * at, float(y))] for at, y in enumerate(heights)]
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]
    seen[4] = [(340.0, 80.0)]  # read as another note, it is there all the same
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]


def test_far_off_too_a_head_no_note_was_read_at_is_left():
    """The heights tell which it is, and of two as high the one that is further off."""
    heights = [100, 90, 80, 80, 100, 110, 90, 100]
    heads = [_head(100 + 90 * at, y) for at, y in enumerate(heights)]
    for missed in (3, 5):
        left = [at for at in range(len(heads)) if at != missed]
        seen = [[(100.0 + 60 * at, float(heights[at]))] for at in left]
        assert heads_of(seen, heads, SPACE) == [[heads[at]] for at in left]


def test_one_note_more_at_its_own_head_tells_where_every_note_has_one():
    """The last was seen past the head before its own."""
    heads = [_head(x, y) for x, y in ((100, 100), (190, 80), (280, 90))]
    seen = [[(100.0, 100.0)], [(150.0, 80.0)], [(180.0, 90.0)]]
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]


def _a_step_too_high(x):
    """Four heads going down, and the notes homr read at them, each a step higher."""
    heads = [_head(x + 40 * at, 80 + 10 * at) for at in range(4)]
    return heads, [[(float(x + 40 * at), 90.0 + 10 * at)] for at in range(4)]


def test_notes_read_a_step_off_stay_where_they_were_seen():
    """In their order three would have heads of their own pitch, and the fourth none."""
    heads, seen = _a_step_too_high(100)
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]


def test_each_stretch_of_a_line_goes_by_the_order_or_by_the_places():
    heights = [100, 90, 80, 100, 110, 90, 100]
    heads = [_head(100 + 90 * at, y) for at, y in enumerate(heights)]
    seen = [[(100.0 + 60 * at, float(y))] for at, y in enumerate(heights)]
    between = _head(760, 60)
    others, stepped = _a_step_too_high(880)
    seen += [[(760.0, 60.0)], *stepped]
    heads += [between, *others]
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]


def test_in_their_order_too_notes_are_not_half_a_line_from_their_heads():
    heads = [_head(400, 100), _head(440, 90)]
    assert heads_of([[(100.0, 100.0)], [(140.0, 90.0)]], heads, SPACE) == [[None], [None]]


def test_a_note_of_another_voice_a_step_away_has_its_own_head_beside_the_chords():
    """Two voices a step apart do not stand over each other."""
    under, step, over = _head(96, 110), _head(120, 100), _head(120, 60)
    seen = [[(116.0, 60.0), (116.0, 110.0)]]
    assert heads_of(seen, [under, step, over], SPACE) == [[over, under]]
    assert heads_of(seen, [step, over], SPACE) == [[over, step]]
    for other in (_head(80, 110), _head(96, 80)):  # too far, or at another height
        assert heads_of(seen, [other, step, over], SPACE) == [[over, step]]


def test_a_head_beside_a_chord_that_is_another_notes_stays_that_ones():
    under, step, over = _head(96, 110), _head(120, 100), _head(120, 60)
    seen = [[(94.0, 110.0)], [(118.0, 60.0), (118.0, 110.0)]]
    assert heads_of(seen, [under, step, over], SPACE) == [[under], [over, step]]


def test_a_step_up_or_down_tells_more_than_a_space_along():
    heads = [_head(100, 100), _head(130, 90)]
    assert heads_of([[(104.0, 90.0)]], heads, SPACE) == [[heads[1]]]


def test_the_last_note_seen_at_the_head_before_its_own_takes_the_one_left():
    heads = [_head(100, 100), _head(160, 100)]
    assert heads_of([[(100.0, 100.0)], [(102.0, 100.0)]], heads, SPACE) == [[heads[0]], [heads[1]]]


def test_a_white_note_at_another_height_leaves_a_far_head_to_the_note_beside_it():
    heads = [_head(x, 100) for x in (100, 210, 300)]
    seen = [[(100.0, 100.0)], [(150.0, 80.0)], [(152.0, 100.0)], [(300.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [heads[1]], [heads[2]]]


def test_a_white_note_takes_no_blot_at_another_height():
    heads = [_head(100, 100), _head(180, 160), _head(260, 100)]
    seen = [[(100.0, 100.0)], [(182.0, 100.0)], [(260.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [heads[2]]]


def _hands(*notes: tuple[str, str, tuple[float, float]]) -> list[tuple[float, float] | None]:
    """Where notes are seen at last that homr has begin one by one, each with its hand."""
    heads = [_head(x, 100) for x in (100, 160, 220, 280)] + [_head(x, 300) for x in (100, 190, 280)]
    voice = [_Symbol(rhythm, place, position=hand) for hand, rhythm, place in notes]
    chords = [[symbol] for symbol in voice]
    placed = at_their_heads(voice, chords, [(60, 420)], heads, SPACE)
    return [each.image_coordinates for each in placed]


def test_a_note_out_of_step_with_the_other_hand_takes_the_head_left_in_its_own():
    """homr has the lower note before the upper two, where the page has it between them."""
    seen = _hands(
        ("upper", "note_8", (100, 100)),
        ("lower", "note_4", (100, 300)),
        ("lower", "note_4", (150, 300)),
        ("upper", "note_8", (200, 100)),
        ("upper", "note_8", (225, 100)),
        ("upper", "note_8", (280, 100)),
        ("lower", "note_4", (280, 300)),
    )
    assert seen == [
        (100, 100),
        (100, 300),
        (190, 300),
        (160, 100),
        (220, 100),
        (280, 100),
        (280, 300),
    ]


def test_a_note_takes_no_head_beyond_its_own_voice_or_at_another_height():
    before = ("upper", "note_8", (160, 100))
    assert _hands(before, ("upper", "note_8", (170, 180)))[1] == (170, 180)
    assert _hands(("lower", "note_4", (190, 300)), ("lower", "note_4", (194, 300)))[0] != (280, 300)


def test_each_note_of_a_chord_takes_a_head_of_its_own():
    """homr took the third over the lowest note for a second: both are nearest to one head."""
    heads = [_head(100, 140), _head(100, 120), _head(100, 100)]
    seen = [[(100.0, 140.0), (100.0, 130.0), (100.0, 118.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0], heads[1], heads[2]]]


def test_a_unison_of_two_voices_is_one_head():
    head = _head(100, 140)
    assert heads_of([[(100.0, 140.0), (101.0, 141.0)]], [head], SPACE) == [[head, head]]


def test_a_note_left_without_a_head_in_its_chord_has_none():
    head = _head(100, 140)
    assert heads_of([[(100.0, 140.0), (100.0, 120.0)]], [head], SPACE) == [[head, None]]


def test_a_chord_with_a_second_is_one_whatever_is_over_it():
    """The head over the second's right one is as far along the line, and touches neither."""
    low, high, top, after = (87, 131, 110, 149), (110, 121, 133, 139), (110, 81, 133, 99), 160
    assert columns_of([low, top, high, _head(after, 140)], SPACE)[0] == [low, top, high]


def test_two_heads_side_by_side_are_one_chord():
    """A second, one head on each side of the stem, then the next note."""
    low, high, after = (87, 131, 110, 149), (110, 121, 133, 139), _head(160, 140)
    seen = [[(104.0, 140.0), (104.0, 130.0)], [(158.0, 140.0)]]
    assert heads_of(seen, [low, high, after], SPACE) == [[low, high], [after]]


def test_a_grace_note_takes_no_head_for_its_own_is_too_small_to_be_among_them():
    """homr missed the note at 200 and saw a grace note, printed after the bar line, near it."""
    notes = [("note_16", (100, 100)), ("note_8G", (212, 96)), ("note_16", (300, 100))]
    heads = [_head(100, 100), _head(200, 100), _head(300, 100)]
    assert _seen(notes, heads, []) == [(100, 100), (212, 96), (300, 100)]
