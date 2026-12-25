r"""How the lyrics are set: read from ``\context { \Lyrics … }``, written and read back."""

from dataclasses import replace

import pytest

from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import LyricLook

MUSIC = r"\new Staff { c'2 d' } \addlyrics { la la }"
UNDER = "VerticalAxisGroup.nonstaff-relatedstaff-spacing"
APART = "VerticalAxisGroup.nonstaff-nonstaff-spacing"

SETTINGS = [
    ("LyricText.font-size = #0", LyricLook(steps=0.0)),
    ("LyricText.font-size = -1.5", LyricLook(steps=-1.5)),
    ("LyricText.font-size = #larger", LyricLook()),
    ("LyricText.font-shape = #'italic", LyricLook(italic=True)),
    ("LyricText.font-series = #'bold", LyricLook(bold=True)),
    ("LyricText.font-series = #'medium", LyricLook()),
    (f"{UNDER}.basic-distance = #6.5", LyricLook(under=6.5)),
    (f"{UNDER} = #'((basic-distance . 7) (padding . 1))", LyricLook(under=7.0, room=1.0)),
    (f"{UNDER.replace('related', 'unrelated')}.padding = #0.5", LyricLook(next_room=0.5)),
    (f"{APART}.minimum-distance = #3.2", LyricLook(apart=3.2)),
]


@pytest.mark.parametrize(("setting", "look"), SETTINGS)
def test_a_setting_is_read_in_a_layout_and_in_the_music(setting, look):
    layout = rf"\layout {{ \context {{ \Lyrics \override {setting} }} }}"
    assert parse(rf"\score {{ << {MUSIC} >> {layout} }}").score.lyric_look == look
    music = MUSIC.replace("c'2", rf"\override Lyrics.{setting} c'2")
    assert parse(f"<< {music} >>").score.lyric_look == look


def test_the_settings_of_another_context_are_not_the_lyrics():
    other = rf"\context {{ \Dynamics \override {UNDER}.basic-distance = #9 }}"
    layout = rf"\layout {{ \context {{ \Lyrics \override LyricText.font-size = #0 }} {other} }}"
    assert parse(rf"\score {{ << {MUSIC} >> {layout} }}").score.lyric_look == LyricLook(0.0)
    music = MUSIC.replace("c'2", rf"\override Dynamics.{UNDER}.basic-distance = #9 c'2")
    assert parse(f"<< {music} >>").score.lyric_look == LyricLook()


@pytest.mark.parametrize(
    "look",
    [
        LyricLook(),
        LyricLook(-1.0, italic=True, under=6.5),
        LyricLook(bold=True, apart=3.1, room=0.9, next_room=0.0),
    ],
)
def test_what_is_written_reads_back_the_same(look):
    text = write_score(replace(parse(f"<< {MUSIC} >>").score, lyric_look=look))
    assert ("\\Lyrics" in text) == (look != LyricLook())
    assert parse(text).score.lyric_look == look
