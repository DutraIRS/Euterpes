"""The video scripts are sound: every action exists, and every locale can narrate them."""

from __future__ import annotations

import inspect
import json

import pytest

from tools import video_actions
from tools.videos import (
    LOCALE_STRINGS,
    SCRIPTS,
    VOICE_OF_LOCALE,
    ScriptError,
    load_script,
    localized_script,
    script_names,
)

KNOWN = frozenset(video_actions.ACTIONS)


def test_every_script_loads_against_the_actions() -> None:
    """Each script file is valid, and its actions and arguments are real ones."""
    found = sorted(path.stem for path in SCRIPTS.glob("*.json"))
    assert found, "the video scripts are missing"
    for name in found:
        script = load_script(SCRIPTS / f"{name}.json", KNOWN)
        assert script.name == name


@pytest.mark.parametrize("name", script_names())
def test_script_arguments_fit_their_actions(name: str) -> None:
    """Each step's args match the names its action takes."""
    script = load_script(SCRIPTS / f"{name}.json", KNOWN)
    for step in script.steps:
        action = video_actions.ACTIONS[step.action]
        parameters = inspect.signature(action).parameters
        wanted = {key for key in parameters if key != "stage"}
        given = set(step.args)
        unexpected = given - wanted
        assert not unexpected, f"{name}/{step.action}: unknown args {sorted(unexpected)}"
        required = {
            key
            for key, value in parameters.items()
            if key != "stage" and value.default is inspect.Parameter.empty
        }
        missing = required - given
        assert not missing, f"{name}/{step.action}: missing args {sorted(missing)}"


def test_script_names_lists_every_script() -> None:
    """The wanted order covers every script file."""
    found = sorted(path.stem for path in SCRIPTS.glob("*.json"))
    assert set(script_names()) == set(found)


@pytest.mark.parametrize("locale", [code for code in sorted(VOICE_OF_LOCALE) if code != "en"])
def test_every_locale_can_narrate_every_clip(locale: str) -> None:
    """Each translated site locale has the 'videos' strings for all clips, in its language."""
    catalogue = json.loads((LOCALE_STRINGS / f"{locale}.json").read_text(encoding="utf-8"))
    words = catalogue.get("videos")
    assert isinstance(words, dict), f"{locale}.json has no 'videos' block"
    for name in script_names():
        script = load_script(SCRIPTS / f"{name}.json", KNOWN)
        localized = localized_script(script, locale)
        assert localized.intro == words[f"{name}_intro"]
        assert localized.title == words[f"{name}_title"]
        for index, step in enumerate(localized.steps):
            assert step.say, f"{name} step {index} says nothing in {locale}"
            assert step.action == script.steps[index].action


def test_a_locale_without_the_block_raises() -> None:
    """A catalogue missing its 'videos' block raises a ScriptError, not a KeyError."""
    script = load_script(SCRIPTS / "tour.json", KNOWN)
    path = LOCALE_STRINGS / "de.json"
    catalogue = json.loads(path.read_text(encoding="utf-8"))
    saved = catalogue.pop("videos")
    try:
        path.write_text(json.dumps(catalogue, indent=2, ensure_ascii=False) + "\n", "utf-8")
        with pytest.raises(ScriptError):
            localized_script(script, "de")
    finally:
        catalogue["videos"] = saved
        path.write_text(json.dumps(catalogue, indent=2, ensure_ascii=False) + "\n", "utf-8")


def test_english_scripts_are_the_source() -> None:
    """In English the script itself is spoken: localized_script passes it through."""
    script = load_script(SCRIPTS / "tour.json", KNOWN)
    assert localized_script(script, "en") is script
