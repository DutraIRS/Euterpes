"""Marking interface text for translation without translating it.

The core produces messages for people, such as diagnostics. It cannot translate them, because
the language is chosen later and by another layer. It marks the English text with :func:`N_`,
keeps any values apart from it, and the interface translates and formats the two where they
are shown. ``tools/i18n.py`` finds the marked text. An error raised for people to read does the
same through :class:`MarkedError`.
"""

from __future__ import annotations


def N_(text: str) -> str:  # noqa: N802 - the gettext convention
    """Mark ``text`` for translation and return it unchanged."""
    return text


def NP_(singular: str, plural: str) -> tuple[str, str]:  # noqa: N802 - after N_
    """Mark a counted text for translation, as ``n_`` will look it up: its two English forms."""
    return singular, plural


class MarkedError(Exception):
    """An error that says why in words for people: an English template, marked, and its values.

    ``str()`` gives the English. The interface translates ``message`` and formats ``values``
    into it (``euterpes.i18n.explained``); a value that is itself a marked error is translated
    the same way, so a reason can carry the reason beneath it. Mixed with a built-in error, it
    comes first: ``class AbcError(MarkedError, ValueError)``.
    """

    def __init__(self, message: str, **values: object) -> None:
        super().__init__(message)
        self.message = message
        self.values = values

    def __str__(self) -> str:
        return self.message.format(**self.values)
