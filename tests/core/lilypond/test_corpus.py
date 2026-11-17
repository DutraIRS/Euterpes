"""Real scores read without problems: the pieces the library ships, and the welcome minuet."""

from pathlib import Path

import pytest

from euterpes.core.lilypond import Severity, parse
from euterpes.paths import resource_path

SEED = resource_path("library_seed")
PIECES = sorted(folder.name for folder in Path(SEED).iterdir() if folder.is_dir())


def _read(slug):
    return parse((Path(SEED) / slug / f"{slug}.ly").read_text(encoding="utf-8"))


@pytest.mark.parametrize("slug", PIECES)
def test_every_seed_piece_reads_without_errors_or_warnings(slug):
    document = _read(slug)
    problems = [d.text() for d in document.diagnostics if d.severity is not Severity.INFO]
    assert problems == []
    assert sum(1 for _ in document.score.events()) > 100


def test_the_welcome_minuet_reads_cleanly():
    document = parse(resource_path("scores", "welcome.ly").read_text(encoding="utf-8"))
    assert [d for d in document.diagnostics if d.severity is not Severity.INFO] == []


def _opening(score, staff, count):
    found = []
    for voice in score.staves[staff].voices:
        found += [(e.onset, [n.pitch.name() for n in e.notes]) for e in voice.events if e.notes]
    return [names for _onset, names in sorted(found)[:count]]


def test_the_nocturne_opens_with_its_melody_over_the_bass():
    score = _read("chopin-nocturne-op-9-no-2").score
    assert score.staves[0].keys[0].key.fifths == -3  # E flat major
    assert score.time_at(score.bars[1].start).bar_length == 12 / 8
    melody = [names[0] for names in _opening(score, 0, 7)]
    assert melody[:2] == ["Bb4", "G5"]
    assert "Eb5" in melody
    assert _opening(score, 1, 1) == [["Eb2"]]


def test_clair_de_lune_is_in_nine_eight_with_both_hands():
    score = _read("debussy-clair-de-lune").score
    assert [staff.name for staff in score.staves] == ["upper", "lower"]
    assert score.times[-1].time.numerator == 9
    assert len(score.bars) > 60


def test_the_sonata_opens_with_the_rising_arpeggio():
    score = _read("beethoven-piano-sonata-no-1-i-allegro").score
    assert [names[0] for names in _opening(score, 0, 6)] == ["C4", "F4", "Ab4", "C5", "F5", "Ab5"]
