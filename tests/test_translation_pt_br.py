"""The Portuguese interface is complete, and every translation of it is used."""

import json
import sys
from pathlib import Path

import pytest

from euterpes import i18n

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
LOCALES = Path(i18n.__file__).parent / "resources" / "locales"


@pytest.fixture
def portuguese():
    i18n.load("pt_BR")
    yield
    i18n.load("en")


def test_every_string_is_translated_and_sound():
    tool = __import__("i18n")
    catalogue = json.loads((LOCALES / "pt_BR.json").read_text(encoding="utf-8"))
    found = tool.problems("pt_BR", catalogue, tool.extract())
    assert not any(found.values()), found


def test_no_translation_is_refused_when_loaded(portuguese, caplog):
    assert i18n.language() == "pt_BR"
    assert not [record for record in caplog.records if "broken" in record.getMessage()]
    text = i18n._("{name} ({megabytes:.0f} MB)")
    assert text.format(name="x", megabytes=1.4) == "x (1 MB)"
    assert i18n.n_("bar", "bars", 2) == "compassos"
