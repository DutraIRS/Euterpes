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
def test_a_library_piece_comes_back_from_musicxml(path, request):
    if path.parent.name == "beethoven-piano-concerto-no-3-i-allegro-con-brio":
        request.applymarker(
            pytest.mark.xfail(
                reason="writing a score as text moves the clef changes made during rests to the "
                "next note; the notes themselves come back",
                strict=True,
            )
        )
    text = path.read_text(encoding="utf-8")
    assert _kept(_back(text)) == _kept(_score(text))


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
