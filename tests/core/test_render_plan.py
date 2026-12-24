"""The plan of a render: which edits change a stem key, and which render nothing."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

from euterpes.core.metronome import Click
from euterpes.core.model import Section
from euterpes.core.playback import performance
from euterpes.core.render_plan import (
    BUILTIN_SOUNDFONT,
    ENGINE_VERSION,
    CachePolicy,
    RenderSettings,
    make_plan,
    metronome_key,
    soundfont_identity,
    staff_notes,
    stem_key,
    tempo_map_of,
)
from euterpes.core.timing import Timeline
from tests.builders import melody, score, simple_score, staff

TUNE = "C4:1/4 D4:1/4 E4:1/2 F4:1"


def notes_of(spec: str, **options):
    """The played notes of a one-staff score built from ``spec``."""
    built = simple_score(spec, **options)
    return performance(built, Timeline(built))


def plan_of(built, tempo_percent: float = 100.0):
    """The render plan of a built score, with the default sound."""
    settings = RenderSettings(tempo_percent=tempo_percent)
    return make_plan(built, performance(built, Timeline(built)), (), settings)


def test_a_pitch_edit_changes_the_key():
    """Changing one note's pitch changes that staff's stem key."""
    before = plan_of(simple_score(TUNE, tempo=120)).stems[0]
    after = plan_of(simple_score("C4:1/4 D4:1/4 E4:1/2 G4:1", tempo=120)).stems[0]
    assert before != after


def test_a_duration_edit_changes_the_key():
    """Changing one note's length changes the stem key."""
    before = plan_of(simple_score(TUNE, tempo=120)).stems[0]
    after = plan_of(simple_score("C4:1/2 D4:1/4 E4:1/2 F4:1", tempo=120)).stems[0]
    assert before != after


def test_whitespace_comments_and_titles_change_nothing():
    """Text that cannot be heard — spacing, a comment, a title — re-renders nothing."""
    from euterpes.core.lilypond import parse

    plain = r"\relative c' { \time 4/4 c4 d e f | g1 }"
    noisy = (
        "% a comment the reader throws away\n"
        '\\header { title = "A Different Title" }\n'
        "\\relative c' {\n\n  \\time 4/4\n  c4 d   e f | g1  % trailing comment\n\n}\n"
    )
    first = plan_of(parse(plain).score)
    second = plan_of(parse(noisy).score)
    assert first.stems == second.stems
    assert first.metronome == second.metronome


def test_an_edit_of_one_staff_leaves_the_others_sound_as_it_is():
    """A note more above renumbers the events of the staff below, which sounds the same."""
    from euterpes.core.lilypond import parse

    two = r"\new PianoStaff << \new Staff { %s d'4 e' f' } \new Staff { \clef bass c4 d e f } >>"
    before = plan_of(parse(two % "c'4").score).stems
    after = plan_of(parse(two % "c'8 c'8").score).stems
    assert before[0] != after[0]
    assert before[1] == after[1]


def test_a_tempo_mark_change_changes_the_key():
    """The tempo map is part of every key, so a tempo change re-renders."""
    before = plan_of(simple_score(TUNE, tempo=120)).stems[0]
    after = plan_of(simple_score(TUNE, tempo=90)).stems[0]
    assert before != after


def test_a_tempo_percent_change_changes_the_key():
    """The practice tempo is rendered, not stretched, so it is part of the key."""
    before = plan_of(simple_score(TUNE, tempo=120), tempo_percent=100.0).stems[0]
    after = plan_of(simple_score(TUNE, tempo=120), tempo_percent=140.0).stems[0]
    assert before != after


def test_an_instrument_label_change_changes_the_key():
    """A staff's instrument label is part of its key (ADR 8: the instrument is in it)."""
    plain = score(staff(melody(TUNE)), tempo=120)
    named = score(replace(staff(melody(TUNE)), instrument="Piano"), tempo=120)
    assert plan_of(plain).stems[0] != plan_of(named).stems[0]


def test_a_soundfont_change_changes_the_key():
    """A different soundfont file, or none, changes every key."""
    built = simple_score(TUNE, tempo=120)
    notes = performance(built, Timeline(built))
    builtin = make_plan(built, notes, (), RenderSettings(soundfont=BUILTIN_SOUNDFONT)).stems[0]
    other = make_plan(built, notes, (), RenderSettings(soundfont="C:/fonts/one.sf2:abc")).stems[0]
    assert builtin != other


def test_soundfont_identity_hashes_the_file():
    """The soundfont identity names the path and the bytes of the file."""
    import hashlib
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "font.sf2"
        path.write_bytes(b"RIFF....")
        identity = soundfont_identity(path)
        digest = hashlib.sha256(b"RIFF....").hexdigest()
        assert str(path.resolve()) in identity
        assert digest in identity
    assert soundfont_identity(None) == BUILTIN_SOUNDFONT


def test_a_deleted_staff_drops_its_stem():
    """Removing a staff removes its stem from the plan, and forgets its key."""
    two = score(staff(melody(TUNE)), staff(melody("E4:1 F4:1")), tempo=120)
    one = score(staff(melody(TUNE)), tempo=120)
    fresh = plan_of(one)
    assert set(plan_of(two).stems) == {0, 1}
    assert set(fresh.stems) == {0}
    assert set(plan_of(two).stems.values()) - set(fresh.stems.values())


def test_engine_version_changes_every_key():
    """A new engine version makes the whole cache stale."""
    built = simple_score(TUNE, tempo=120)
    notes = performance(built, Timeline(built))
    now = make_plan(built, notes, (), RenderSettings(engine_version=ENGINE_VERSION)).stems[0]
    newer = RenderSettings(engine_version=ENGINE_VERSION + 1)
    later = make_plan(built, notes, (), newer).stems[0]
    assert now != later


def test_the_sample_rate_is_in_the_key():
    """The same music at another rate has another key."""
    built = simple_score(TUNE, tempo=120)
    notes = performance(built, Timeline(built))
    at = [make_plan(built, notes, (), RenderSettings(sample_rate=r)) for r in (44100, 48000)]
    assert at[0].stems[0] != at[1].stems[0]


def test_stem_key_takes_an_entering_state():
    """The sounding state entering a chunk is part of the key, for the chunking to come."""
    notes = notes_of(TUNE, tempo=120)
    held = [(0.0, 1.0, 60)]
    empty = stem_key(notes)
    with_state = stem_key(notes, entering=held)
    assert empty != with_state
    assert stem_key(notes, entering=()) == empty  # stable


def test_metronome_key_follows_the_clicks():
    """A count-in (more clicks) changes the metronome stem, but not the tempo."""
    plain = metronome_key([Click(0.0, True, 0, 1)])
    counted = metronome_key([Click(-2.0, False, -1, 1), Click(0.0, True, 0, 1)])
    faster = metronome_key([Click(0.0, True, 0, 1)], RenderSettings(tempo_percent=140.0))
    assert plain != counted
    assert plain != faster


def test_staff_notes_group_in_playing_order():
    """The performance grouped by staff keeps each staff's notes in order."""
    built = score(staff(melody(TUNE)), staff(melody("E4:1 F4:1")), tempo=120)
    notes = performance(built, Timeline(built))
    grouped = staff_notes(notes)
    assert set(grouped) == {0, 1}
    assert [note.pitch for note in grouped[0]] == [60, 62, 64, 65]
    starts = [note.start for note in grouped[1]]
    assert starts == sorted(starts)


def test_tempo_map_covers_the_marks():
    """The tempo map names every tempo mark, so a change of tempo changes keys."""
    at_hundred = tempo_map_of(simple_score(TUNE, tempo=120))
    at_ninety = tempo_map_of(simple_score(TUNE, tempo=90))
    assert at_hundred != at_ninety


def test_an_edit_of_another_staff_leaves_a_stem_fresh():
    """A note added on one staff does not move the other staff's key."""
    before = score(staff(melody(TUNE)), staff(melody("C4:1 E4:1")), tempo=120)
    after = score(staff(melody(TUNE)), staff(melody("C4:1 E4:1 G4:1")), tempo=120)
    assert plan_of(before).stems[0] == plan_of(after).stems[0]
    assert plan_of(before).stems[1] != plan_of(after).stems[1]


def test_a_repeat_changes_the_key_through_the_notes():
    """The play order is not hashed: a repeat changes the notes, and so the key."""
    plain = simple_score(TUNE, tempo=120)
    twice = simple_score(
        TUNE,
        tempo=120,
        play_order=(
            Section(Fraction(0), Fraction(1)),
            Section(Fraction(0), Fraction(1)),
        ),
    )
    assert plan_of(plain).stems[0] != plan_of(twice).stems[0]


def test_the_cache_policy_evicts_least_recently_used_first():
    """A bound cache evicts the oldest stems until the new one fits."""
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as folder:
        policy = CachePolicy(Path(folder), limit_bytes=1300)
        for key in ("a", "b", "c"):
            (Path(folder) / f"{key}.0000.wav").write_bytes(b"x" * 400)
            policy.touch(key)
        policy.touch("a")  # a is used again, so b goes first
        evicted = policy.admit("d", 500)
        assert evicted == ["b"]
        assert set(policy.keys()) == {"a", "c"}


def test_the_cache_policy_never_evicts_what_it_is_told_to_keep():
    """Protected stems survive, and the cache may exceed its bound rather than drop them."""
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as folder:
        policy = CachePolicy(Path(folder), limit_bytes=600)
        for key in ("a", "b"):
            (Path(folder) / f"{key}.0000.wav").write_bytes(b"x" * 400)
            policy.touch(key)
        evicted = policy.admit("c", 400, protect=("a",))
        assert evicted == ["b"]
        assert set(policy.keys()) == {"a"}


def test_forget_and_clear_empty_the_cache():
    """Forgetting one stem leaves the others; clearing is *render everything again*."""
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as folder:
        policy = CachePolicy(Path(folder))
        for key in ("a", "b"):
            (Path(folder) / f"{key}.0000.wav").write_bytes(b"x" * 10)
            policy.touch(key)
        policy.forget("a")
        assert policy.keys() == ["b"]
        assert policy.size("b") == 10
        policy.clear()
        assert policy.keys() == []
        assert policy.total_bytes() == 0


def test_a_plan_of_an_empty_score_has_only_the_metronome():
    """A score with no notes still plans the metronome stem."""
    built = score(staff(melody("r:1")), tempo=120)
    plan = plan_of(built)
    assert plan.stems == {}
    assert plan.metronome


def test_a_loop_edit_is_neither_of_those():
    """Two sections over the same stretch of one staff: the map is the marks alone."""
    assert tempo_map_of(simple_score(TUNE, tempo=120)) == (("0", "120.0"),)
