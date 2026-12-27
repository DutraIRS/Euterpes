"""What a key is called in a list: on the desktop and in the Android app."""

from __future__ import annotations

from collections.abc import Callable

from euterpes.core import naming
from euterpes.core.lilypond.words import tonic_of
from euterpes.core.pitch import Key
from euterpes.core.text import N_

_SIGNS = {-2: "𝄫", -1: "♭", 0: "", 1: "♯", 2: "𝄪"}


def key_name(key: Key, system: str, gettext: Callable[[str], str] = lambda text: text) -> str:
    """A key's name, ``G major`` or ``E♭ minor``, its note named in one of the naming systems.

    The tonic's sign is the symbol, which reads the same in every language, and goes with the
    letter, so German letters can call B♭ B. ``gettext`` puts the words into the interface's
    language, and the two parts together as it does: Japanese leaves no space between them.
    """
    _ = gettext
    tonic = tonic_of(key)
    note = naming.named("CDEFGAB"[tonic.step] + _SIGNS[tonic.alter], system)
    mode = _(N_("minor")) if key.mode == "minor" else _(N_("major"))
    return _(N_("{note} {mode}")).format(note=note, mode=mode)
