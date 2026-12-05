"""The chosen way of naming notes, for every place the interface shows one."""

from __future__ import annotations

from euterpes import settings
from euterpes.core import naming

_system = naming.LETTERS


def refresh() -> None:
    """Read the naming system from the settings: at start-up and when Options changes it."""
    global _system
    value = str(settings.get(settings.NOTE_NAMES))
    _system = value if value in naming.SYSTEMS else naming.LETTERS


def system() -> str:
    """The naming system now in use: ``letters``, ``german`` or ``solfege``."""
    return _system


def display(text: str) -> str:
    """A note or key name as the person chose to read it."""
    return naming.named(text, _system)
