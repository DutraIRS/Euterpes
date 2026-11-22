"""Render short narrated videos of the real program, for the website.

Run with:  python tools/videos.py [--webm] [name ...]

With no names every clip in ``tools/video_scripts`` is made. Each ``<name>.json`` there lists
steps; a step has the words to say (``say``) and the id of what to do on screen while they are
spoken (``action``, see ``tools/video_actions.py``). The clips are rendered from the real main
window, offscreen, with a clock that only moves when a frame is drawn: playback, practice and
the tuner are the real code, and no sound card or microphone is opened. A small circle shows
where the "mouse" acts.

Narration is made on this computer by Piper (``pip install piper-tts`` into ``.venv``; it is in
``requirements-dev.txt`` only) with one voice model kept in ``build/voices`` (not committed;
see ``VOICE``). The sound of the music is the program's own synthesiser, mixed quietly under the
voice. Pictures go to ffmpeg, which must be on the PATH.

Output, in ``website/assets/videos``: ``<name>.mp4`` (H.264 and AAC, 1280x720 at most, with
the index at the front for streaming), ``<name>.jpg`` (the poster), ``<name>.vtt`` (captions
from the narration), an optional ``<name>.webm`` and ``manifest.json``.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "tools" / "video_scripts"
OUT = ROOT / "website" / "assets" / "videos"
VOICES = ROOT / "build" / "voices"
VOICE = "en_GB-alba-medium"
"""The Piper voice: a British English woman (CC BY 4.0, from the rhasspy/piper-voices set)."""

VOICE_OF_LOCALE = {
    "en": "en_GB-alba-medium",
    "ar": "ar_JO-kareem-medium",
    "de": "de_DE-thorsten-high",
    "es": "es_ES-sharvard-medium",
    "fr": "fr_FR-siwis-medium",
    "it": "it_IT-serena-medium",
    "ja": "ja_JP-hi_fi_captain-medium",
    "ko": "ko_KR-kss-medium",
    "pt_BR": "pt_BR-faber-medium",
    "ru": "ru_RU-dmitri-medium",
    "zh_CN": "zh_CN-huayan-medium",
}
"""One Piper voice per narrated language, keyed as the website's locales are."""

FPS = 30
SIZE = (1280, 720)
RATE = 44100
"""The sample rate of the finished sound."""

PAUSE = 0.7
"""Seconds of quiet after each step's words, so the screen can be taken in."""
CARD_SECONDS = 2.6
"""The least time the title card is shown."""
INTRO_AT = 0.3
"""When the intro is spoken over the title card, in seconds."""
MUSIC_GAIN = 0.2
"""How loud the music is, as a share of full scale, under the voice."""

THEMES = ("light", "dark")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


class ScriptError(ValueError):
    """A video script that does not follow the format."""


@dataclass(frozen=True, slots=True)
class Step:
    """One thing said and done."""

    say: str
    action: str
    args: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Script:
    """A clip, as its JSON file describes it."""

    name: str
    title: str
    intro: str
    theme: str
    piece: str | None
    text: str | None
    poster_step: int
    steps: tuple[Step, ...]


@dataclass(frozen=True, slots=True)
class Cue:
    """One caption: shown from ``start`` to ``end`` seconds."""

    start: float
    end: float
    text: str


# The format -------------------------------------------------------------------------------


def _step_problems(index: int, step: object, known: frozenset[str] | None) -> list[str]:
    label = f"step {index + 1}"
    if not isinstance(step, dict):
        return [f"{label} is not an object"]
    found = []
    say = step.get("say")
    if not isinstance(say, str) or not say.strip():
        found.append(f"{label} needs words to say")
    action = step.get("action")
    if not isinstance(action, str) or not action:
        found.append(f"{label} needs an action id")
    elif known is not None and action not in known:
        found.append(f"{label} uses the unknown action {action!r}")
    if not isinstance(step.get("args", {}), dict):
        found.append(f"{label} has arguments that are not an object")
    for key in step:
        if key not in ("say", "action", "args"):
            found.append(f"{label} has the unknown key {key!r}")
    return found


def problems(data: object, known: frozenset[str] | None = None) -> list[str]:
    """What is wrong with a decoded script; an empty list when it is fine."""
    if not isinstance(data, dict):
        return ["the script is not an object"]
    found = [
        f"{key!r} must be text"
        for key in ("name", "title", "intro")
        if not isinstance(data.get(key), str) or not data[key].strip()
    ]
    if data.get("theme", "light") not in THEMES:
        found.append(f"'theme' must be one of {', '.join(THEMES)}")
    for key in ("piece", "text"):
        if key in data and not isinstance(data[key], str):
            found.append(f"{key!r} must be text")
    if "piece" in data and "text" in data:
        found.append("give either 'piece' or 'text', not both")
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        return [*found, "'steps' must be a list with at least one step"]
    for index, step in enumerate(steps):
        found += _step_problems(index, step, known)
    poster = data.get("poster_step", 0)
    if not isinstance(poster, int) or not 0 <= poster < len(steps):
        found.append("'poster_step' must be the number of a step, counting from 0")
    return found


def load_script(path: Path, known: frozenset[str] | None = None) -> Script:
    """Read and check a script file.

    Raises:
        ScriptError: If the file does not follow the format.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ScriptError(f"{path.name}: {error}") from error
    found = problems(data, known)
    if not found:
        found = [] if data["name"] == path.stem else ["'name' must be the file's name"]
    if found:
        raise ScriptError(f"{path.name}: " + "; ".join(found))
    steps = tuple(Step(s["say"], s["action"], dict(s.get("args", {}))) for s in data["steps"])
    return Script(
        name=data["name"],
        title=data["title"],
        intro=data["intro"],
        theme=data.get("theme", "light"),
        piece=data.get("piece"),
        text=data.get("text"),
        poster_step=data.get("poster_step", 0),
        steps=steps,
    )


# Captions -----------------------------------------------------------------------------------


def timestamp(seconds: float) -> str:
    """A WebVTT time, ``hh:mm:ss.mmm``."""
    milliseconds = round(max(seconds, 0.0) * 1000)
    hours, rest = divmod(milliseconds, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    return f"{hours:02d}:{minutes:02d}:{rest // 1000:02d}.{rest % 1000:03d}"


def caption_cues(text: str, start: float, duration: float) -> list[Cue]:
    """Split spoken text into one cue per sentence, timed by how long each is."""
    parts = [part.strip() for part in _SENTENCE.split(text.strip()) if part.strip()]
    total = sum(len(part) for part in parts) or 1
    cues, at = [], start
    for part in parts:
        length = duration * len(part) / total
        cues.append(Cue(at, at + length, part))
        at += length
    return cues


def vtt(cues: list[Cue]) -> str:
    """A WebVTT file for these cues."""
    blocks = ["WEBVTT", ""]
    for number, cue in enumerate(cues, 1):
        blocks.append(str(number))
        blocks.append(f"{timestamp(cue.start)} --> {timestamp(cue.end)}")
        blocks.append(cue.text)
        blocks.append("")
    return "\n".join(blocks)


# Narration ------------------------------------------------------------------------------------


class Narrator:
    """Speaks text with Piper, keeping each clip's sound so a second run is quick."""

    def __init__(self, folder: Path = VOICES, voice: str = VOICE) -> None:
        self._folder = folder
        self._voice = voice
        self._model: Any = None

    def _load(self) -> Any:
        if self._model is None:
            from piper import PiperVoice

            self._model = PiperVoice.load(str(self._folder / f"{self._voice}.onnx"))
        return self._model

    def speak(self, text: str) -> tuple[np.ndarray, int]:
        """The spoken text as float32 samples within -1 to 1, and their sample rate."""
        key = hashlib.sha256(f"{self._voice}|1.05|{text}".encode()).hexdigest()[:20]
        cached = self._folder / "cache" / f"{key}.wav"
        if not cached.exists():
            from piper import SynthesisConfig

            cached.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(cached), "wb") as writer:
                self._load().synthesize_wav(
                    text, writer, syn_config=SynthesisConfig(length_scale=1.05)
                )
        return read_wav(cached)


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    """Samples (float32, mono) and the sample rate of a 16-bit WAV file."""
    with wave.open(str(path), "rb") as reader:
        rate = reader.getframerate()
        raw = reader.readframes(reader.getnframes())
        channels = reader.getnchannels()
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return (pcm.reshape(-1, channels).mean(axis=1) if channels > 1 else pcm), rate


def write_wav(path: Path, samples: np.ndarray, rate: int = RATE) -> None:
    """Write mono float samples as a 16-bit WAV file."""
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        writer.writeframes(pcm.tobytes())


def resample(samples: np.ndarray, rate: int, target: int = RATE) -> np.ndarray:
    """Samples at another rate, by linear interpolation: enough for speech."""
    if rate == target:
        return samples
    count = round(len(samples) * target / rate)
    return np.interp(
        np.linspace(0, len(samples) - 1, count), np.arange(len(samples)), samples
    ).astype(np.float32)


def mix(
    seconds: float,
    voice: list[tuple[float, np.ndarray]],
    music: np.ndarray | None,
    extra: np.ndarray | None,
) -> np.ndarray:
    """All the sound of a clip: the voice at its times, music and other sound underneath.

    Args:
        seconds: The length of the clip.
        voice: Each spoken piece with its start, in seconds, as samples at :data:`RATE`.
        music: The program's own music at :data:`RATE`, or None.
        extra: The tone and other live sound at :data:`RATE`, or None.
    """
    total = round(seconds * RATE)
    out = np.zeros(total, dtype=np.float32)
    for track, gain in ((music, MUSIC_GAIN), (extra, 0.25)):
        if track is not None and len(track):
            track = track[:total]
            peak = float(np.max(np.abs(track))) or 1.0
            out[: len(track)] += track / peak * gain
    for start, samples in voice:
        begin = round(start * RATE)
        end = min(begin + len(samples), total)
        out[begin:end] += samples[: end - begin] * 0.9
    return np.clip(out, -1.0, 1.0)


# ffmpeg -----------------------------------------------------------------------------------------


def start_encoder(path: Path) -> subprocess.Popen[bytes]:
    """An ffmpeg that takes raw RGB frames on its input and writes a silent H.264 file."""
    command = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-pix_fmt", "yuv420p",
        "-g", str(FPS * 4), str(path),
    ]  # fmt: skip
    return subprocess.Popen(command, stdin=subprocess.PIPE)


def run_ffmpeg(*arguments: str) -> None:
    """Run ffmpeg quietly, and raise if it fails."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *arguments], check=True)


def mux(silent: Path, sound: Path, out: Path, webm: bool) -> None:
    """Put the sound under the picture: the MP4, and with ``webm`` a WebM as well."""
    run_ffmpeg(
        "-i", str(silent), "-i", str(sound), "-c:v", "copy", "-c:a", "aac", "-b:a", "96k",
        "-movflags", "+faststart", "-shortest", str(out),
    )  # fmt: skip
    if webm:
        run_ffmpeg(
            "-i", str(silent), "-i", str(sound), "-c:v", "libvpx-vp9", "-crf", "38", "-b:v", "0",
            "-c:a", "libopus", "-b:a", "64k", "-shortest", str(out.with_suffix(".webm")),
        )  # fmt: skip


# The manifest -------------------------------------------------------------------------------


def manifest_entry(script: Script, seconds: float, webm: bool) -> dict[str, Any]:
    """What the website needs to know about one finished English clip."""
    return manifest_entry_for(script, seconds, webm, "en", script.name)


def manifest_entry_for(
    script: Script, seconds: float, webm: bool, locale: str, stem: str
) -> dict[str, Any]:
    """What the website needs to know about one finished clip, in any language."""
    entry: dict[str, Any] = {
        "name": script.name,
        "locale": locale,
        "title": script.title,
        "duration": round(seconds, 1),
        "video": f"{stem}.mp4",
        "poster": f"{stem}.jpg",
        "captions": f"{stem}.vtt",
        "width": SIZE[0],
        "height": SIZE[1],
    }
    if webm:
        entry["webm"] = f"{stem}.webm"
    return entry


def update_manifest(entries: list[dict[str, Any]], order: list[str]) -> None:
    """Merge new entries into ``manifest.json``, keeping the scripts' order.

    The file lists every clip of every language, English first; entries are told
    apart by their name and locale.
    """
    path = OUT / "manifest.json"
    known: dict[str, dict[str, Any]] = {}
    if path.exists():
        known = {
            f"{item['name']}#{item.get('locale', 'en')}": item
            for item in json.loads(path.read_text(encoding="utf-8"))
        }
    known.update({f"{item['name']}#{item.get('locale', 'en')}": item for item in entries})
    ranks = {name: rank for rank, name in enumerate(order)}
    ordered = sorted(
        known.values(),
        key=lambda item: (
            item.get("locale", "en") != "en",
            ranks.get(item["name"], len(order)),
            item.get("locale", "en"),
        ),
    )
    path.write_text(json.dumps(ordered, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# Making a clip ------------------------------------------------------------------------------


def script_names() -> list[str]:
    """The names of every script, in the order the clips are listed."""
    wanted = ["tour", "edit-on-the-staff", "practice", "tuner", "library-and-import"]
    found = sorted(path.stem for path in SCRIPTS.glob("*.json"))
    return [name for name in wanted if name in found] + [n for n in found if n not in wanted]


def narrate(script: Script, narrator: Narrator) -> tuple[list[tuple[np.ndarray, int]], list[float]]:
    """The intro and every step spoken: the sound of each, and each one's length in seconds."""
    clips = [narrator.speak(script.intro), *(narrator.speak(s.say) for s in script.steps)]
    return clips, [len(samples) / rate for samples, rate in clips]


LOCALE_STRINGS = ROOT / "tools" / "site_locales"
"""Where the website's locale catalogues live, the source of translated narration."""


def localized_script(script: Script, locale: str) -> Script:
    """The same clip with its words in the locale, spoken text in site_locales.

    Raises:
        ScriptError: If the locale's catalogue has no ``videos`` block or misses a string.
    """
    if locale == "en":
        return script
    catalogue = json.loads((LOCALE_STRINGS / f"{locale}.json").read_text(encoding="utf-8"))
    words = catalogue.get("videos")
    if not isinstance(words, dict):
        raise ScriptError(f"{locale}.json has no 'videos' block")
    try:
        intro = words[f"{script.name}_intro"]
        steps = [(words[f"{script.name}_{i}"], step) for i, step in enumerate(script.steps)]
    except KeyError as error:
        raise ScriptError(f"{locale}.json is missing the video string {error}") from error
    title = words.get(f"{script.name}_title", script.title)
    return Script(
        name=script.name,
        title=title,
        intro=intro,
        theme=script.theme,
        piece=script.piece,
        text=script.text,
        poster_step=script.poster_step,
        steps=tuple(Step(say, step.action, step.args) for say, step in steps),
    )


def make_clip(
    name: str,
    narrator: Narrator,
    webm: bool,
    locale: str = "en",
    base: Script | None = None,
) -> dict[str, Any]:
    """Render, narrate, mix and encode one clip. Returns its manifest entry.

    Args:
        name: The clip's name, as its English script file spells it.
        narrator: The voice; it must already speak the locale's language.
        webm: Also write a WebM beside the MP4.
        locale: The website locale of the words: 'en', 'de', 'pt_BR'...
        base: The English script, loaded once when several locales are made.
    """
    from tools import video_actions, video_stage

    script = localized_script(
        base or load_script(SCRIPTS / f"{name}.json", frozenset(video_actions.ACTIONS)), locale
    )
    stem = name if locale == "en" else f"{name}.{locale}"
    clips, lengths = narrate(script, narrator)
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="euterpes-video-") as work:
        folder = Path(work)
        rendered = video_stage.render(script, lengths, folder / "silent.mp4")
        voice = [(INTRO_AT, resample(*clips[0]))]
        for start, clip in zip(rendered.step_starts, clips[1:], strict=True):
            voice.append((start, resample(*clip)))
        sound = mix(rendered.seconds, voice, rendered.music, rendered.extra)
        write_wav(folder / "sound.wav", sound)
        mux(folder / "silent.mp4", folder / "sound.wav", OUT / f"{stem}.mp4", webm)
        rendered.poster.save(str(OUT / f"{stem}.jpg"), "JPG", 88)
    cues = [
        cue
        for step, start, length in zip(script.steps, rendered.step_starts, lengths[1:], strict=True)
        for cue in caption_cues(step.say, start, length)
    ]
    cues = caption_cues(script.intro, INTRO_AT, lengths[0]) + cues
    (OUT / f"{stem}.vtt").write_text(vtt(cues), encoding="utf-8")
    return manifest_entry_for(script, rendered.seconds, webm, locale, stem)


def main(argv: list[str]) -> int:
    """Make the named clips, or all of them, in English; --locales adds the translations."""
    webm = "--webm" in argv
    locales = ("en",) if "--locales" not in argv else ("en", *VOICE_OF_LOCALE)
    names = [arg for arg in argv if not arg.startswith("--")] or script_names()
    entries = []
    for locale in locales:
        narrator = Narrator(voice=VOICE_OF_LOCALE[locale])
        for name in names:
            base = None
            if locale != "en":
                from tools import video_actions

                base = load_script(SCRIPTS / f"{name}.json", frozenset(video_actions.ACTIONS))
            print("Making", name, locale, flush=True)
            try:
                entries.append(make_clip(name, narrator, webm, locale, base))
            except ScriptError as error:
                print("  skipped:", error, flush=True)
                continue
            stem = name if locale == "en" else f"{name}.{locale}"
            size = (OUT / f"{stem}.mp4").stat().st_size / 1e6
            print(f"  {entries[-1]['duration']} s, {size:.1f} MB", flush=True)
    update_manifest(entries, script_names())
    print("Videos written to", OUT)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main(sys.argv[1:]))
