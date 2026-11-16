"""Trivial tests for the system clock."""

from __future__ import annotations

from euterpes.adapters.clock import SystemClock


def test_now_is_monotonic() -> None:
    clock = SystemClock()
    first = clock.now()
    assert clock.now() >= first
