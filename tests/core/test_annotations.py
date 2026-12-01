from __future__ import annotations

import pytest

from euterpes.core.annotations import Annotation
from euterpes.services.session import Session


def test_annotation_round_trip_with_score(tmp_path):
    score = tmp_path / "score.ly"
    session = Session("\\version \"2.24.0\"\n{ c' }\n")
    session.annotations = [Annotation(0, "text", ((4.0, 8.0),), "hello")]
    session.save(score)

    loaded = Session()
    loaded.open(score)

    assert loaded.annotations == session.annotations
    assert loaded.dirty is False


def test_invalid_sidecar_does_not_replace_open_score(tmp_path):
    path = tmp_path / "bad.ly"
    path.write_text("{ c' }", encoding="utf-8")
    (tmp_path / "bad.ly.annotations.json").write_text("{", encoding="utf-8")
    session = Session("{ d' }")

    with pytest.raises(ValueError, match="invalid annotations"):
        session.open(path)
    assert session.text == "{ d' }"
    assert session.path is None
