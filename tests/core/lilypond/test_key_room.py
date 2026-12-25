r"""How far the keys stand from their clefs: read from a file's settings, written and read back."""

from dataclasses import replace
from fractions import Fraction

import pytest

from euterpes.core.engraving.prefatory import opening
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse

SETTING = "Clef.space-alist.key-signature = #'(minimum-space . {})"
MUSIC = r"\key es \major c'1 \break d'1"


@pytest.mark.parametrize("written", ["4", "4.0", "4.5"])
def test_the_setting_is_read_in_a_layout_and_in_the_music(written):
    setting = SETTING.format(written)
    layout = rf"\layout {{ \context {{ \Score \override {setting} }} }}"
    assert parse(rf"\score {{ {{ {MUSIC} }} {layout} }}").score.key_room == float(written)
    assert parse(rf"{{ \override Score.{setting} {MUSIC} }}").score.key_room == float(written)


def test_the_room_before_other_signs_is_not_the_keys():
    other = SETTING.format(4).replace("key-signature", "time-signature")
    assert parse(rf"{{ \override Score.{other} {MUSIC} }}").score.key_room is None
    other = SETTING.format(4).replace("Clef", "BreathingSign")
    assert parse(rf"{{ \override Score.{other} {MUSIC} }}").score.key_room is None


@pytest.mark.parametrize("room", [None, 4.0, 3.2])
def test_what_is_written_reads_back_the_same(room):
    text = write_score(replace(parse(f"{{ {MUSIC} }}").score, key_room=room))
    assert text.count("space-alist") == (room is not None)
    assert parse(text).score.key_room == room


def _key_and_time(source: str) -> tuple[float, float]:
    """Where the first line's key and its time begin, from the left end of the staff."""
    signs = opening(parse(source).score, Fraction(0), with_time=True, near=True)
    return signs.key, signs.time


@pytest.mark.parametrize("clef", ["treble", "bass", "alto"])
def test_the_key_begins_where_lilypond_has_it(clef):
    r"""Measured from LilyPond's page: whichever clef it is, and the time as far after the key."""
    music = rf"\clef {clef} \time 3/4 \key es \major c'2."
    key, time = _key_and_time(f"{{ {music} }}")
    asked = _key_and_time(rf"{{ \override Score.{SETTING.format(4)} {music} }}")
    assert asked[0] == pytest.approx(4.77, abs=0.03)
    assert asked[1] - asked[0] == pytest.approx(time - key)


def test_the_key_never_begins_within_the_clef():
    asked = _key_and_time(rf"{{ \override Score.{SETTING.format(1)} \time 3/4 {MUSIC} }}")
    assert asked[0] > 3.2
