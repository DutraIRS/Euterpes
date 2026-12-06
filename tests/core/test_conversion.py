"""What a score loses in each export format: named only when the score has it."""

from euterpes.core.conversion import FEATURES, KEEPS, losses
from euterpes.core.lilypond import parse

RICH = parse(
    r"""\header { title = "T" composer = "C" }
\new Staff { \clef bass \tuplet 3/2 { c8( d e) } \grace f8 fis4\p\< g-. a^"dolce" | b1\sustainOn\! }
\addlyrics { la la la la la la }
\markup { Words under the music. }"""
).score

PLAIN = parse("{ c'4 d' e' f' }").score


def test_lilypond_loses_nothing():
    assert losses(RICH, "ly") == []


def test_musicxml_loses_only_the_text_and_the_words_under_the_music():
    assert losses(RICH, "musicxml") == [
        "the text as you wrote it, with its comments",
        "the words set under the music",
    ]


def test_midi_loses_the_notation_but_keeps_lyrics_and_dynamics():
    found = losses(RICH, "midi")
    for kept in ("the lyrics", "the dynamics and hairpins"):
        assert kept not in found
    for lost in ("the slurs", "the clefs", "triplets and other tuplets", "the grace notes"):
        assert lost in found


def test_a_recording_loses_everything_written_and_a_picture_only_the_text():
    for form in ("wav", "flac", "mp3", "ogg"):
        assert len(losses(RICH, form)) == len([f for f in FEATURES if f.found(RICH)])
    assert losses(RICH, "png") == ["the text as you wrote it, with its comments"]


def test_a_plain_score_is_told_only_what_it_has():
    assert losses(PLAIN, "midi") == ["the text as you wrote it, with its comments"]


def test_every_format_is_known():
    assert set(KEEPS) == {
        "ly",
        "musicxml",
        "midi",
        "pdf",
        "png",
        "jpg",
        "svg",
        "wav",
        "flac",
        "mp3",
        "ogg",
    }
