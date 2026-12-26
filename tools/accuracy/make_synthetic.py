r"""New synthetic pieces for the benchmark: music composed at random, engraved by LilyPond.

Pieces that have been worked on wear out: once a reader has been mended on them, a full mark
there says nothing about other music. This tool makes as many new pieces as are wanted, each
from a seed, for the train set or for the test set, where nobody looks at them::

    python tools/accuracy/make_synthetic.py --seed 6 --count 20 --set train

Every piece draws its players (piano, a song, a choir, a guitar, a duet, a quartet), key,
metre, rhythms, page and staff size, and how thickly each kind of sign is strewn over it: words,
dynamics, hairpins, slurs, ties, tuplets, grace notes, pedal, fingerings, lyrics, octave signs,
repeats, and changes of clef, key and metre. The music makes no sense, the notation does. The
same seed always makes the same pieces.

The pieces are written to the benchmark's folder of that set, ``scratch/benchmark/SET/synthetic``,
and their names are added to the set's ``synthetic`` pieces in ``benchmark.json``.
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import subprocess
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

BENCHMARK_FILE = Path(__file__).with_name("benchmark.json")
BENCHMARK = Path(__file__).resolve().parents[2] / "scratch" / "benchmark"
KIND = "synthetic"

STEPS = "cdefgab"
SHARPS = "fcgdaeb"
KEYS = {
    0: ("c", "a"), 1: ("g", "e"), 2: ("d", "b"), 3: ("a", "fis"), 4: ("e", "cis"),
    5: ("b", "gis"), -1: ("f", "d"), -2: ("bes", "g"), -3: ("ees", "c"), -4: ("aes", "f"),
    -5: ("des", "bes"),
}  # fmt: skip
# Beats of each metre, in eighth notes: two is a plain beat, three a dotted one.
METRES = {
    "4/4": (2, 2, 2, 2), "3/4": (2, 2, 2), "2/4": (2, 2), "2/2": (2, 2, 2, 2),
    "5/4": (2, 2, 2, 2, 2), "3/8": (3,), "6/8": (3, 3), "9/8": (3, 3, 3), "12/8": (3, 3, 3, 3),
    "7/8": (2, 2, 3),
}  # fmt: skip
COMMON = ["4/4"] * 5 + ["3/4"] * 4 + ["2/4"] * 2 + ["6/8"] * 3 + list(METRES)
# How one or two beats may be filled: lengths, a tuplet as (ratio, unit, lengths).
PLAIN = [
    ["4"], ["8", "8"], ["8.", "16"], ["16"] * 4, ["8", "16", "16"], ["16", "16", "8"],
    [("3/2", ["8", "8", "8"])], [("3/2", ["4", "8"])], ["16", "8", "16"],
    [("5/4", ["16"] * 5)], [("6/4", ["16"] * 6)], ["32"] * 4 + ["8"],
]  # fmt: skip
PLAIN_TWO = [["2"], ["4.", "8"], ["8", "4", "8"], [("3/2", ["4", "4", "4"])], ["4..", "16"]]
DOTTED = [
    ["4."], ["4", "8"], ["8", "8", "8"], ["8", "4"], ["16"] * 6, ["8.", "16", "8"],
    [("2/3", ["8", "8"])], [("4/3", ["8"] * 4)], ["8", "16", "16", "8"],
]  # fmt: skip
DOTTED_TWO = [["2."]]
TEMPOS = [
    "Allegro", "Andante con moto", "Lento", "Vivace assai", "Moderato", "Largo e mesto",
    "Presto", "Allegretto grazioso", "Mässig bewegt", "Très lent", "Con fuoco", "Adagio",
]  # fmt: skip
WORDS = [
    "dolce", "espressivo", "cantabile", "rit.", "a tempo", "legato", "sempre staccato",
    "poco rall.", "marcato", "cresc.", "dim.", "con sordino", "più mosso", "m.d.", "leggiero",
    "sotto voce", "Fine", "molto", "pizz.", "arco", "calando", "simile", "smorz.", "2da volta",
]  # fmt: skip
SYLLABLES = [
    "A -- ve", "lu -- ce", "mein", "Herz", "o", "love", "si -- lent", "ci -- e -- lo",
    "Früh -- ling", "the", "morn -- ing", "je", "t'ai -- me", "bel -- la", "no -- che",
    "star,", "sing", "glo -- ri -- a", "Nacht", "und", "rose", "a -- mor.", "sau -- da -- de",
    "é", "che", "sweet -- ly", "hills;", "ge -- hen", "di", "qui",
]  # fmt: skip
DYNAMICS = ["pp", "p", "mp", "mf", "f", "ff", "sf", "fp", "sfz", "ppp"]
ARTICULATIONS = ["-.", "->", "--", "-^", "-!", "\\fermata", "\\trill", "\\turn", "\\mordent"]
CLEFS = {"treble": 34, "bass": 22, "alto": 28, "tenor": 26, "treble_8": 27}
"""The middle line of each clef, in steps from C0 (treble_8 as it sounds)."""


@dataclass
class Item:
    """A note, chord or rest of one voice, with what is written after it."""

    length: str
    steps: list[int] = field(default_factory=list)
    before: str = ""
    after: str = ""
    opens: str = ""  # a tuplet begun before it
    closes: str = ""
    melisma: bool = False  # takes no syllable of its own

    def text(self, names: list[str]) -> str:
        """The item as LilyPond writes it, with these note names (none: a rest)."""
        head = "r" if not names else names[0] if len(names) == 1 else f"<{' '.join(names)}>"
        return f"{self.opens}{self.before}{head}{self.length}{self.after}{self.closes}"


@dataclass
class Voice:
    """How one voice behaves: its place, its rhythms and how often each sign stands in it."""

    clef: str
    centre: int
    palette: dict[int, list]
    chords: float
    rests: float
    signs: dict[str, float]
    stem: str = ""
    reach: int = 6  # how far from its middle it wanders, in steps


def pitch_name(step: int, fifths: int, alter: int = 0) -> str:
    """The LilyPond name of a step (from C0) in a key, moved by ``alter`` half tones."""
    letter = STEPS[step % 7]
    order = SHARPS.index(letter)
    own = 1 if order < fifths else -1 if 6 - order < -fifths else 0
    sign = max(-2, min(2, own + alter))
    octave = step // 7 - 3
    marks = "'" * octave if octave > 0 else "," * -octave
    return letter + ("is" * sign if sign > 0 else "es" * -sign) + marks


class Composer:
    """One piece, drawn from one seed."""

    def __init__(self, seed: str) -> None:
        self.rng = random.Random(seed)
        rng = self.rng
        self.bars = rng.randint(12, 32)
        self.metres = [rng.choice(COMMON)] * self.bars
        self.keys = [rng.randint(-5, 5)] * self.bars
        if rng.random() < 0.35:
            self._change(self.metres, rng.choice(COMMON))
        if rng.random() < 0.35:
            self._change(self.keys, rng.randint(-5, 5))
        self.minor = rng.random() < 0.4
        self.upbeat = rng.random() < 0.25
        self.barlines = self._barlines()
        self.tied: list[str] = []
        """The names of the notes a tie leads from, in the voice being written."""

    def _change(self, values: list, new: object) -> None:
        at = self.rng.randint(4, self.bars - 4)
        values[at:] = [new] * (self.bars - at)

    def _barlines(self) -> dict[int, str]:
        """What is written before a bar, by its index: repeats and double bars, all staves."""
        rng, found = self.rng, {}
        start = rng.randint(1, 4)
        end = rng.randint(start + 3, self.bars - 3)
        if rng.random() < 0.4:
            found[start] = "\\repeat volta 2 {"
            found[end] = "}"
            if rng.random() < 0.5:
                found |= {end: "} \\alternative { {", end + 1: "} {", end + 2: "} }"}
        if rng.random() < 0.3:
            found.setdefault(rng.randint(5, self.bars - 1), '\\bar "||"')
        return found

    def voice(self, clef: str, shift: int = 0, **signs: float) -> Voice:
        """A voice in a clef, ``shift`` steps from its middle line, with signs this frequent."""
        rng = self.rng
        rate = {name: most * rng.choice([0, 0.3, 1]) for name, most in signs.items()}
        rare = rng.random() < 0.5
        plain = PLAIN if rare else PLAIN[:6]
        palette = {
            2: rng.sample(plain, 3),
            4: rng.sample(PLAIN_TWO, 2),
            3: rng.sample(DOTTED if rare else DOTTED[:6], 3),
            6: DOTTED_TWO,
        }
        return Voice(
            clef,
            CLEFS[clef] + shift,
            palette,
            rng.choice([0, 0, 0.2, 0.6]),
            rng.choice([0, 0.05, 0.15]),
            rate,
        )

    def _bar(self, voice: Voice, metre: str) -> list[Item]:
        rng, beats, items = self.rng, list(METRES[metre]), []
        while beats:
            beat = beats.pop(0)
            if beats and beats[0] == beat and rng.random() < 0.3:
                beats.pop(0)
                beat *= 2
            for part in rng.choice(voice.palette[beat]):
                if isinstance(part, tuple):
                    ratio, lengths = part
                    inner = [Item(length) for length in lengths]
                    inner[0].opens, inner[-1].closes = f"\\tuplet {ratio} {{ ", " }"
                    items += inner
                else:
                    items.append(Item(part))
        return items

    def _pitches(self, voice: Voice, items: list[Item]) -> None:
        """A walk about the voice's middle, with chords below its notes and some rests."""
        rng, here = self.rng, voice.centre
        for item in items:
            if rng.random() < voice.rests:
                continue
            here += rng.choice([-4, -2, -1, -1, 0, 1, 1, 2, 4])
            here += (voice.centre - here) // 3 if abs(here - voice.centre) > voice.reach else 0
            item.steps = [here]
            if rng.random() < voice.chords:
                item.steps += [here - gap for gap in rng.choice([(2,), (2, 4), (3, 5), (7,), (1,)])]

    def _runs(self, items: list[Item], rate: float, most: int) -> list[tuple[int, int]]:
        """Where something begins and ends over a few notes, never two at once."""
        rng, found, index = self.rng, [], 0
        while index < len(items) - 1:
            last = index + rng.randint(1, most)
            wanted = rng.random() < rate and last < len(items)
            if wanted and items[index].steps and items[last].steps:
                found.append((index, last))
                index = last + 1
                continue
            index += 1
        return found

    def _sign(self, voice: Voice, items: list[Item]) -> None:
        rng, rate = self.rng, voice.signs.get
        for first, last in self._runs(items, rate("slur", 0), 7):
            items[first].after += "("
            items[last].after += ")"
            for item in items[first + 1 : last + 1]:
                item.melisma = True
        for first, last in self._runs(items, rate("hairpin", 0), 6):
            items[first].after += rng.choice(["\\<", "\\>"])
            items[last].after += rng.choice(["\\!", "\\!", "\\" + rng.choice(DYNAMICS)])
        for first, last in self._runs(items, rate("pedal", 0), 8):
            items[first].after += "\\sustainOn"
            items[last].after += "\\sustainOff"
        for item, after in pairwise(items):
            if item.steps and after.steps and rng.random() < rate("tie", 0):
                after.steps = list(item.steps)
                item.after += "~"
                after.melisma = True
        for item in items:
            if item.steps:
                self._mark(item, rate)

    def _mark(self, item: Item, rate: Callable[[str, float], float]) -> None:
        rng = self.rng
        if rng.random() < rate("articulation", 0):
            item.after += rng.choice(ARTICULATIONS[: rng.choice([3, 5, 9])])
        if rng.random() < rate("dynamic", 0) and "\\" not in item.after:
            item.after += "\\" + rng.choice(DYNAMICS)
        if rng.random() < rate("words", 0):
            word = rng.choice(WORDS)
            item.after += rng.choice("^_") + rng.choice(
                [f'"{word}"', f'\\markup \\italic "{word}"']
            )
        if rng.random() < rate("fingering", 0):
            item.after += "".join(f"-{n}" for n in sorted(rng.sample(range(1, 6), 1)))
        if rng.random() < rate("grace", 0):
            kind = rng.choice(["\\acciaccatura", "\\appoggiatura", "\\grace"])
            step = item.steps[0]
            small = [f"{{{step + 1}}}8"]
            if kind == "\\grace":
                small = [f"{{{step - 1}}}16", f"{{{step + 1}}}16"]
            item.before = f"{kind} {{ {' '.join(small)} }} "

    def line(self, voice: Voice, lead: bool) -> tuple[str, int]:
        """One voice's whole music, and how many syllables may be sung to it."""
        rng = self.rng
        bars = [self._bar(voice, metre) for metre in self.metres]
        pickup = [Item(rng.choice(["8", "4"]))] if self.upbeat else []
        if pickup:
            pickup[0].length = "8" if METRES[self.metres[0]][0] == 3 else "4"
        items = pickup + [item for bar in bars for item in bar]
        self._pitches(voice, items)
        items[-1].steps = items[-1].steps or [voice.centre]
        self._sign(voice, items)
        text = [f'\\clef "{voice.clef}" {self._key(0)} \\time {self.metres[0]}']
        if lead:
            text.append(f'\\tempo "{rng.choice(TEMPOS)}"' + rng.choice(["", " 4 = 96"]))
        text.append(voice.stem)
        if pickup:
            text.append(f"\\partial {pickup[0].length} {self._written(pickup, 0)} |")
        silent = rng.random() < 0.3
        high = (
            rng.randrange(2, self.bars - 1) if rng.random() < voice.signs.get("ottava", 0) else -1
        )
        for index, bar in enumerate(bars):
            text.append(self._between(index, voice, lead))
            plain = not any(item.after or item.before or item.melisma for item in bar)
            if silent and plain and rng.random() < 0.5:
                text.append(f"R1*{self.metres[index]} |")
                for item in bar:
                    item.steps = []
            elif index == high:
                for item in bar:
                    item.steps = [step + 7 for step in item.steps]
                text.append(f"\\ottava #1 {self._written(bar, index)} \\ottava #0 |")
            else:
                text.append(self._written(bar, index) + " |")
        text.append('\\bar "|."')
        sung = sum(1 for item in items if item.steps and not item.melisma)
        return "\n  ".join(part for part in text if part), sung

    def _between(self, index: int, voice: Voice, lead: bool) -> str:
        """What stands between two bars: a bar line, a new key, metre, clef or tempo."""
        if not index:
            return ""
        rng, parts = self.rng, [self.barlines.get(index, "")]
        if self.keys[index] != self.keys[index - 1]:
            parts.append(self._key(index))
        if self.metres[index] != self.metres[index - 1]:
            parts.append(f"\\time {self.metres[index]}")
        if rng.random() < voice.signs.get("reclef", 0):
            old = CLEFS[voice.clef]
            voice.clef = {"treble": "bass", "bass": "treble"}.get(voice.clef, voice.clef)
            if CLEFS[voice.clef] != old:
                parts.append(f"\\clef {voice.clef}")
        if lead and rng.random() < 0.04:
            parts.append(f'\\tempo "{rng.choice(TEMPOS)}"')
        return " ".join(part for part in parts if part)

    def _key(self, index: int) -> str:
        return f"\\key {KEYS[self.keys[index]][self.minor]} \\{'minor' if self.minor else 'major'}"

    def _written(self, items: list[Item], index: int) -> str:
        rng, fifths, words = self.rng, self.keys[index], []
        for item in items:
            alter = rng.choice([-1, 1]) if rng.random() < 0.06 else 0
            names = [pitch_name(step, fifths, alter if not n else 0) for n, step in
                     enumerate(item.steps)]  # fmt: skip
            names = self.tied or names
            self.tied = names if "~" in item.after else []
            text = item.text(sorted(set(names), key=names.index))
            for step in range(60):
                text = text.replace(f"{{{step}}}", pitch_name(step, fifths))
            words.append(text)
        return " ".join(words)

    def lyrics(self, count: int) -> str:
        """About as many syllables as the notes that take one."""
        found: list[str] = []
        while sum(1 for word in found for part in word.split() if part != "--") < count:
            found.append(self.rng.choice(SYLLABLES))
        return " ".join(found)

    def staff(self, *voices: Voice, lead: bool = False, name: str = "", sung: int = 0) -> str:
        """A staff of one voice or two, with ``sung`` verses under it."""
        rng, title = self.rng, f' \\with {{ instrumentName = "{name}" }}' if name else ""
        if len(voices) == 1:
            music, count = self.line(voices[0], lead)
            label = f"v{rng.randrange(10**6)}".translate(str.maketrans("0123456789", "abcdefghij"))
            text = f'\\new Staff{title} \\new Voice = "{label}" {{\n  {music}\n}}'
            for _verse in range(sung):
                text += f'\n\\new Lyrics \\lyricsto "{label}" {{ {self.lyrics(count)} }}'
            return text
        voices[0].stem, voices[1].stem = "\\voiceOne", "\\voiceTwo"
        voices[1].clef = voices[0].clef
        for voice in voices:
            voice.signs["reclef"] = 0
            voice.reach = 3
        parts = [f"\\new Voice {{\n  {self.line(voice, lead and voice is voices[0])[0]}\n}}"
                 for voice in voices]  # fmt: skip
        return f"\\new Staff{title} <<\n" + "\n".join(parts) + "\n>>"

    def _piano(self, lead: bool) -> str:
        rng = self.rng
        common = {"slur": 0.12, "tie": 0.06, "articulation": 0.25, "fingering": 0.3}
        right = self.voice("treble", rng.randint(-2, 4), dynamic=0.08, hairpin=0.06, words=0.05,
                           grace=0.06, ottava=0.6, **common)  # fmt: skip
        left = self.voice("bass", rng.randint(-3, 2), pedal=0.12, reclef=0.08, words=0.02, **common)
        upper = [right]
        if rng.random() < 0.3:
            right.centre += 3
            upper.append(self.voice("treble", -4, tie=0.06))
        return (
            "\\new PianoStaff <<\n"
            + self.staff(*upper, lead=lead)
            + "\n"
            + self.staff(left)
            + "\n>>"
        )

    def _solo(self, clef: str, name: str, lead: bool, **more: float) -> str:
        voice = self.voice(clef, 0, slur=0.15, tie=0.05, articulation=0.25, dynamic=0.06,
                           hairpin=0.06, words=0.05, grace=0.05, **more)  # fmt: skip
        return self.staff(voice, lead=lead, name=name)

    def _song(self) -> str:
        voice = self.voice("treble", 0, slur=0.1, tie=0.05, dynamic=0.04, words=0.03)
        voice.chords = 0
        sung = self.staff(voice, lead=True, sung=self.rng.choice([1, 1, 2, 3]))
        return f"<<\n{sung}\n{self._piano(False)}\n>>"

    def _choir(self) -> str:
        women = [self.voice("treble", 2, slur=0.08, tie=0.04), self.voice("treble", -4)]
        alone = self.voice("treble", 0, slur=0.1, tie=0.05, dynamic=0.04)
        men = [self.voice("bass", 3), self.voice("bass", -3, slur=0.06)]
        for voice in (*women, alone, *men):
            voice.chords = 0
        top = self.staff(alone, lead=True, sung=self.rng.choice([1, 2, 4]))
        return f"\\new ChoirStaff <<\n{top}\n{self.staff(*women)}\n{self.staff(*men)}\n>>"

    def _guitar(self) -> str:
        upper = self.voice("treble_8", 3, fingering=0.4, slur=0.08, articulation=0.1, words=0.03)
        lower = self.voice("treble_8", -5, fingering=0.2)
        voices = [upper, lower] if self.rng.random() < 0.7 else [upper]
        return self.staff(*voices, lead=True)

    def _quartet(self) -> str:
        parts = [("treble", "Vl. 1"), ("treble", "Vl. 2"), ("alto", "Vla."), ("bass", "Vc.")]
        staves = [self._solo(clef, name, not n) for n, (clef, name) in enumerate(parts)]
        return "\\new StaffGroup <<\n" + "\n".join(staves) + "\n>>"

    def _duet(self) -> str:
        name, clef = self.rng.choice(
            [("Flauto", "treble"), ("Viola", "alto"), ("Fagotto", "tenor")]
        )
        return f"<<\n{self._solo(clef, name, True)}\n{self._piano(False)}\n>>"

    def piece(self) -> str:
        """The whole file."""
        rng = self.rng
        kind = rng.choice(["piano", "piano", "song", "choir", "guitar", "quartet", "duet", "solo"])
        music = {
            "piano": lambda: self._piano(True),
            "song": self._song,
            "choir": self._choir,
            "guitar": self._guitar,
            "quartet": self._quartet,
            "duet": self._duet,
            "solo": lambda: self._solo(
                rng.choice(["treble", "bass", "tenor"]), "", True, reclef=0.03
            ),
        }[kind]()
        size = rng.choice([14, 16, 17, 18, 20, 20, 20, 23])
        paper = rng.choice(["a4", "a4", "letter", "a5"])
        ragged = rng.choice(["##f", "##f", "##f", "##t"])
        return (
            '\\version "2.26.0"\n'
            f'#(set-default-paper-size "{paper}")\n'
            f"#(set-global-staff-size {size})\n"
            f'\\header {{ title = "{kind.capitalize()}" composer = "Anon." tagline = ##f }}\n'
            f"\\paper {{ indent = {rng.choice([0, 10, 15])}\\mm ragged-right = {ragged} }}\n"
            f"\\score {{\n{music}\n\\layout {{ }}\n}}\n"
        )


def engrave(folder: Path, lilypond: str) -> str:
    """The piece's PDF made beside its ``.ly``; what LilyPond complained of, if anything."""
    done = subprocess.run(
        [lilypond, "-s", "-l", "WARNING", "-o", str(folder / f"{folder.name}-a4"),
         str(folder / f"{folder.name}.ly")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )  # fmt: skip
    return done.stderr.strip()


def main() -> int:
    """Write the pieces, engrave them and list them."""
    cli = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    cli.add_argument("--seed", type=int, required=True, help="another seed, other pieces")
    cli.add_argument("--count", type=int, default=20)
    cli.add_argument("--set", choices=("train", "test"), required=True, dest="set_name")
    cli.add_argument("--lilypond", default=shutil.which("lilypond"))
    cli.add_argument("--workers", type=int, default=4)
    args = cli.parse_args()
    if not args.lilypond:
        cli.error("LilyPond is not on the PATH: give it with --lilypond")
    folders = []
    for number in range(1, args.count + 1):
        name = f"rnd-{args.seed}-{number:02}"
        folder = BENCHMARK / args.set_name / KIND / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.ly").write_text(Composer(name).piece(), encoding="utf-8", newline="\n")
        folders.append(folder)
    with ThreadPoolExecutor(args.workers) as pool:
        for folder, said in zip(
            folders, pool.map(lambda f: engrave(f, args.lilypond), folders), strict=True
        ):
            print(folder.name, "ok" if not said else said.splitlines()[0], flush=True)
    add_to_benchmark(args.set_name, [folder.name for folder in folders])
    return 0


def add_to_benchmark(set_name: str, names: list[str], file: Path = BENCHMARK_FILE) -> None:
    """List the pieces made among the synthetic pieces of a set, beside those it has.

    Raises:
        ValueError: If one of them is already a piece of the other set.
    """
    listed = json.loads(file.read_text(encoding="utf-8"))
    other = "test" if set_name == "train" else "train"
    if set(names) & set(listed[other][KIND]):
        raise ValueError(f"pieces of this seed are in the {other} set already")
    listed[set_name][KIND] = sorted({*listed[set_name][KIND], *names})
    text = json.dumps(listed, indent=2, ensure_ascii=False) + "\n"
    file.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())
