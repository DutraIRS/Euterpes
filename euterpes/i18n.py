"""Interface languages.

Text shown to users goes through :func:`_` at the moment it is displayed. Constants at module
level are marked with :func:`N_`, which returns the text unchanged, and translated with ``_()``
where they are shown, because the language is chosen after import. Counted text uses
``n_(singular, plural, n)``, which applies the plural rules of each language. Placeholders are
``str.format`` names (``_("{n} bars").format(n=3)``), so translators can move them.

Catalogues live in ``euterpes/resources/locales/<code>.json`` and map the English text to the
translation, or to a list of plural forms for ``n_`` entries. ``tools/i18n.py`` collects the
strings and checks the catalogues. A missing or broken entry falls back to English.
"""

from __future__ import annotations

import json
import logging
import re
from typing import TYPE_CHECKING

from euterpes.core.text import N_, MarkedError
from euterpes.paths import resource_path

if TYPE_CHECKING:
    from PySide6.QtCore import QTranslator
    from PySide6.QtWidgets import QApplication

__all__ = ["LANGUAGES", "N_", "_", "explained", "install", "language", "load", "n_", "resolve"]

log = logging.getLogger(__name__)

LANGUAGES: dict[str, str] = {
    "ar": "العربية",
    "de": "Deutsch",
    "en": "English",
    "es": "Español",
    "fr": "Français",
    "it": "Italiano",
    "ja": "日本語",
    "ko": "한국어",
    "pt_BR": "Português (Brasil)",
    "ru": "Русский",
    "zh_CN": "简体中文",
}
"""The languages the interface has a catalogue for, by their own names. English needs none."""

RIGHT_TO_LEFT: frozenset[str] = frozenset({"ar"})
"""The languages written from right to left."""

SYSTEM = "system"
"""The setting that means "follow the operating system"."""

_PLACEHOLDER = re.compile(r"(?<!\{)\{(\w*)(?:![rsa])?(?::[^{}]*)?\}(?!\})")

_NUMBER = re.compile(r"(?<!\{)\{(\w+):[^{}]*[bdeEfFgGnoxX%]\}")
"""A placeholder the text formats as a number."""

_catalogue: dict[str, str | list[str]] = {}
_language = "en"


def _(text: str) -> str:
    """``text`` in the interface language."""
    value = _catalogue.get(text)
    return value if isinstance(value, str) and value else text


def n_(singular: str, plural: str, n: int) -> str:
    """The form of a counted text that fits ``n``. Format it with ``n`` afterwards."""
    forms = _catalogue.get(singular)
    if isinstance(forms, list) and forms:
        return forms[min(plural_index(_language, n), len(forms) - 1)] or singular
    return singular if n == 1 else plural


def explained(error: BaseException) -> str:
    """What an error says, in the interface language when its words are marked for it.

    A :class:`~euterpes.core.text.MarkedError` is translated and formatted, a reason it carries
    as a value too; any other error says what it says.
    """
    if not isinstance(error, MarkedError):
        return str(error)
    values = {
        key: explained(value) if isinstance(value, BaseException) else value
        for key, value in error.values.items()
    }
    return _(error.message).format(**values)


def plural_index(language: str, n: int) -> int:
    """Which plural form ``n`` takes in a language, by the CLDR rules."""
    n = abs(int(n))
    if language in ("ja", "ko", "zh_CN"):
        return 0
    if language == "ar":
        return _plural_ar(n)
    if language == "ru":
        return _plural_ru(n)
    if language in ("fr", "pt_BR"):
        return 0 if n in (0, 1) else 1
    return 0 if n == 1 else 1


def _plural_ar(n: int) -> int:
    """The six plural categories for Arabic."""
    if n < 3:
        return n
    mod100 = n % 100
    if 3 <= mod100 <= 10:
        return 3
    return 4 if 11 <= mod100 <= 99 else 5


def _plural_ru(n: int) -> int:
    """The three plural categories for Russian."""
    mod10, mod100 = n % 10, n % 100
    if mod10 == 1 and mod100 != 11:
        return 0
    if 2 <= mod10 <= 4 and not 12 <= mod100 <= 14:
        return 1
    return 2


def language() -> str:
    """The code of the interface language in use."""
    return _language


def is_right_to_left() -> bool:
    """Whether the interface language is written from right to left."""
    return _language in RIGHT_TO_LEFT


def resolve(setting: str | None, system_name: str = "en") -> str:
    """The language code for a setting: a code from :data:`LANGUAGES`, or the system's.

    Args:
        setting: The stored preference: a language code or :data:`SYSTEM`.
        system_name: The locale of the operating system, such as ``pt_BR``.
    """
    value = (setting or SYSTEM).strip()
    if value in LANGUAGES:
        return value
    for candidate in (system_name, system_name.split("_")[0]):
        if candidate in LANGUAGES:
            return candidate
    if system_name.startswith("pt") and "pt_BR" in LANGUAGES:
        return "pt_BR"
    return "en"


def load(code: str) -> str:
    """Make ``code`` the interface language for :func:`_`. Returns the code now in use."""
    global _catalogue, _language
    _catalogue, _language = {}, "en"
    if code not in LANGUAGES or code == "en":
        return _language
    try:
        data = json.loads(resource_path("locales", f"{code}.json").read_text(encoding="utf-8"))
        template = _read_template()
    except (OSError, ValueError):
        log.warning("No usable translation for %s; using English", code)
        return _language
    for key, value in data.items() if isinstance(data, dict) else ():
        plural = template.get(key, {}).get("plural") or ""
        if _usable(value, samples(key, plural)):
            _catalogue[key] = value
        else:
            log.warning("Ignoring a broken %s translation of %r", code, key)
    _language = code
    return _language


def _read_template() -> dict[str, dict[str, str]]:
    """The list of every interface string, which says which ones have a plural."""
    try:
        text = resource_path("locales", "messages.json").read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def placeholders(text: str) -> set[str]:
    """The ``str.format`` field names in ``text``."""
    return set(_PLACEHOLDER.findall(text))


def samples(*english: str) -> dict[str, int | str]:
    """A stand-in value for each placeholder of the English texts, to try a translation with.

    It is a number where the English formats one (``{seconds:.1f}``), else an empty string.
    """
    values: dict[str, int | str] = {}
    for text in english:
        values.update(dict.fromkeys(placeholders(text), ""))
    for text in english:
        values.update(dict.fromkeys(_NUMBER.findall(text), 0))
    return values


def _usable(value: object, values: dict[str, int | str]) -> bool:
    """Whether a translation cannot crash ``format``: known placeholders, valid braces."""
    forms = value if isinstance(value, list) else [value]
    for form in forms:
        if not isinstance(form, str) or not form or not placeholders(form) <= values.keys():
            return False
        try:
            form.format(**values)
        except (IndexError, KeyError, ValueError):
            return False
    return bool(forms)


def install(app: QApplication, setting: str | None) -> str:
    """Load the chosen language into a running application, Qt's own dialogs included.

    Args:
        app: The application.
        setting: The stored language preference.

    Returns:
        The code of the language now in use.
    """
    from PySide6.QtCore import QLibraryInfo, QLocale, Qt, QTranslator

    code = load(resolve(setting, QLocale.system().name()))
    if code != "en":
        translator = QTranslator(app)
        folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        if translator.load(f"qtbase_{code}", folder):
            app.installTranslator(translator)
        app.installTranslator(save_button_translator(app))  # asked before Qt's own
        QLocale.setDefault(QLocale(code))
    right_to_left = Qt.LayoutDirection.RightToLeft
    app.setLayoutDirection(right_to_left if is_right_to_left() else Qt.LayoutDirection.LeftToRight)
    return code


def save_button_translator(app: QApplication) -> QTranslator:
    """A translator for Qt's Save button alone, to word it as the File menu does.

    Qt's French word for it, "Enregistrer", is this program's word for Record.
    """
    from PySide6.QtCore import QTranslator

    class SaveButton(QTranslator):
        def translate(self, context: str, source: str, *_rest: object) -> str | None:
            return _("&Save") if (context, source) == ("QPlatformTheme", "Save") else None

        def isEmpty(self) -> bool:  # noqa: N802 (Qt's name)
            return False

    return SaveButton(app)
