"""Tempo marks print as the score asks: whole, the words alone, or not at all."""

from euterpes.core.engraving import Text, layout_score
from euterpes.core.engraving.options import LayoutOptions
from euterpes.core.lilypond import parse

MUSIC = "{ \\tempo \"Allegro\" 4 = 132 c'4 d' e' f' }"


def _tempo_texts(text):
    laid = layout_score(parse(text).score, LayoutOptions(width=90))
    return [i.text for s in laid.systems for i in s.items if isinstance(i, Text) and i.size == 1.8]


def test_a_tempo_mark_prints_whole_by_default():
    assert _tempo_texts(MUSIC) == ["Allegro \N{QUARTER NOTE} = 132"]


def test_tempo_hide_note_prints_the_words_alone():
    assert _tempo_texts("\\set Score.tempoHideNote = ##t\n" + MUSIC) == ["Allegro"]


def test_a_transparent_or_omitted_metronome_mark_prints_nothing():
    for setting in (
        "\\override Score.MetronomeMark.transparent = ##t",
        "\\override Score.MetronomeMark.stencil = ##f",
        "\\omit Score.MetronomeMark",
    ):
        assert _tempo_texts(setting + "\n" + MUSIC) == [], setting


def test_a_hidden_mark_still_plays():
    score = parse("\\omit Score.MetronomeMark\n" + MUSIC).score
    assert score.tempos[0].per_minute == 132
