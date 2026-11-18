"""MP3 encoding with LAME, through the ``lameenc`` package.

LAME is licensed under the LGPL and ``lameenc`` ships it as a separate compiled module that
Euterpes loads at run time. Nothing is written to disk here and nothing leaves the computer:
the encoder takes samples in memory and returns the bytes of the file.
"""

from __future__ import annotations

from typing import Any

import numpy as np

BITRATE_KBPS = 192
"""Constant bitrate, plenty for a synthesised piano."""

MISSING = "the MP3 encoder (lameenc) is not installed"


def _module() -> Any | None:
    try:
        import lameenc
    except ImportError:
        return None
    return lameenc


class LameEncoder:
    """An ``Mp3Encoder`` that uses LAME."""

    def available(self) -> bool:
        """Whether the ``lameenc`` module can be loaded."""
        return _module() is not None

    def encode(self, samples: Any, sample_rate: int) -> bytes:
        """Encode mono float32 samples as a constant-bitrate MP3.

        Raises:
            RuntimeError: If ``lameenc`` is missing.
        """
        lame = _module()
        if lame is None:
            raise RuntimeError(MISSING)
        pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
        encoder = lame.Encoder()
        encoder.set_bit_rate(BITRATE_KBPS)
        encoder.set_in_sample_rate(sample_rate)
        encoder.set_channels(1)
        encoder.set_quality(2)
        return bytes(encoder.encode(pcm.tobytes()) + encoder.flush())
