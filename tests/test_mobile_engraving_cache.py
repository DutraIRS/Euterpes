"""Incremental engraving cache used by Android's page, scroll and follow views."""

import gc
import json
import weakref
from pathlib import Path

import pytest

from euterpes import mobile, mobile_score, paths


@pytest.fixture
def opened(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    # bootstrap sets the Android home for the whole process; put it back after each test.
    monkeypatch.setattr(paths, "_android_home", None)
    # The same text parses to the same score, whose engravings would outlive the test.
    monkeypatch.setattr(mobile_score, "_engraving_score", None)
    mobile.bootstrap(str(tmp_path))
    mobile.open_text(
        '\\header { title = "Cache" copyright = "Public domain" }'
        r" \relative c' { c4 d e f | g a b c }"
    )
    yield


def test_switching_back_to_a_view_reuses_engraving_and_json(opened, monkeypatch):
    calls = 0
    original = mobile_score.layout_score

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(mobile_score, "layout_score", counted)

    pages = mobile.engrave(view="pages")
    mobile.engrave(view="follow")
    assert calls == 2
    assert mobile.engrave(view="pages") == pages
    assert calls == 2


def test_annotations_are_placed_on_the_engraving_already_made(opened, monkeypatch):
    calls = 0
    original = mobile_score.layout_score

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(mobile_score, "layout_score", counted)
    note = {"number": 1, "kind": "text", "points": [[1, 1]], "text": "note"}
    moved = {**note, "points": [[2, 3]]}

    bare = mobile.engrave()
    first = mobile.engrave(annotations_json=json.dumps([note]))
    second = mobile.engrave(annotations_json=json.dumps([moved]))
    again = mobile.engrave()

    assert calls == 1
    assert again == bare
    assert json.loads(bare)["annotations"] == []
    assert [each["text"] for each in json.loads(first)["annotations"]] == ["note"]
    assert json.loads(first)["annotations"] != json.loads(second)["annotations"]
    rest = {key: value for key, value in json.loads(bare).items() if key != "annotations"}
    assert {k: v for k, v in json.loads(second).items() if k != "annotations"} == rest
    # Written as the whole would be written at once, the annotations where they were.
    assert first == json.dumps(json.loads(first), ensure_ascii=False, separators=(",", ":"))
    assert list(json.loads(first))[-5:] == ["pages", "annotations", "signs", "cursor", "tints"]


def test_a_preview_leaves_the_open_score_s_engravings_alone(opened, monkeypatch):
    # The app engraves previews on a thread of their own, beside the open score's calls.
    added = json.loads(mobile.add_piece("{ g'1 }", json.dumps({"title": "Other"})))
    shown = mobile.engrave()
    laid = mobile._state.laid
    remembered = dict(mobile_score._engraving_cache)
    calls = 0
    original = mobile_score.layout_score

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(mobile_score, "layout_score", counted)
    assert json.loads(mobile.preview_piece(added["path"]))["pages"]

    assert mobile_score._engraving_cache == remembered
    assert mobile._state.laid is laid
    assert mobile.engrave() == shown
    assert calls == 1  # the preview's own


def test_the_cached_page_layout_is_restored_for_edits(opened):
    mobile.engrave(view="pages")
    first = mobile._state.laid
    mobile.engrave(view="follow")
    mobile.engrave(view="pages")

    assert mobile._state.laid is first


def test_cached_measurer_identity_cannot_be_reused(opened):
    class Measurer:
        def width(self, text, size):
            return len(text) * size

    measurer = Measurer()
    reference = weakref.ref(measurer)
    mobile.engrave(measurer=measurer)
    del measurer
    gc.collect()

    assert reference() is not None


def test_distinct_equal_measurers_do_not_share_a_cache_entry(opened, monkeypatch):
    class Measurer:
        __hash__ = None

        def __eq__(self, other):
            return isinstance(other, Measurer)

        def width(self, text, size):
            return len(text) * size

    calls = 0
    original = mobile_score.layout_score

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(mobile_score, "layout_score", counted)
    first, second = Measurer(), Measurer()
    mobile.engrave(measurer=first)
    mobile.engrave(measurer=second)
    mobile.engrave(measurer=first)
    assert calls == 2


def test_picture_appearing_invalidates_cached_layout(opened, tmp_path):
    mobile.open_text(
        '\\header { dedication = \\markup \\image #Y #16 "added.png" } { c1 }',
        str(tmp_path),
    )
    before = json.loads(mobile.engrave())
    assert not any(item[0] == "i" for item in before["pages"][0]["items"])
    (tmp_path / "added.png").write_bytes(b"png")

    after = json.loads(mobile.engrave())
    assert any(item[0] == "i" for item in after["pages"][0]["items"])


def test_composer_picture_dimensions_invalidate_cached_layout(opened, tmp_path, monkeypatch):
    picture = tmp_path / "composer.png"

    def png(width, height):
        return (
            b"\x89PNG\r\n\x1a\n"
            + b"\x00" * 8
            + width.to_bytes(4, "big")
            + height.to_bytes(4, "big")
        )

    picture.write_bytes(png(100, 100))
    mobile.open_text(
        '\\header { composer = \\markup { \\image #Y #16 "composer.png" "Composer" } } { c1 }',
        str(tmp_path),
    )
    calls = 0
    original = mobile_score.layout_score

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(mobile_score, "layout_score", counted)
    mobile.engrave()
    picture.write_bytes(png(200, 100))
    mobile.engrave()
    assert calls == 2


def test_copyright_survives_the_titleless_follow_view(opened):
    shown = json.loads(mobile.engrave(view="follow"))

    assert any(
        item[0] == "t" and item[3] == "Public domain"
        for page in shown["pages"]
        for item in page["items"]
    )


def test_copyright_survives_picture_export_data(opened):
    shown = json.loads(mobile.engrave_picture())

    assert any(item[0] == "t" and item[3] == "Public domain" for item in shown["pages"][0]["items"])
