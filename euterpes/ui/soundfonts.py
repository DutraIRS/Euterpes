"""The user's own soundfont: which file and presets are chosen, and the sounds built from them.

The choice lives in the preferences. Playback, the tuner's tone and the audio exports all ask
here, so they agree. A file that cannot be read never stops the program: the built-in sound
plays instead and the reason is handed back to be shown.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from euterpes import settings
from euterpes.dsp.offline import SynthFactory
from euterpes.dsp.sf2 import PresetInfo, SoundFont, SoundfontError
from euterpes.dsp.soundfont import SoundfontSynth
from euterpes.dsp.switching import SoundfontTone, SwitchingSynth, SwitchingTone
from euterpes.paths import ensure_dir, local_data_dir

log = logging.getLogger(__name__)

COPIES_FOLDER = "Soundfonts"
"""The folder, inside the program's local data, that holds copies the user asked for."""

_opened: tuple[Path, int, SoundFont] | None = None
_listeners: list[Callable[[], str]] = []


def copies_dir() -> Path:
    """Where copies of added soundfonts go."""
    return local_data_dir() / COPIES_FOLDER


def installed_fonts() -> list[Path]:
    """Every SoundFont 2 file copied into the program's own folder, sorted by name."""
    folder = copies_dir()
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.sf2"))


def preset_key(preset: PresetInfo) -> str:
    """A preset as it is kept in the preferences: ``bank:program``."""
    return f"{preset.bank}:{preset.program}"


def choose_preset(font: SoundFont, key: str) -> PresetInfo | None:
    """The preset a preference names, or None when it names none (or none the file has)."""
    try:
        bank, program = (int(part) for part in key.split(":"))
    except ValueError:
        return None
    return font.find_preset(bank, program)


def open_font(path: Path) -> SoundFont:
    """Open a soundfont, reusing the last one if the file is unchanged.

    Raises:
        SoundfontError: If the file is missing or not a usable SoundFont 2 file.
    """
    global _opened
    try:
        stamp = path.stat().st_mtime_ns
    except OSError as error:
        raise SoundfontError(f"{path.name} cannot be found: {error.strerror or error}") from error
    if _opened is None or _opened[:2] != (path, stamp):
        _opened = (path, stamp, SoundFont(path))
    return _opened[2]


def chosen_font() -> SoundFont | None:
    """The soundfont in the preferences, or None when there is none.

    Raises:
        SoundfontError: If the file cannot be used.
    """
    path = settings.get(settings.SOUNDFONT_PATH)
    return open_font(Path(path)) if path else None


def _synth_for(font: SoundFont, key: str, sample_rate: int) -> SoundfontSynth | None:
    preset = choose_preset(font, key)
    return SoundfontSynth(font, preset, sample_rate) if preset else None


def render_factory() -> SynthFactory | None:
    """Makes the chosen soundfont's synthesiser for exports, or None to use the built-in one."""
    key = settings.get(settings.SOUNDFONT_PLAYBACK)
    if not key:
        return None
    try:
        font = chosen_font()
    except SoundfontError as error:
        log.warning("Soundfont not used for export: %s", error)
        return None
    if font is None or choose_preset(font, key) is None:
        return None
    return lambda rate: _synth_for(font, key, rate)  # type: ignore[return-value]


def on_change(listener: Callable[[], str]) -> None:
    """Call ``listener`` whenever the soundfont choice changes. It returns a problem, or ""."""
    _listeners.append(listener)


def notify() -> str:
    """Tell the listeners that the choice changed. Returns the first problem they report."""
    problems = [listener() for listener in list(_listeners)]
    return next((problem for problem in problems if problem), "")


def apply(synth: SwitchingSynth, tone: SwitchingTone) -> str:
    """Make playback and the tuner's tone match the preferences.

    Returns:
        Why the soundfont could not be used, or an empty string when all is well.
    """
    try:
        font = chosen_font()
        playing = tuning = None
        if font is not None:
            playing = _synth_for(font, settings.get(settings.SOUNDFONT_PLAYBACK), synth.sample_rate)
            sounding = _synth_for(font, settings.get(settings.SOUNDFONT_TUNER), tone.sample_rate)
            tuning = SoundfontTone(sounding) if sounding else None
    except SoundfontError as error:
        log.warning("Soundfont not used: %s", error)
        synth.use(None)
        tone.use(None)
        return str(error)
    synth.use(playing)
    tone.use(tuning)
    return ""


def remember_copy(path: Path) -> Path:
    """Copy a soundfont into the program's folder and return the copy.

    Raises:
        OSError: If the copy cannot be made.
    """
    import shutil

    target = ensure_dir(copies_dir()) / path.name
    if target.resolve() != path.resolve():
        shutil.copy2(path, target)
    return target


def forget(path: Path) -> None:
    """Delete ``path`` if, and only if, it is one of the program's own copies."""
    try:
        if path.resolve().parent == copies_dir().resolve():
            path.unlink(missing_ok=True)
    except OSError:
        log.warning("Could not delete the copy %s", path, exc_info=True)
