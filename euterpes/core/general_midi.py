"""General MIDI's 128 sounds, by the names LilyPond's ``midiInstrument`` takes."""

from __future__ import annotations

import re
import unicodedata

_NAMES = """
    acoustic grand,bright acoustic,electric grand,honky-tonk,electric piano 1,electric piano 2,
    harpsichord,clav,celesta,glockenspiel,music box,vibraphone,marimba,xylophone,tubular bells,
    dulcimer,drawbar organ,percussive organ,rock organ,church organ,reed organ,accordion,
    harmonica,concertina,acoustic guitar (nylon),acoustic guitar (steel),
    electric guitar (jazz),electric guitar (clean),electric guitar (muted),overdriven guitar,
    distorted guitar,guitar harmonics,acoustic bass,electric bass (finger),
    electric bass (pick),fretless bass,slap bass 1,slap bass 2,synth bass 1,synth bass 2,
    violin,viola,cello,contrabass,tremolo strings,pizzicato strings,orchestral harp,timpani,
    string ensemble 1,string ensemble 2,synthstrings 1,synthstrings 2,choir aahs,voice oohs,
    synth voice,orchestra hit,trumpet,trombone,tuba,muted trumpet,french horn,brass section,
    synthbrass 1,synthbrass 2,soprano sax,alto sax,tenor sax,baritone sax,oboe,english horn,
    bassoon,clarinet,piccolo,flute,recorder,pan flute,blown bottle,shakuhachi,whistle,ocarina,
    lead 1 (square),lead 2 (sawtooth),lead 3 (calliope),lead 4 (chiff),lead 5 (charang),
    lead 6 (voice),lead 7 (fifths),lead 8 (bass+lead),pad 1 (new age),pad 2 (warm),
    pad 3 (polysynth),pad 4 (choir),pad 5 (bowed),pad 6 (metallic),pad 7 (halo),
    pad 8 (sweep),fx 1 (rain),fx 2 (soundtrack),fx 3 (crystal),fx 4 (atmosphere),
    fx 5 (brightness),fx 6 (goblins),fx 7 (echoes),fx 8 (sci-fi),sitar,banjo,shamisen,koto,
    kalimba,bagpipe,fiddle,shanai,tinkle bell,agogo,steel drums,woodblock,taiko drum,
    melodic tom,synth drum,reverse cymbal,guitar fret noise,breath noise,seashore,bird tweet,
    telephone ring,helicopter,applause,gunshot
"""

NAMES: tuple[str, ...] = tuple(name.strip() for name in _NAMES.split(","))
"""Each sound's name at its program number, from 0."""

_HELD = (
    range(16, 24),  # organs, accordion, harmonica
    range(40, 45),  # bowed strings, tremolo
    range(48, 55),  # ensembles and voices
    range(56, 96),  # brass, reeds, pipes, synth leads and pads
    range(109, 112),  # bagpipe, fiddle, shanai
)


def holds_its_sound(program: int | None) -> bool:
    """Whether a sound lasts as long as it is played, so a microphone hears where it stops.

    A flute, a voice or a bowed string stops when the player stops; a piano, a guitar or a
    drum fades by itself, and an unknown sound (None) is not trusted either.
    """
    return program is not None and any(program in sounds for sounds in _HELD)


_KNOWN_BY_WORD: dict[str, str] = {
    word: sound
    for sound, words in {
        "flute": "flute flauto flauti flautas flauta flûte flute flöte floete traverso",
        "piccolo": "piccolo ottavino flautino",
        "oboe": "oboe oboi hautbois hoboe oboen oboes",
        "english horn": "corno-inglese anglais",
        "clarinet": "clarinet clarinets clarinetto clarinetti clarinette clarinettes clarinete"
        " klarinette klarinetten",
        "bassoon": "bassoon bassoons fagott fagotto fagotti fagotte basson bassons fagote",
        "french horn": "horn horns corno corni cor cors waldhorn hörner hoerner trompa",
        "trumpet": "trumpet trumpets tromba trombe trompette trompettes trompete trompeten",
        "trombone": "trombone trombones tromboni posaune posaunen trombón",
        "tuba": "tuba tube",
        "timpani": "timpani timpano timbales pauken kesselpauken",
        "violin": "violin violins violino violini violon violons geige violine violinen violín",
        "viola": "viola violas violetta bratsche bratschen alto-viola",
        "cello": "cello cellos violoncello violoncelli violoncelle violoncellos",
        "contrabass": "contrabass contrabasso contrabbasso contrabassi contrebasse kontrabass"
        " basso bassi doublebass contrabajo",
        "orchestral harp": "harp harpe harfe arpa",
        "harpsichord": "harpsichord cembalo clavecin clavicembalo",
        "church organ": "organ organo orgue orgel órgano",
        "acoustic guitar (nylon)": "guitar guitare gitarre chitarra guitarra",
        "soprano sax": "soprano-sax soprano-saxophone",
        "alto sax": "alto-sax alto-saxophone",
        "tenor sax": "tenor-sax tenor-saxophone",
        "baritone sax": "baritone-sax baritone-saxophone",
        "recorder": "recorder blockflöte flauto-dolce",
        "xylophone": "xylophone xilofono xylophon",
        "glockenspiel": "glockenspiel",
        "vibraphone": "vibraphone vibraphon vibrafono",
        "marimba": "marimba",
    }.items()
    for word in words.split()
}
"""The sound a word in a part's name asks for, in the languages scores are printed in."""


def program_for_name(name: str) -> int | None:
    """The General MIDI program a part's name suggests: ``Violino I.`` is the violin.

    Each word of the name is looked up (``in B♭``, a number or a dot is ignored); a name that has
    no instrument in it, or a word that is also something else (``Voice``), gives None.
    """
    folded = unicodedata.normalize("NFKC", name).lower().replace("english horn", "corno-inglese")
    folded = folded.replace("cor anglais", "corno-inglese").replace("double bass", "doublebass")
    for word in re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", folded):
        sound = _KNOWN_BY_WORD.get(word)
        if sound is not None:
            return program_of(sound)
    return None


def program_of(name: str) -> int | None:
    """The program number of a ``midiInstrument`` name, or None for one that is not known."""
    wanted = name.strip().lower()
    return next((program for program, known in enumerate(NAMES) if known == wanted), None)
