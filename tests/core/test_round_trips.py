"""A score survives being exported and imported again, through MusicXML and through MIDI."""

import io
from fractions import Fraction
from pathlib import Path

import pytest

import euterpes
from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.importers import read_midi, read_musicxml, write_score
from euterpes.core.lilypond import parse
from euterpes.core.midifile import write_midi
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline
from tests.core.exporters.test_musicxml import corpus_round_trip

SEEDS = sorted((Path(euterpes.__file__).parent / "resources" / "library_seed").glob("*/*.ly"))


def _score(text):
    return parse(text).score


def _back(text):
    xml = write_musicxml(_score(text))
    document = parse(write_score(read_musicxml(xml.encode("utf-8"))))
    assert not document.diagnostics, [d.message for d in document.diagnostics]
    return document.score


def _through_midi(score):
    target = io.BytesIO()
    write_midi(performance(score, Timeline(score)), target, score=score)
    return _score(write_score(read_midi(target.getvalue())))


def _kept(score):
    return {
        "notes": sorted(
            (event.onset, event.length, note.pitch.midi)
            for event in score.events()
            for note in event.notes
        ),
        "marks": sorted(
            (event.onset, event.dynamic, tuple(sorted(event.articulations)))
            for event in score.events()
            if event.notes
        ),
        "clefs": [[(c.position, c.clef) for c in staff.clefs] for staff in score.staves],
        "keys": [[(k.position, k.key) for k in staff.keys] for staff in score.staves],
        "played": score.play_order,
    }


@pytest.mark.parametrize("path", SEEDS, ids=lambda path: path.parent.name)
def test_a_library_piece_comes_back_from_musicxml(path):
    original, _through, back = corpus_round_trip(path)
    assert not back.diagnostics, [d.message for d in back.diagnostics]
    assert _kept(back.score) == _kept(original)


def test_every_ornament_and_dynamic_comes_back_from_musicxml():
    text = r"{ c''4\prallmordent d''\espressivo e''\shortfermata\sfp f''\ffff\downmordent }"
    assert _kept(_back(text))["marks"] == _kept(_score(text))["marks"]


def test_clefs_and_keys_changed_after_the_first_voice_ends_stay_where_they_are():
    text = r"""\new Staff <<
      { c''1 }
      { s1 \clef bass \key d \major c1 \clef treble c''1 }
    >>"""
    score = _score(text)
    back = _score(write_score(score))
    assert [c.position for c in back.staves[0].clefs] == [Fraction(0), Fraction(1), Fraction(2)]
    assert _kept(back)["keys"] == _kept(score)["keys"]
    rests = [e for e in back.events() if e.kind.value == "rest"]
    assert not rests  # silence beside the other voice's notes is not printed


def test_a_repeat_ending_inside_a_bar_comes_back():
    text = r"\relative c'' { \time 3/4 \partial 4 \repeat volta 2 { c4 | d2. | e2 } f4 | g2. }"
    score = _score(text)
    assert score.inner_signs
    assert _back(text).play_order == score.play_order
    assert _score(write_score(score)).play_order == score.play_order


def test_midi_keeps_every_tempo_metre_and_key():
    text = r"""\relative c'' { \tempo 4 = 120 \time 3/4 c4 d e |
      \tempo 4 = 60 \time 2/4 \key d \major fis g | a b }"""
    score = _score(text)
    back = _through_midi(score)
    assert [(m.position, m.per_minute) for m in back.tempos] == [
        (Fraction(0), 120),
        (Fraction(3, 4), 60),
    ]
    assert [(t.position, t.time) for t in back.times] == [(t.position, t.time) for t in score.times]
    assert _kept(back)["keys"] == _kept(score)["keys"]
    assert _kept(back)["notes"] == _kept(score)["notes"]


@pytest.mark.parametrize("path", SEEDS, ids=lambda path: path.parent.name)
def test_a_library_piece_lasts_as_long_after_midi(path):
    score = _score(path.read_text(encoding="utf-8"))
    last = [
        max(note.end for note in performance(each, Timeline(each)))
        for each in (_through_midi(score), score)
    ]
    assert last[0] == pytest.approx(last[1], rel=0.01)


def test_a_clef_changed_in_the_middle_of_a_triplet_group_stays_where_it_is():
    r"""The writer put it after the group, as it only wrote changes between top-level events."""
    text = r"\new Staff { \tuplet 3/2 { c'8 d' e' \clef bass f8 g a \clef treble b8 c' d' } c'1 }"
    score = _score(text)
    back = _score(write_score(score))
    assert _kept(back)["clefs"] == _kept(score)["clefs"]
    assert [c.position for c in score.staves[0].clefs] == [
        Fraction(0),
        Fraction(1, 4),
        Fraction(1, 2),
    ]


def test_a_hairpin_on_spacers_ends_in_the_voice_it_began_in():
    r"""Start and end of a hairpin written for a voice were read into two different voices, and
    LilyPond text, which pairs them within a voice, lost both (2026-12-02)."""
    text = r"""\new Staff << { c'1 d' e' f' } \ { s1 s2\< s4 s8 s8\! s1*2 } >>"""
    original = _score(text)
    through = read_musicxml(write_musicxml(original).encode("utf-8"))

    def hairpins(score):
        return sorted(
            (e.onset, bool(e.hairpin_start), e.hairpin_end)
            for staff in score.staves
            for voice in staff.voices
            for e in voice.events
            if e.hairpin_start or e.hairpin_end
        )

    assert hairpins(through) == hairpins(original)
    assert hairpins(_score(write_score(through))) == hairpins(original)
