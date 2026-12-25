"""Where files go, and how preferences are kept."""

import sys
from pathlib import Path

import pytest

from euterpes import APP_NAME, paths, settings


def test_local_data_follows_the_platform_convention(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    expected = tmp_path / ("local" if sys.platform == "win32" else "xdg") / APP_NAME
    assert paths.local_data_dir() == expected
    assert paths.logs_dir() == expected / "Logs"


def test_local_data_falls_back_to_the_home_folder(monkeypatch):
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    assert paths.local_data_dir().name == APP_NAME
    assert Path.home() in paths.local_data_dir().parents


def test_scores_default_to_a_folder_of_ours_in_documents():
    assert paths.default_scores_dir() == paths.documents_dir() / APP_NAME
    assert paths.documents_dir().is_absolute()


def test_the_library_defaults_to_a_folder_of_ours_in_documents():
    assert paths.default_library_dir() == paths.documents_dir() / APP_NAME / "Library"


def test_documents_falls_back_to_the_home_folder_when_the_system_gives_none(monkeypatch):
    monkeypatch.setattr(paths, "_windows_documents", lambda: None)
    monkeypatch.setattr(paths, "_xdg_documents", lambda: None)
    assert paths.documents_dir() == Path.home() / "Documents"


def test_linux_documents_follow_the_translated_xdg_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "user-dirs.dirs").write_text(
        '# written by xdg-user-dirs-update\nXDG_DOCUMENTS_DIR="$HOME/Documentos"\n',
        encoding="utf-8",
    )
    assert paths._xdg_documents() == tmp_path / "Documentos"


def test_an_xdg_documents_folder_set_to_home_means_none(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    (tmp_path / "user-dirs.dirs").write_text('XDG_DOCUMENTS_DIR="$HOME/"\n', encoding="utf-8")
    assert paths._xdg_documents() is None


def test_no_xdg_file_means_no_xdg_documents(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert paths._xdg_documents() is None


def test_ensure_dir_creates_missing_parents_and_returns_the_path(tmp_path):
    target = tmp_path / "a" / "b"
    assert paths.ensure_dir(target) == target
    assert target.is_dir()
    assert paths.ensure_dir(target) == target  # a second call is harmless


def test_resources_are_found_from_source_and_from_a_bundle(monkeypatch, tmp_path):
    from_source = paths.resource_path("smufl", "bravura.json")
    assert from_source.is_file()
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert paths.resource_path("fonts", "Bravura.otf") == (
        tmp_path / "euterpes" / "resources" / "fonts" / "Bravura.otf"
    )


def test_every_key_with_a_default_reads_back_as_the_type_of_its_default():
    for key, default in settings.DEFAULTS.items():
        assert settings.get(key) == default
        assert type(settings.get(key)) is type(default)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        (settings.THEME, "dark"),
        (settings.EDITOR_FONT_SIZE, 14),
        (settings.SCORE_ZOOM, 12.5),
        (settings.CONSTANT_SPEED, True),
        (settings.SHOW_PENDULUM, False),
    ],
)
def test_a_stored_preference_reads_back_with_its_type(key, value):
    settings.put(key, value)
    assert settings.get(key) == value
    assert type(settings.get(key)) is type(value)


def test_a_number_that_was_stored_as_nonsense_reads_as_the_default():
    settings.put(settings.EDITOR_FONT_SIZE, "large")
    assert settings.get(settings.EDITOR_FONT_SIZE) == settings.DEFAULTS[settings.EDITOR_FONT_SIZE]


def test_what_is_stored_and_cannot_be_the_preference_reads_as_the_default(tmp_path, monkeypatch):
    file = tmp_path / "Euterpes.conf"  # as someone may write it on Linux
    file.write_text("[library]\npath=/home/ana/music, scores\n[score]\nzoom=nan\n", "utf-8")
    monkeypatch.setenv(settings.SETTINGS_FILE_VARIABLE, str(file))
    assert settings.store().value(settings.LIBRARY_PATH) == ["/home/ana/music", "scores"]
    assert settings.get(settings.LIBRARY_PATH) == ""
    assert settings.get(settings.SCORE_ZOOM) == 10.0


def test_a_list_preference_reads_back_as_a_list_of_strings():
    assert settings.get_list(settings.RECENT_FILES) == []
    settings.put(settings.RECENT_FILES, ["a.ly"])
    assert settings.get_list(settings.RECENT_FILES) == ["a.ly"]
    settings.put(settings.RECENT_FILES, ["a.ly", "b.ly"])
    assert settings.get_list(settings.RECENT_FILES) == ["a.ly", "b.ly"]


def test_preferences_go_to_the_file_named_in_the_environment(tmp_path, monkeypatch):
    target = tmp_path / "own.ini"
    monkeypatch.setenv(settings.SETTINGS_FILE_VARIABLE, str(target))
    settings.put(settings.THEME, "light")
    assert "light" in target.read_text(encoding="utf-8")


def test_without_the_environment_variable_the_system_store_is_used(monkeypatch):
    monkeypatch.delenv(settings.SETTINGS_FILE_VARIABLE)
    assert settings.store().organizationName() == settings.ORG_NAME
