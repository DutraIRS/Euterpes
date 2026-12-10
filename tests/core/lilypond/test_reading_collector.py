"""Reading a score pauses the cycle collector and leaves it as it was."""

from __future__ import annotations

import gc

import pytest

from euterpes.core.lilypond import document, parse


@pytest.mark.parametrize("collecting", [True, False])
def test_reading_leaves_the_collector_as_it_was(collecting: bool) -> None:
    was = gc.isenabled()
    try:
        gc.enable() if collecting else gc.disable()
        document._parse.cache_clear()
        parse("\\new Staff { c'4 d' e' f' }")
        assert gc.isenabled() is collecting
    finally:
        gc.enable() if was else gc.disable()


def test_a_failing_read_leaves_the_collector_on(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(_parsed: object) -> None:
        raise MemoryError

    monkeypatch.setattr(document, "interpret", fail)
    document._parse.cache_clear()
    assert gc.isenabled()
    with pytest.raises(MemoryError):
        parse("c'1")
    assert gc.isenabled()
