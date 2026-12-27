"""Interface translations: choosing a language, plural rules, safe loading, sound catalogues."""

import json
import re

import pytest

from euterpes import i18n
from euterpes.core.text import MarkedError
from tools import i18n as tool


@pytest.fixture(autouse=True)
def english():
    yield
    i18n.load("en")


@pytest.fixture
def portuguese(tmp_path, monkeypatch):
    """A Portuguese catalogue on disk, with one sound entry and three broken ones."""
    locales = tmp_path / "locales"
    locales.mkdir()
    template = {"{n} bar": {"plural": "{n} bars", "where": []}}
    (locales / "messages.json").write_text(json.dumps(template), encoding="utf-8")
    catalogue = {
        "Play": "Tocar",
        "Hello {name}": "Olá {nmae}",  # a typo in the placeholder would crash format()
        "Broken {": "Quebrado {",
        "Empty": "",
        "{n} bar": ["{n} compasso", "{n} compassos"],
    }
    (locales / "pt_BR.json").write_text(json.dumps(catalogue), encoding="utf-8")
    monkeypatch.setattr(i18n, "resource_path", lambda *parts: tmp_path.joinpath(*parts))
    monkeypatch.setitem(i18n.LANGUAGES, "pt_BR", "Português (Brasil)")
    return locales


def test_english_needs_no_catalogue():
    assert i18n.load("en") == "en"
    assert i18n._("Play") == "Play"
    assert i18n.n_("{n} bar", "{n} bars", 1) == "{n} bar"
    assert i18n.n_("{n} bar", "{n} bars", 2) == "{n} bars"
    assert not i18n.is_right_to_left()


def test_a_setting_resolves_to_a_known_language_or_follows_the_system(monkeypatch):
    monkeypatch.setitem(i18n.LANGUAGES, "pt_BR", "Português (Brasil)")
    assert i18n.resolve("pt_BR", "en_US") == "pt_BR"
    assert i18n.resolve("system", "pt_BR") == "pt_BR"
    assert i18n.resolve(None, "pt_PT") == "pt_BR"
    assert i18n.resolve("system", "en_GB") == "en"
    assert i18n.resolve("klingon", "nl_NL") == "en"


def test_a_system_gets_its_language_when_there_is_a_catalogue_and_else_english():
    assert i18n.resolve("system", "pt_BR") == "pt_BR"
    assert i18n.resolve("system", "pt_PT") == "pt_BR"
    assert i18n.resolve("system", "nl_NL") == "en"


@pytest.mark.parametrize(
    ("language", "counts", "forms"),
    [
        ("en", (0, 1, 2), (1, 0, 1)),
        ("pt_BR", (0, 1, 2), (0, 0, 1)),
        ("fr", (0, 1, 2), (0, 0, 1)),
        ("ar", (0, 1, 2, 3, 11, 100), (0, 1, 2, 3, 4, 5)),
        ("ru", (1, 2, 5, 11, 22), (0, 1, 2, 2, 1)),
        ("ja", (0, 1, 8), (0, 0, 0)),
        ("ko", (0, 1, 8), (0, 0, 0)),
        ("zh_CN", (0, 1, 8), (0, 0, 0)),
    ],
)
def test_plural_rules(language, counts, forms):
    assert tuple(i18n.plural_index(language, n) for n in counts) == forms


def test_a_catalogue_translates_text_and_plurals(portuguese):
    assert i18n.load("pt_BR") == "pt_BR"
    assert i18n.language() == "pt_BR"
    assert i18n._("Play") == "Tocar"
    assert i18n._("Not in the catalogue") == "Not in the catalogue"
    assert i18n.n_("{n} bar", "{n} bars", 1).format(n=1) == "1 compasso"
    assert i18n.n_("{n} bar", "{n} bars", 3).format(n=3) == "3 compassos"


def test_broken_translations_fall_back_to_english(portuguese):
    i18n.load("pt_BR")
    assert i18n._("Hello {name}").format(name="Ana") == "Hello Ana"
    assert i18n._("Broken {") == "Broken {"
    assert i18n._("Empty") == "Empty"


def test_an_unknown_or_unreadable_language_falls_back_to_english(portuguese):
    assert i18n.load("xx") == "en"
    (portuguese / "pt_BR.json").write_text("not json", encoding="utf-8")
    assert i18n.load("pt_BR") == "en"
    assert i18n._("Play") == "Play"


def test_a_missing_template_only_loses_the_plural_placeholders(portuguese):
    (portuguese / "messages.json").unlink()
    assert i18n.load("pt_BR") == "pt_BR"
    assert i18n._("Play") == "Tocar"


def test_placeholders_are_the_format_field_names():
    assert i18n.placeholders("{n} of {total:>3} and {{literal}}") == {"n", "total"}


def test_the_tool_finds_marked_text_with_plurals_and_places(tmp_path):
    package = tmp_path / "euterpes"
    package.mkdir()
    (package / "widget.py").write_text(
        'title = _("Open")\nagain = _("Open")\nname = N_("Metronome")\n'
        'count = n_("{n} bar", "{n} bars", total)\ndynamic = _(variable)\nempty = _("")\n',
        encoding="utf-8",
    )
    assert tool.extract(package) == {
        "Metronome": {"plural": None, "where": ["euterpes/widget.py:3"]},
        "Open": {"plural": None, "where": ["euterpes/widget.py:1", "euterpes/widget.py:2"]},
        "{n} bar": {"plural": "{n} bars", "where": ["euterpes/widget.py:4"]},
    }


def test_the_tool_reports_missing_stale_and_broken_entries():
    messages = {
        "Play": {"plural": None, "where": []},
        "Stop": {"plural": None, "where": []},
        "Hello {name}": {"plural": None, "where": []},
        "{n} bar": {"plural": "{n} bars", "where": []},
    }
    catalogue = {
        "Play": "Tocar",
        "Gone": "Sumiu",
        "Hello {name}": "Olá {nmae}",
        "{n} bar": "{n} compasso",
    }
    found = tool.problems("pt_BR", catalogue, messages)
    assert found["missing"] == ["Stop"]
    assert found["stale"] == ["Gone"]
    assert len(found["broken"]) == 2
    assert "unknown placeholder" in found["broken"][0]
    assert "expected 2 form(s)" in found["broken"][1]


def test_the_tool_flags_empty_and_malformed_forms():
    messages = {"Play": {"plural": None, "where": []}, "A {b}": {"plural": None, "where": []}}
    found = tool.problems("pt_BR", {"Play": " ", "A {b}": "A {b"}, messages)
    assert "empty translation" in found["broken"][0]
    assert "'A {b}'" in found["broken"][1]


def test_the_tool_merges_translations_drops_stale_ones_and_says_what_is_left(tmp_path, monkeypatch):
    plain = {"plural": None, "where": []}
    monkeypatch.setattr(tool, "LOCALES", tmp_path)
    monkeypatch.setattr(tool, "extract", lambda: {"Play": plain, "Stop": plain})
    for code in ("de", "fr"):
        (tmp_path / f"{code}.json").write_text('{"Play": "P", "Gone": "G"}', encoding="utf-8")
    left = tool.merge({"Stop": {"de": "Anhalten"}, "Nowhere": {"de": "Nirgends"}})
    assert tool.catalogues() == {"de": {"Play": "P", "Stop": "Anhalten"}, "fr": {"Play": "P"}}
    assert left == ["fr: missing: Stop", "not in the interface: Nowhere"]


def test_the_message_list_is_up_to_date():
    """Run ``python tools/i18n.py extract`` after changing interface text."""
    assert json.loads(tool.TEMPLATE.read_text(encoding="utf-8")) == tool.extract()


def test_a_translated_file_filter_keeps_its_patterns_in_ascii_brackets():
    """Qt reads a dialog's file filter only from ``(*.ext …)``: full-width brackets lose it."""
    pattern = re.compile(r"\((\*\.[^()]*)\)")
    checked = 0
    for code, catalogue in tool.catalogues().items():
        for english, translated in catalogue.items():
            wanted = pattern.findall(english)
            if wanted and isinstance(translated, str) and translated:
                assert pattern.findall(translated) == wanted, (code, english, translated)
                checked += 1
    assert checked, "no file filter was found in the catalogues: is the pattern still right?"


def test_a_marked_error_is_translated_with_the_reason_it_carries(portuguese):
    catalogue = json.loads((portuguese / "pt_BR.json").read_text(encoding="utf-8"))
    catalogue |= {"{name}: {reason}": "{name} — {reason}", "no notes": "nenhuma nota"}
    (portuguese / "pt_BR.json").write_text(json.dumps(catalogue), encoding="utf-8")
    error = MarkedError("{name}: {reason}", name="a.wav", reason=MarkedError("no notes"))
    assert str(error) == "a.wav: no notes"
    i18n.load("pt_BR")
    assert i18n.explained(error) == "a.wav — nenhuma nota"
    assert i18n.explained(OSError("disk full")) == "disk full"


def test_every_catalogue_is_complete_and_sound():
    """Run ``python tools/i18n.py check`` to see what is missing or broken."""
    messages = tool.extract()
    for code, catalogue in tool.catalogues().items():
        assert code in i18n.LANGUAGES
        assert tool.problems(code, catalogue, messages) == {
            "missing": [],
            "stale": [],
            "broken": [],
        }
