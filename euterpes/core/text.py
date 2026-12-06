"""Marking interface text for translation without translating it.

The core produces messages for people, such as diagnostics. It cannot translate them, because
the language is chosen later and by another layer. It marks the English text with :func:`N_`,
keeps any values apart from it, and the interface translates and formats the two where they
are shown. ``tools/i18n.py`` finds the marked text.
"""

from __future__ import annotations


def N_(text: str) -> str:  # noqa: N802 - the gettext convention
    """Mark ``text`` for translation and return it unchanged."""
    return text


def NP_(singular: str, plural: str) -> tuple[str, str]:  # noqa: N802 - after N_
    """Mark a counted text for translation, as ``n_`` will look it up: its two English forms."""
    return singular, plural
