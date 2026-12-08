"""numpy is asked for one thread of linear algebra only where Euterpes loads it."""

import os

from euterpes.dsp import blas


def test_one_thread_is_asked_for_inside_the_block_only(monkeypatch):
    monkeypatch.delenv(blas.VARIABLE, raising=False)
    with blas.one_thread():
        assert os.environ[blas.VARIABLE] == "1"
    assert blas.VARIABLE not in os.environ


def test_a_choice_already_made_stands(monkeypatch):
    monkeypatch.setenv(blas.VARIABLE, "4")
    with blas.one_thread():
        assert os.environ[blas.VARIABLE] == "4"
    assert os.environ[blas.VARIABLE] == "4"
