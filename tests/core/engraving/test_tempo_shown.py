"""Tempo marks print as the score asks: whole, the words alone, or not at all."""

from euterpes.core.engraving import Text, TextStyle, layout_score
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.options import LayoutOptions
from euterpes.core.lilypond import parse

MUSIC = "{ \\tempo \"Allegro\" 4 = 132 c'4 d' e' f' }"


def _tempo_texts(text):
    laid = layout_score(parse(text).score, LayoutOptions(width=90))
    return [
        i.text for s in laid.systems for i in s.items if isinstance(i, Text) and i.size == WORDS
    ]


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


def _tempo_items(text):
    laid = layout_score(parse(text).score, LayoutOptions(width=90))
    return [i for s in laid.systems for i in s.items if isinstance(i, Text) and i.size == WORDS]


def test_the_words_of_a_tempo_markup_print_in_bold():
    (item,) = _tempo_items("{ \\tempo \\markup { \"Allegro\" \"assai\" } 4 = 132 c'4 d' e' f' }")
    assert item.text == "Allegro assai \N{QUARTER NOTE} = 132"
    assert item.style is TextStyle.BOLD


def test_a_tempo_markup_in_normal_text_prints_plain():
    music = "{ \\tempo \\markup \\normal-text \"(M.M. \N{QUARTER NOTE} = 60 to 108.)\" c'2 d' }"
    (item,) = _tempo_items(music)
    assert item.text == "(M.M. \N{QUARTER NOTE} = 60 to 108.)"
    assert item.style is TextStyle.REGULAR
    (italic,) = _tempo_items('{ \\tempo \\markup \\italic "Lento" c\'1 }')
    assert italic.style is TextStyle.BOLD_ITALIC


def test_a_range_of_tempo_prints_both_ends_and_plays_the_middle_or_the_first():
    text = MUSIC.replace("132", "44-52")
    assert _tempo_texts(text) == ["Allegro \N{QUARTER NOTE} = 44\N{EN DASH}52"]
    mark = parse(text).score.tempos[0]
    assert (mark.per_minute, mark.up_to) == (44, 52)
