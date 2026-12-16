"""The Mutopia benchmark's split, recognition and note comparisons."""

import json

from euterpes.core.lilypond import parse
from euterpes.services.importing import Imported
from tools.accuracy import omr_accuracy


def _corpus(tmp_path, monkeypatch):
    root = tmp_path / "corpus"
    root.mkdir()
    for name in ("training", "held-out"):
        folder = root / name
        folder.mkdir()
        (folder / f"{name}.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
        (folder / f"{name}-a4.pdf").write_bytes(b"PDF")
    split = tmp_path / "split.json"
    split.write_text(json.dumps({"train": ["training"], "test": ["held-out"]}), encoding="utf-8")
    monkeypatch.setattr(omr_accuracy, "SPLIT_FILE", split)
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
    assert not (root / "training" / "training.read.ly").exists()


def test_cached_read_and_missing_files_are_explicit(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    assert omr_accuracy.main(root, split="test", cached=True) == 1
    assert "held-out" in capsys.readouterr().err
    (root / "held-out" / "held-out.read.ly").write_text(r"{ c'4 d'4 }", encoding="utf-8")
    assert omr_accuracy.main(root, split="test", cached=True) == 0
    assert "100.0%" in capsys.readouterr().out


def test_rejects_malformed_scores_instead_of_scoring_recovery(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    read_file = root / "training" / "training.read.ly"
    read_file.write_text(r"{ c'4 d'4", encoding="utf-8")
    assert omr_accuracy.main(root, cached=True) == 1
    assert "recognised score: A brace is not closed" in capsys.readouterr().err

    read_file.write_text(r"{ c'4 d'4 }", encoding="utf-8")
    (root / "training" / "training.ly").write_text(r"{ c'4 d'4", encoding="utf-8")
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


def test_rejects_corpus_not_matching_split(tmp_path, monkeypatch, capsys):
    root = _corpus(tmp_path, monkeypatch)
    (root / "unlisted").mkdir()
    assert omr_accuracy.main(root, cached=True) == 1
    assert "unlisted ['unlisted']" in capsys.readouterr().err


def test_rejects_split_leakage_and_embedded_scores(tmp_path, monkeypatch, capsys):
    from euterpes import cli_tools

    root = _corpus(tmp_path, monkeypatch)
    assert omr_accuracy.main(root, selected=["held-out"]) == 1
    assert "not in the train split" in capsys.readouterr().err

    class Engine:
        def read(self, path):
            return Imported((r"{ c'4 d'4 }",), path.stem, exact=True)

    monkeypatch.setattr(cli_tools, "importer", Engine)
    assert omr_accuracy.main(root) == 1
    assert "recognition was bypassed" in capsys.readouterr().err

    omr_accuracy.SPLIT_FILE.write_text(
        json.dumps({"train": ["training"], "test": ["training", "held-out"]}), encoding="utf-8"
    )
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
