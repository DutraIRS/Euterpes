"""The benchmark's two sets, their reading and the comparisons of notes and marks."""

import json
from collections import Counter
from types import SimpleNamespace

import pytest

from euterpes.core.lilypond import parse
from euterpes.services.importing import Imported
from tools.accuracy import omr_accuracy

TRAINING = "train/pdf/training"
HELD_OUT = "test/pdf/held-out"
"""The two pieces of the small benchmark of these tests, each in the folder of its set and kind."""


def _define(tmp_path, monkeypatch, train=("training",), test=("held-out",)):
    """Make the benchmark's definition the one of these tests: PDF pieces only."""
    sets = {"train": {"pdf": list(train)}, "test": {"pdf": list(test)}}
    file = tmp_path / "benchmark.json"
    file.write_text(json.dumps(sets), encoding="utf-8")
    monkeypatch.setattr(omr_accuracy, "BENCHMARK_FILE", file)


def _corpus(tmp_path, monkeypatch):
    root = tmp_path / "corpus"
    for piece in (TRAINING, HELD_OUT):
        folder = root / piece
        folder.mkdir(parents=True)
        (folder / f"{folder.name}.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
        (folder / f"{folder.name}-a4.pdf").write_bytes(b"PDF")
    _define(tmp_path, monkeypatch)
    return root


def test_lengths_include_dots_and_tuplets():
    truth = parse(r"{ c'4. \tuplet 3/2 { d'8 e'8 f'8 } }").score
    read = parse(r"{ c'4 \tuplet 3/2 { d'8 e'8 f'8 } }").score
    assert omr_accuracy.matched(
        omr_accuracy.notes(truth, False), omr_accuracy.notes(read, False)
    ) == (4, 4)
    assert omr_accuracy.matched(
        omr_accuracy.notes(truth, True), omr_accuracy.notes(read, True)
    ) == (3, 4)
    plain = parse(r"{ c'4. d'8 e'8 f'8 }").score
    assert omr_accuracy.matched(
        omr_accuracy.notes(truth, True), omr_accuracy.notes(plain, True)
    ) == (1, 4)


def test_a_page_without_bar_lines_is_scored_as_one_bar():
    source = r"\layout { \context { \Score \hide BarLine } } { \time 3/4 c'4 d' e' f' g' a' }"
    assert omr_accuracy.hides_bar_lines(source)
    assert not omr_accuracy.hides_bar_lines(r"{ c'4 \bar " "|." " }")
    truth = omr_accuracy.notes(parse(source).score, True)
    read = omr_accuracy.notes(parse(r"{ \time 6/4 c'4 d' e' f' g' a' }").score, True)
    assert omr_accuracy.matched(truth, read) == (3, 6)  # one long bar meets only one
    whole = omr_accuracy.matched(
        omr_accuracy.as_whole(truth, True), omr_accuracy.as_whole(read, True)
    )
    assert whole == (6, 6)


def test_lines_and_bar_lines_are_counted_by_the_bar():
    source = (
        r"{ \time 2/4 \repeat volta 2 { c'4 d' | e' f' } \break g' a' \bar "
        '"||"'
        r" b' c'' \bar "
        '"|."'
        " }"
    )
    score = parse(source).score
    assert omr_accuracy.marks(score, "line") == [{"break": 1}, {}, {"break": 1}, {}]
    assert omr_accuracy.marks(score, "barline") == [{}, {":|.": 1}, {"||": 1}, {"|.": 1}]


def test_default_recognises_only_training_pdfs(tmp_path, monkeypatch, capsys):
    from euterpes import cli_tools

    root = _corpus(tmp_path, monkeypatch)
    seen = []

    class Engine:
        def read(self, path):
            seen.append(path.name)
            return Imported((r"{ c'4 e'4 }",), path.stem)

    monkeypatch.setattr(cli_tools, "importer", Engine)
    assert omr_accuracy.main(root) == 0
    assert seen == ["training-a4.pdf"]
    report = capsys.readouterr().out
    assert "training" in report and "held-out" not in report
    assert "pitch and length recall 50.0%" in report
    assert "unmatched read notes 1" in report
    assert not (root / TRAINING / "training.read.ly").exists()


def test_cached_read_and_missing_files_are_explicit(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    assert omr_accuracy.main(root, set_name="test", cached=True) == 1
    assert "test pdf 001: " in capsys.readouterr().err
    (root / HELD_OUT / "held-out.read.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
    assert omr_accuracy.main(root, set_name="test", cached=True) == 0
    assert "100.0%" in capsys.readouterr().out


def test_no_piece_of_the_closed_set_is_named_and_its_misses_are_not_listed(
    tmp_path, monkeypatch, capsys
):
    root = _corpus(tmp_path, monkeypatch)
    (root / HELD_OUT / "held-out.read.ly").write_text(r"{ c'4 e'4 }", encoding="utf-8")
    as_json = tmp_path / "result.json"
    assert omr_accuracy.main(root, set_name="test", cached=True, as_json=as_json) == 0
    said = capsys.readouterr()
    assert "held-out" not in said.out + said.err + as_json.read_text(encoding="utf-8")
    assert "test pdf 001" in said.out
    assert omr_accuracy.main(root, set_name="test", cached=True, misses_of="note") == 1
    said = capsys.readouterr()
    assert "closed" in said.err and "held-out" not in said.out + said.err
    (root / "test" / "pdf" / "stray").mkdir()
    assert omr_accuracy.main(root, set_name="test", cached=True) == 1
    said = capsys.readouterr()
    assert "unlisted 1" in said.err and "stray" not in said.err


def test_each_kind_of_a_set_is_read_from_its_own_folder(tmp_path, monkeypatch, capsys):
    root = tmp_path / "benchmark"
    for kind, name in (("scans", "page"), ("synthetic", "made"), ("pdf", "printed")):
        folder = root / "train" / kind / name
        folder.mkdir(parents=True)
        (folder / f"{name}.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
        (folder / f"{name}.read.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
    sets = {
        "train": {"scans": ["page"], "synthetic": ["made"], "pdf": ["printed"]},
        "test": {"scans": [], "synthetic": [], "pdf": []},
    }
    file = tmp_path / "benchmark.json"
    file.write_text(json.dumps(sets), encoding="utf-8")
    monkeypatch.setattr(omr_accuracy, "BENCHMARK_FILE", file)
    for kind, name in (("scans", "page"), ("synthetic", "made"), ("pdf", "printed")):
        assert omr_accuracy.main(root, cached=True, kind=kind) == 0
        report = capsys.readouterr().out
        assert f"kind: {kind}" in report and name in report


def test_rejects_malformed_scores_instead_of_scoring_recovery(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    read_file = root / TRAINING / "training.read.ly"
    read_file.write_text(r"{ c'4 d'4", encoding="utf-8")
    assert omr_accuracy.main(root, cached=True) == 1
    assert "recognised score: A brace is not closed" in capsys.readouterr().err

    read_file.write_text(r"{ c'4 d'4 }", encoding="utf-8")
    (root / TRAINING / "training.ly").write_text(r"{ c'4 d'4", encoding="utf-8")
    assert omr_accuracy.main(root, cached=True) == 1
    assert "reference: A brace is not closed" in capsys.readouterr().err


def test_a_read_file_holding_two_scores_counts_their_bars_in_turn():
    read = omr_accuracy.parse_read(
        r"\score { { \time 2/4 c'4 d'4 | e'4 f'4 } }"
        r' \markup \fill-line { \bold "N. 2." }'
        r" \score { { \time 2/4 g'4 a'4 } }"
    )
    assert len(read.scores) == 2 and read.staves == 1
    assert [sorted(bar) for bar in read.bars(lambda s: omr_accuracy.notes(s, False))] == [
        [(60, 0), (62, 0)],
        [(64, 0), (65, 0)],
        [(67, 0), (69, 0)],
    ]


def test_a_page_may_show_the_end_of_one_score_and_the_start_of_the_next(tmp_path, capsys):
    root = tmp_path / "corpus"
    (root / "scores").mkdir(parents=True)  # no scores.ly: not a piece, passed by
    (root / "scores" / "first.ly").write_text(
        r"{ \time 2/4 c'4 d'4 | e'4 f'4 | g'4 a'4 }", encoding="utf-8"
    )
    (root / "scores" / "second.ly").write_text(r"{ \time 2/4 b'4 c''4 | d''4 e''4 }", "utf-8")
    page = root / "page"
    page.mkdir()
    (page / "page.truth.json").write_text(
        json.dumps([{"ly": "../scores/first.ly", "bars": [2, 3]}, {"ly": "../scores/second.ly"}]),
        encoding="utf-8",
    )
    (page / "page.read.ly").write_text(
        r"{ \time 2/4 e'4 f'4 | g'4 a'4 | b'4 c''4 | d''4 e''4 }", encoding="utf-8"
    )
    assert omr_accuracy.main(root, cached=True, corpus=True) == 0
    report = capsys.readouterr().out
    assert "page " in report and "scores" not in report
    assert "pitch and length recall 100.0%" in report and "unmatched read notes 0" in report

    (page / "page.truth.json").write_text(json.dumps([{"bars": [1, 2]}]), encoding="utf-8")
    assert omr_accuracy.main(root, cached=True, corpus=True) == 1
    assert "must name its 'ly' file" in capsys.readouterr().err


def test_rejects_a_folder_that_does_not_hold_just_the_pieces_listed(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    (root / "train" / "pdf" / "unlisted").mkdir()
    assert omr_accuracy.main(root, cached=True) == 1
    assert "unlisted ['unlisted']" in capsys.readouterr().err


def test_rejects_a_piece_in_both_sets_and_embedded_scores(tmp_path, monkeypatch, capsys):
    from euterpes import cli_tools

    root = _corpus(tmp_path, monkeypatch)
    assert omr_accuracy.main(root, selected=["held-out"]) == 1
    assert "not in the train set's pdf" in capsys.readouterr().err

    class Engine:
        def read(self, path):
            return Imported((r"{ c'4 d'4 }",), path.stem, exact=True)

    monkeypatch.setattr(cli_tools, "importer", Engine)
    assert omr_accuracy.main(root) == 1
    assert "recognition was bypassed" in capsys.readouterr().err

    _define(tmp_path, monkeypatch, test=("training", "held-out"))
    assert omr_accuracy.main(root, cached=True) == 1
    assert "distinct" in capsys.readouterr().err


def test_the_truth_of_a_file_with_two_scores_holds_both(tmp_path):
    piece = tmp_path / "duet"
    piece.mkdir()
    text = r"\score { { c'4 d' e' f' } } \score { { g'1 } }"
    (piece / "duet.ly").write_text(text, encoding="utf-8")
    truth = omr_accuracy.truth_of(piece)
    assert len(truth.bars(lambda score: omr_accuracy.notes(score, False))) == 2


def test_a_slashed_note_counts_as_the_notes_it_is_struck_as():
    slashed = omr_accuracy.parse_score("{ c'4.:8 }", "slashed")
    written_out = omr_accuracy.parse_score("{ c'8 c' c' }", "written out")
    assert omr_accuracy.notes(slashed, True) == omr_accuracy.notes(written_out, True)


def test_bars_are_lined_up_past_a_missed_bar():
    truth = [Counter({60: 1}), Counter({62: 1}), Counter({64: 1})]
    read = [Counter({60: 1}), Counter({64: 1})]
    assert omr_accuracy.lined_up(truth, read) == {0: 0, 2: 1}


def test_misses_name_the_bar_the_kind_and_the_mark():
    truth = parse(r"{ c'4-. d'4-> e'4 f'4 | g'4-. a'4 b'4 c''4 }").score
    read = parse(r"{ c'4-. d'4 e'4 f'4 | g'4-- a'4 b'4 c''4 }").score
    found = omr_accuracy.misses(
        omr_accuracy.Truth(((truth, slice(None)),), False),
        omr_accuracy.Read((read,)),
        "piece",
        ("articulation",),
    )
    assert found == [
        omr_accuracy.Miss("piece", "articulation", 1, "missed", "accent", 1),
        omr_accuracy.Miss("piece", "articulation", 2, "missed", "staccato", 1),
        omr_accuracy.Miss("piece", "articulation", 2, "invented", "tenuto", 1),
    ]


def test_a_wrong_length_is_a_note_missed_and_a_note_invented():
    truth = parse(r"{ c'4 d'4 e'2 }").score
    read = parse(r"{ c'4 d'8 r8 e'2 }").score
    found = omr_accuracy.misses(
        omr_accuracy.Truth(((truth, slice(None)),), False),
        omr_accuracy.Read((read,)),
        "piece",
        ("note",),
    )
    assert found == [
        omr_accuracy.Miss("piece", "note", 1, "missed", "62:1/4", 1),
        omr_accuracy.Miss("piece", "note", 1, "invented", "62:1/8", 1),
    ]


def test_a_read_bar_matched_with_no_true_bar_is_all_invented():
    truth = parse(r"{ c'4 d' e' f' }").score
    read = parse(r"{ c'4 d' e' f' | g'4-. a' b' c'' }").score
    found = omr_accuracy.misses(
        omr_accuracy.Truth(((truth, slice(None)),), False),
        omr_accuracy.Read((read,)),
        "piece",
        ("articulation",),
    )
    assert found == [omr_accuracy.Miss("piece", "articulation", 0, "invented", "staccato", 1)]


def test_misses_of_one_saved_read_are_printed_bar_by_bar(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    (root / TRAINING / "training.read.ly").write_text(r"{ c'4-. d'4 }", encoding="utf-8")
    assert omr_accuracy.main(root, "train", cached=True, misses_of="articulation") == 0
    assert "bar 1 articulation invented staccato x1" in capsys.readouterr().out


def test_an_unknown_kind_of_miss_is_refused(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    assert omr_accuracy.main(root, "train", cached=True, misses_of="nonsense") == 1
    assert "unknown kind" in capsys.readouterr().err


def test_a_reading_is_kept_in_the_folder_named(tmp_path, monkeypatch):
    from euterpes import cli_tools

    root = _corpus(tmp_path, monkeypatch)

    class Engine:
        def read(self, path):
            return Imported((r"{ c'4 d'4 }",), path.stem)

    monkeypatch.setattr(cli_tools, "importer", Engine)
    assert omr_accuracy.main(root, reads=tmp_path / "kept") == 0
    assert (tmp_path / "kept" / "training.read.ly").read_text(encoding="utf-8") == r"{ c'4 d'4 }"
    assert (tmp_path / "kept" / "training.seconds.txt").exists()
    assert not (root / TRAINING / "training.read.ly").exists()


def test_kept_readings_are_scored_again_without_an_importer(tmp_path, monkeypatch, capsys):
    from euterpes import cli_tools

    root = _corpus(tmp_path, monkeypatch)
    kept = tmp_path / "kept"
    kept.mkdir()
    (kept / "training.read.ly").write_text(r"{ c'4 e'4 }", encoding="utf-8")
    (kept / "training.seconds.txt").write_text("12.5\n", encoding="utf-8")

    def raise_read_again():
        raise AssertionError("read again")

    monkeypatch.setattr(cli_tools, "importer", raise_read_again)
    assert omr_accuracy.main(root, "train", cached=True, reads=kept) == 0
    out = capsys.readouterr().out
    assert "12.5" in out and "50.0%" in out


def test_results_are_written_as_json(tmp_path, monkeypatch):
    from euterpes import cli_tools

    root = _corpus(tmp_path, monkeypatch)
    kept = tmp_path / "kept"
    kept.mkdir()
    (kept / "training.read.ly").write_text(r"{ c'4 e'4 }", encoding="utf-8")
    (kept / "training.seconds.txt").write_text("12.5\n", encoding="utf-8")

    def raise_read_again():
        raise AssertionError("read again")

    monkeypatch.setattr(cli_tools, "importer", raise_read_again)
    as_json = tmp_path / "out" / "result.json"
    assert omr_accuracy.main(root, "train", cached=True, reads=kept, as_json=as_json) == 0
    data = json.loads(as_json.read_text(encoding="utf-8"))
    assert (data["set"], data["kind"]) == ("train", "pdf")
    assert data["corpus"] is None
    assert data["source"] == "saved reads"
    assert len(data["pieces"]) == 1
    assert data["pieces"][0]["name"] == "training"
    assert data["pieces"][0]["notes"] == 2
    assert data["pieces"][0]["pitch"] == 1
    assert data["pieces"][0]["seconds"] == 12.5
    assert set(data["pieces"][0]["marks"]) == set(omr_accuracy.MARK_KINDS)
    assert data["all"] == {
        "notes": 2,
        "pitch": 1,
        "length": 1,
        "placed": 1,
        "extra": 1,
        "bars": {"bars": 1, "right_notes": 0, "right": 0, "edits": 1},
    }


def test_the_seconds_column_shows_a_dash_for_a_read_without_a_time(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    (root / TRAINING / "training.read.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
    assert omr_accuracy.main(root, cached=True) == 0
    out = capsys.readouterr().out
    line = next(line for line in out.splitlines() if line.startswith("training"))
    assert line.endswith("-")


def _pair(truth: str, read: str):
    return (
        omr_accuracy.Truth(((parse(truth).score, slice(None)),), False),
        omr_accuracy.Read((parse(read).score,)),
    )


def test_a_perfect_reading_has_every_bar_right_and_no_edits():
    truth, read = _pair(r"{ c'4-. d'4 e'4 f'4 | g'1 }", r"{ c'4-. d'4 e'4 f'4 | g'1 }")
    assert omr_accuracy.bars_scored(truth, read) == omr_accuracy.BarScore(
        bars=2, right_notes=2, right=2, edits=0
    )


def test_a_wrong_length_is_one_edit_and_spoils_the_bar():
    truth, read = _pair(r"{ c'4 d'4 e'2 | g'1 }", r"{ c'4 d'8 s8 e'2 | g'1 }")
    assert omr_accuracy.bars_scored(truth, read) == omr_accuracy.BarScore(
        bars=2, right_notes=1, right=1, edits=1
    )


def test_a_missed_mark_leaves_the_notes_right_but_not_the_bar():
    truth, read = _pair(r"{ c'4-. d'4 e'4 f'4 | g'1 }", r"{ c'4 d'4 e'4 f'4 | g'1 }")
    assert omr_accuracy.bars_scored(truth, read) == omr_accuracy.BarScore(
        bars=2, right_notes=2, right=1, edits=1
    )


def test_a_bar_read_that_is_not_written_costs_its_notes_as_edits():
    truth, read = _pair(r"{ c'4 d'4 e'4 f'4 }", r"{ c'4 d'4 e'4 f'4 | g'4 a'4 b'4 c''4 }")
    assert omr_accuracy.bars_scored(truth, read) == omr_accuracy.BarScore(
        bars=1, right_notes=1, right=1, edits=4
    )


def test_a_bar_not_read_is_not_right_and_costs_its_notes():
    truth, read = _pair(r"{ c'4 d'4 e'4 f'4 | g'4 a'4 b'4 c''4 }", r"{ c'4 d'4 e'4 f'4 }")
    assert omr_accuracy.bars_scored(truth, read) == omr_accuracy.BarScore(
        bars=2, right_notes=1, right=1, edits=4
    )


def test_the_bars_table_and_precision_are_printed(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    (root / TRAINING / "training.read.ly").write_text(r"{ c'4 e'4 }", encoding="utf-8")
    assert omr_accuracy.main(root, "train", cached=True) == 0
    out = capsys.readouterr().out
    assert any(line.startswith("bars") for line in out.splitlines())
    assert "edits/100" in out
    assert "precis." in out
    assert "note precision 50.0%" in out


def _in_all(source: str, kind: str) -> Counter:
    """Every mark of a kind in a score, whatever its bar."""
    return sum(omr_accuracy.marks(parse(source).score, kind), Counter())


def test_slurs_and_phrasing_slurs_are_counted_where_they_begin():
    assert _in_all(r"{ c'4( d'4) e'4\( f'4\) }", "slur") == Counter({"slur": 2})


def test_ties_are_counted_by_the_pitch_tied():
    assert _in_all(r"{ c'2~ c'2 | <e' g'>1~ | <e' g'>1 }", "tie") == Counter(
        {"60": 1, "64": 1, "67": 1}
    )


def test_a_tie_after_a_chord_is_counted_only_where_the_next_chord_has_the_note():
    r"""LilyPond ties what the two chords share and draws nothing at the other notes."""
    assert _in_all(r"{ <c' e'>2 ~ <e' g'>2 }", "tie") == Counter({"64": 1})
    assert _in_all(r"{ c'2 ~ d'2 }", "tie") == Counter({"60": 1})  # one tied alone stays


def test_a_bar_that_a_sign_cuts_in_two_is_counted_as_one_however_it_is_written():
    r"""One bar with the sign in it, two at a ``\break``, or two short ones: one page."""
    written = r"""{ \time 3/4 c'2. | d'2 \bar ":|." HERE e'4 | f'2. }"""
    ways = ("", r"\break", r"\partial 4")
    reads = [omr_accuracy.parse_read(written.replace("HERE", way)) for way in ways]
    kinds = {
        "place": lambda score: omr_accuracy.notes(score, True, placed=True),
        "barline": lambda score: omr_accuracy.marks(score, "barline"),
    }
    for of in kinds.values():
        first, *others = [read.bars(of) for read in reads]
        assert len(first) == 3
        assert all(other == first for other in others)
    assert reads[0].bars(kinds["barline"])[1] == Counter({":|.": 1})


def test_a_tuplet_is_counted_once_by_its_figure():
    assert _in_all(
        r"{ \tuplet 3/2 { c'8 d'8 e'8 } \tuplet 3/2 { c'8 d'8 e'8 } f'2 }", "tuplet"
    ) == Counter({"3": 2})


def test_clefs_are_counted_on_every_staff_and_at_every_change():
    assert _in_all(r"{ \clef treble c'2 \clef bass c2 }", "clef") == Counter(
        {"treble": 1, "bass": 1}
    )


def test_a_key_signature_on_two_staves_is_one_mark():
    source = r"<< \new Staff { \key g \major c'1 } \new Staff { \key g \major c1 } >>"
    assert _in_all(source, "key") == Counter({"1": 1})


def test_time_signatures_are_counted_where_they_change():
    assert _in_all(r"{ \time 3/4 c'2. \time 2/4 c'2 }", "time") == Counter({"3/4": 1, "2/4": 1})


def test_bars_that_only_change_their_length_print_no_time_signature_to_count():
    source = r"{ \time 3/8 c'4. \set Timing.measureLength = #1/4 c'4 c'4 }"
    assert _in_all(source, "time") == Counter({"3/8": 1})


def test_lyrics_are_counted_by_the_syllable():
    source = (
        r"""<< \new Voice = "v" { c'4 d'4 e'2 }"""
        r""" \new Lyrics \lyricsto "v" { One two three } >>"""
    )
    assert _in_all(source, "lyric") == Counter({"one": 1, "two": 1, "three": 1})


def test_an_octave_sign_is_counted_where_it_begins():
    assert _in_all(r"{ c'4 \ottava #1 d''4 e''4 \ottava #0 f'4 }", "ottava") == Counter({"1": 1})


def test_an_octave_sign_over_two_voices_is_counted_once():
    voices = r"<< { d''4 e''4 } \\ { c''4 s4 } >>"
    source = rf"{{ \ottava #1 {voices} \ottava #0 f'2 }}"
    assert _in_all(source, "ottava") == Counter({"1": 1})


def test_beams_are_counted_by_the_notes_they_join():
    assert _in_all(r"{ c'8 d'8 e'8 f'8 g'4 a'4 }", "beam") == Counter({"4": 1})


def test_a_beam_over_two_staves_is_counted_once():
    source = (
        r"""<< \new Staff = "up" { c''8[ d'' \change Staff = "down" e' f'] c'2 }"""
        r""" \new Staff = "down" { \clef bass s1 } >>"""
    )
    assert _in_all(source, "beam") == Counter({"4": 1})


def test_the_marks_table_is_printed_in_blocks(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    (root / TRAINING / "training.read.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
    assert omr_accuracy.main(root, "train", cached=True) == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    with_articulation = [line for line in lines if "articulation" in line]
    with_beam = [line for line in lines if "beam" in line]
    assert with_articulation and with_beam and with_articulation[0] != with_beam[0]
    assert max(len(line) for line in lines) <= 170


def _in_place(truth_text, read_text):
    truth, read = parse(truth_text).score, parse(read_text).score
    return omr_accuracy.matched(
        omr_accuracy.notes(truth, True, placed=True), omr_accuracy.notes(read, True, placed=True)
    )


def test_a_note_in_place_agrees_in_pitch_length_and_time():
    assert _in_place(r"{ c'4 d'4 e'2 }", r"{ c'4 d'4 e'2 }") == (3, 3)


def test_notes_in_the_wrong_order_are_right_but_not_in_place():
    truth, read = parse(r"{ c'4 d'4 e'2 }").score, parse(r"{ d'4 c'4 e'2 }").score
    assert omr_accuracy.matched(
        omr_accuracy.notes(truth, True), omr_accuracy.notes(read, True)
    ) == (
        3,
        3,
    )
    assert _in_place(r"{ c'4 d'4 e'2 }", r"{ d'4 c'4 e'2 }") == (1, 3)


def test_two_voices_written_as_chords_are_in_place_and_run_together_are_not():
    truth = r"<< { e'2 e'2 } \\ { c'2 c'2 } >>"
    assert _in_place(truth, r"{ <c' e'>2 <c' e'>2 }") == (4, 4)
    assert _in_place(truth, r"{ c'2 e'2 }") == (2, 4)


def test_the_in_place_column_is_printed(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    (root / TRAINING / "training.read.ly").write_text(r"{ d'4 c'4 }", encoding="utf-8")
    assert omr_accuracy.main(root, "train", cached=True) == 0
    out = capsys.readouterr().out
    assert "+place" in out
    line = next(line for line in out.splitlines() if line.startswith("training"))
    assert "0.0%" in line.split()


def test_places_can_be_listed_as_misses():
    truth, read = parse(r"{ c'4 d'4 e'2 }").score, parse(r"{ d'4 c'4 e'2 }").score
    found = omr_accuracy.misses(
        omr_accuracy.Truth(((truth, slice(None)),), False),
        omr_accuracy.Read((read,)),
        "piece",
        ("place",),
    )
    assert [item.what for item in found].count("missed") == 2
    assert [item.what for item in found].count("invented") == 2
    assert found[0] == omr_accuracy.Miss("piece", "place", 1, "missed", "60:1/4:0", 1)


def test_pictures_asks_for_an_importer_without_signs(tmp_path, monkeypatch):
    from euterpes import cli_tools

    root = _corpus(tmp_path, monkeypatch)
    asked = []

    class Engine:
        def read(self, path):
            return Imported((r"{ c'4 d'4 }",), path.stem)

    def importer(**kwargs):
        asked.append(kwargs)
        return Engine()

    monkeypatch.setattr(cli_tools, "importer", importer)
    assert omr_accuracy.main(root, "train", pictures=True) == 0
    assert asked == [{"signs": False}]
    asked.clear()
    assert omr_accuracy.main(root, "train") == 0
    assert asked in ([{}], [{"signs": True}])


def test_the_slur_of_a_grace_note_command_is_counted_as_one_written():
    command = parse(r"{ \acciaccatura e''8 f''4 \appoggiatura g''8 a''4 b''4 }").score
    written = parse(r"{ e''8( f''4) g''8( a''4) b''4 }").score
    plain = parse(r"{ \grace e''8 f''4 }").score
    assert sum(omr_accuracy.marks(command, "slur")[0].values()) == 2
    assert sum(omr_accuracy.marks(written, "slur")[0].values()) == 2
    assert sum(omr_accuracy.marks(plain, "slur")[0].values()) == 0


def test_the_slur_of_a_grace_note_ends_on_a_note_of_another_voice():
    """LilyPond draws it to the note that begins there, whichever branch writes that note."""
    source = r"{ e''2 \appoggiatura { g''16 a''16 } << { s2 } { a''2 } >> }"
    assert sum(omr_accuracy.marks(parse(source).score, "slur")[0].values()) == 1


def test_only_the_tuplets_that_print_a_figure_or_a_bracket_are_counted():
    source = (
        r"{ \tuplet 3/2 { c'8 d' e' } \omit TupletNumber \omit TupletBracket "
        r"\tuplet 3/2 { c'8 d' e' } \scaleDurations 2/3 { c'4 d' e' } }"
    )
    score = parse(source).score
    assert sum(omr_accuracy.marks(score, "tuplet")[0].values()) == 1


def test_a_piece_without_bar_lines_is_counted_by_the_bar_when_the_read_has_its_bars():
    source = r"\layout { \context { \Score \hide BarLine } } { \time 3/4 c'4 d' e' f' g' a' }"
    truth = omr_accuracy.Truth(((parse(source).score, slice(None)),), True)
    by_the_metre = omr_accuracy.Read((parse(r"{ \time 3/4 c'4 d' e' f' g' a' }").score,))
    own_metre = omr_accuracy.Read((parse(r"{ \time 6/4 c'4 d' e' f' g' a' }").score,))
    assert not truth.one_bar(by_the_metre)
    assert truth.one_bar(own_metre)


def test_a_run_removes_the_temporary_folders_it_made(tmp_path):
    import tempfile

    made = []

    @omr_accuracy.cleaning_up
    def run() -> int:
        made.append(tempfile.mkdtemp(prefix="acc-", dir=tmp_path))
        raise ValueError

    with pytest.raises(ValueError):
        run()
    assert made
    assert not list(tmp_path.iterdir())


def test_the_route_of_a_pdf_is_told_with_its_reason():
    class Importer:
        _symbols = None

        def _from_signs(self, path):
            return None

        def read(self, path):
            self._from_signs(path)
            return Imported((r"{ c'4 }",), path.stem)

    route = omr_accuracy._Route(Importer())
    omr_accuracy._read_afresh(route.importer, __import__("pathlib").Path("x/p"), route)
    assert route.route == "picture"
    assert "pictures" in route.reason


def test_what_a_page_was_read_without_is_kept_with_the_read_and_in_the_result(tmp_path, capsys):
    left_out = ((2, "hairpins not read: no lines"), (3, "ties not written: list index"))

    class Importer:
        def __init__(self, left_out):
            self.left_out = left_out

        def read(self, path):
            return Imported((r"{ c'4 d'4 }",), path.stem, left_out=self.left_out)

    piece = tmp_path / "p"
    piece.mkdir()
    (piece / "p.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
    route = omr_accuracy._Route(Importer(left_out))
    scored = omr_accuracy._score_piece(piece, route.importer, False, True, tmp_path, route)
    assert scored.left_out == left_out
    assert omr_accuracy._as_json(scored)["left_out"] == [list(one) for one in left_out]
    again = omr_accuracy._score_piece(piece, None, True, False, tmp_path)
    assert again.left_out == left_out, "a saved read says it too"
    omr_accuracy._print_left_out([scored])
    assert "p, page 3: ties not written: list index" in capsys.readouterr().out
    whole = omr_accuracy._Route(Importer(()))
    afresh = omr_accuracy._score_piece(piece, whole.importer, False, True, tmp_path, whole)
    assert afresh.left_out == ()
    assert omr_accuracy._score_piece(piece, None, True, False, tmp_path).left_out == ()


def test_a_program_that_does_not_say_what_it_left_out_is_not_taken_to_have_left_nothing(tmp_path):
    """An older program read every page 'whole' only because it could not say otherwise."""

    class Older:
        def read(self, path):
            return SimpleNamespace(texts=(r"{ c'4 d'4 }",), exact=False)

    piece = tmp_path / "p"
    piece.mkdir()
    (piece / "p.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
    route = omr_accuracy._Route(Older())
    scored = omr_accuracy._score_piece(piece, route.importer, False, True, tmp_path, route)
    assert scored.left_out is None and omr_accuracy._as_json(scored)["left_out"] is None
    assert omr_accuracy._score_piece(piece, None, True, False, tmp_path).left_out is None


def test_every_finger_of_a_stack_and_every_change_of_finger_is_counted():
    assert _in_all("{ c'4-1-3 }", "fingering") == {"1": 1, "3": 1}
    assert _in_all(r'{ c4^\markup \finger "3-5" }', "fingering") == {"3-5": 1}


def test_a_sign_drawn_among_words_and_the_tr_of_a_trill_line_are_articulations():
    drawn = r'{ c4^\markup { tr \musicglyph "scripts.trill" } }'
    assert _in_all(drawn, "articulation") == {"trill": 1}
    assert _in_all(r"{ c'4\startTrillSpan d'4\stopTrillSpan }", "articulation") == {"trill": 1}


def test_a_slashed_note_counts_the_articulations_of_the_notes_it_is_struck_as():
    slashed = _in_all("{ c'4:8-. }", "articulation")
    assert slashed == _in_all(r"{ \repeat tremolo 2 c'8-. }", "articulation") == {"staccato": 2}


def test_a_hairpin_of_words_alone_is_counted_as_its_word():
    alone = r"{ \override DynamicTextSpanner.dash-period = #-1 c'2\cresc d'2\! }"
    assert _in_all(alone, "hairpin") == {}
    assert _in_all(alone, "words") == _in_all(r"{ c'2_\markup cresc. d'2 }", "words") == {"cre": 1}
    dashed = r"{ c'2\cresc d'2\! }"
    assert _in_all(dashed, "hairpin") == {"cresc": 1} and _in_all(dashed, "words") == {}


def test_two_voices_that_breathe_together_print_one_breath():
    voices = r"<< { c''2 \breathe d''2 } \\ { c'2 \breathe d'4 \breathe d'4 } >>"
    assert _in_all(voices, "articulation") == {"breathe": 2}


def test_a_line_of_words_that_prints_as_a_hairpin_is_one():
    words = r'\override TextSpanner.bound-details.left.text = "dim."'
    line = "{ " + words + r" c'2\startTextSpan d'2\stopTextSpan }"
    assert _in_all(line, "hairpin") == {"dim": 1} and _in_all(line, "words") == {}


def test_a_rest_is_counted_by_its_printed_sign_and_its_time_in_the_bar():
    assert _in_all(r"{ \time 3/4 c'4 r2 | R2. | r2*3/2 | s2. }", "rest") == {
        "1 at 1/4": 1,
        "0 at 0": 1,
        "1 at 0": 1,
    }
    assert _in_all(r"{ c'2 \once \hide Rest r4 r4 }", "rest") == {"2 at 3/4": 1}


def test_the_rest_two_voices_share_is_one():
    assert _in_all(r"<< { r4 c''2. } \\ { r4 c'2. } >>", "rest") == {"2 at 0": 1}


def test_the_bars_of_rest_of_a_staff_that_hides_while_empty_are_not_counted():
    sung = r"\new Staff \with { \RemoveEmptyStaves } { R1 | c''2 r2 }"
    text = r"\score { << %s \new Staff { c'1 | R1 } >> }"
    truth = omr_accuracy.Truth(((omr_accuracy.parse_score(text % sung, "t"), slice(None)),), False)
    read = omr_accuracy.parse_read(text % r"\new Staff { s1 | c''2 r2 }")
    truth, read = omr_accuracy.without_hidden_staves(truth, read)
    expected = {"1 at 1/2": 1, "0 at 0": 1}
    for side in (truth, read):
        assert sum(side.bars(lambda s: omr_accuracy.marks(s, "rest")), Counter()) == expected


def test_grace_notes_are_counted_by_their_pitch_and_not_among_the_notes():
    score = r"{ \grace { d''16 e'' } c''2 \acciaccatura d''8 c''2 }"
    assert _in_all(score, "grace") == {"74": 2, "76": 1}
    assert sum(omr_accuracy.notes(parse(score).score, False)[0].values()) == 2


@pytest.mark.parametrize(
    ("source", "mark"),
    [
        (r"{ \tempo 4. = 60 c'1 }", "\u2669. = 60"),
        (r'{ \tempo "Lento" 2 = 40-52 c\'1 }', "\U0001d15e = 40-52"),
        (r"{ c'1^\markup { \note {4.} #UP = 60 } }", "\u2669. = 60"),
        (r'{ \tempo \markup { Lento ( \note {2} #UP "= ca. 40)" } c\'1 }', "\U0001d15e = 40"),
    ],
)
def test_a_metronome_mark_is_counted_however_the_file_writes_it(source, mark):
    assert _in_all(source, "metronome") == {mark: 1}


def test_a_metronome_mark_the_file_hides_is_not_on_the_page():
    hidden = r'{ \set Score.tempoHideNote = ##t \tempo "Lento" 4 = 60 c\'1 }'
    assert _in_all(hidden, "metronome") == {}
    assert _in_all(hidden, "words") == {"len": 1}
    assert _in_all(r'{ \tempo "Lento" c\'1 }', "metronome") == {}
