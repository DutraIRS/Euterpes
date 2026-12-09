"""The Microsoft Store release notes the release workflow writes."""

import json

from tools import msstore_notes as tool

SUMMARIES = {"en": "Fixes playback.", "pt_BR": "Corrige a reprodução.", "zh_CN": "修复播放。"}


def test_each_listing_gets_its_languages_summary():
    assert tool.summary_for("pt-br", SUMMARIES) == "Corrige a reprodução."
    assert tool.summary_for("zh-CN", SUMMARIES) == "修复播放。"
    assert tool.summary_for("en-us", SUMMARIES) == "Fixes playback."


def test_a_language_without_a_summary_gets_the_english_one():
    assert tool.summary_for("nl-nl", SUMMARIES) == "Fixes playback."


def _files(tmp_path, submission):
    paths = [tmp_path / name for name in ("submission.json", "version.json", "updated.json")]
    # msstore prints its JSON with a byte order mark.
    paths[0].write_text(json.dumps(submission), encoding="utf-8-sig")
    paths[1].write_text(json.dumps({"version": "1.2.3", "summary": SUMMARIES}), encoding="utf-8")
    return paths


def test_the_notes_end_with_the_release_link_and_keep_the_rest(tmp_path):
    submission = {
        "applicationCategory": "Music",
        "listings": {
            "en-us": {"baseListing": {"title": "Euterpes", "releaseNotes": "old"}},
            "pt-br": {"baseListing": {"title": "Euterpes"}},
        },
    }
    paths = _files(tmp_path, submission)
    tool.main([str(paths[0]), str(paths[1]), "v1.2.3", str(paths[2])])
    updated = json.loads(paths[2].read_text(encoding="utf-8"))
    link = "https://github.com/DutraIRS/Euterpes/releases/tag/v1.2.3"
    assert updated["listings"]["en-us"]["baseListing"] == {
        "title": "Euterpes",
        "releaseNotes": f"Fixes playback.\n\n{link}",
    }
    assert updated["listings"]["pt-br"]["baseListing"]["releaseNotes"].startswith("Corrige")
    assert updated["applicationCategory"] == "Music"


def test_the_clis_pascal_case_keys_are_kept(tmp_path):
    # msstore submission get writes the keys as the Store's .NET models name them.
    submission = {
        "ApplicationCategory": "Music",
        "Listings": {
            "en-us": {"BaseListing": {"Title": "Euterpes", "ReleaseNotes": "old"}},
            "pt-br": {"BaseListing": {"Title": "Euterpes"}},
            "de-de": {},
        },
    }
    paths = _files(tmp_path, submission)
    tool.main([str(paths[0]), str(paths[1]), "v1.2.3", str(paths[2])])
    listings = json.loads(paths[2].read_text(encoding="utf-8"))["Listings"]
    assert listings["en-us"]["BaseListing"]["ReleaseNotes"].startswith("Fixes playback.\n\n")
    assert listings["pt-br"]["BaseListing"] == {
        "Title": "Euterpes",
        "ReleaseNotes": "Corrige a reprodução.\n\nhttps://github.com/DutraIRS/Euterpes/releases/tag/v1.2.3",
    }
    assert set(listings["de-de"]["BaseListing"]) == {"ReleaseNotes"}


def test_a_release_without_listings_stops_rather_than_submit_without_notes(tmp_path):
    paths = _files(tmp_path, {"Listings": {}, "Status": "PreProcessing"})
    try:
        tool.main([str(paths[0]), str(paths[1]), "v1.2.3", str(paths[2])])
    except SystemExit as stop:
        assert "no listings" in str(stop)
    else:
        raise AssertionError("no failure")
    assert not paths[2].exists()


def test_the_check_prints_languages_only_and_writes_nothing(tmp_path, capsys):
    submission = {"listings": {"pt-br": {"baseListing": {"title": "Euterpes", "description": "x"}}}}
    paths = _files(tmp_path, submission)
    tool.main(["--check", str(paths[0]), str(paths[1])])
    assert capsys.readouterr().out == f"pt-br: {len('Corrige a reprodução.')} characters\n"
    assert not paths[2].exists()


def test_the_check_fails_on_a_submission_without_listings_naming_only_its_keys(tmp_path):
    paths = _files(tmp_path, {"id": "secret-ish", "status": "PreProcessing"})
    try:
        tool.main(["--check", str(paths[0]), str(paths[1])])
    except SystemExit as stop:
        assert str(stop) == "The submission has no listings; its keys: ['id', 'status']"
    else:
        raise AssertionError("no failure")
