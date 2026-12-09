"""numpy's linear algebra library, which Euterpes never calls, asked to keep to one thread.

As it loads, OpenBLAS reserves memory for a thread on every processor: some 240 MB on eight.
Euterpes works its sound out sample by sample and with Fourier transforms, which use none of them.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager

VARIABLE = "OPENBLAS_NUM_THREADS"


@contextmanager
def one_thread() -> Iterator[None]:
    """For what loads numpy inside the block, or a process started in it.

    The environment is then as it was, so that a program started later (the scanner) chooses
    for itself. A choice already in the environment stands.
    """
    if VARIABLE in os.environ:
        yield
        return
    os.environ[VARIABLE] = "1"
    try:
        yield
    finally:
        os.environ.pop(VARIABLE, None)
