"""Writing Ogg Vorbis: small, lossy audio that free players everywhere read.

The samples are encoded by libsndfile's Vorbis encoder through ``soundfile``, which ships with
the desktop program; where it is missing (the Android build), :func:`available` says so and the
export is not offered. Quality 0.6 on libsndfile's scale (about 160 kbit/s for this mono
sound) keeps a piano's attacks clean at about a sixth of the WAV's size.
"""

from __future__ import annotations

import io

import numpy as np

from euterpes.core.text import N_

QUALITY = 0.6
"""libsndfile's Vorbis quality, 0 (smallest) to 1 (best)."""

BLOCK = 1 << 16
"""Samples handed to the encoder at a time. libsndfile's Vorbis writer takes working room on the
stack for all it is given at once: half a minute in one piece ends the whole program."""

OGG_MISSING = N_("Ogg export needs the soundfile package, which this installation lacks.")
"""What is said when the encoder cannot be loaded."""


def available() -> bool:
    """Whether the Vorbis encoder can be loaded here."""
    try:
        import soundfile
    except (ImportError, OSError):  # OSError: the package is there but libsndfile is not
        return False
    return "VORBIS" in soundfile.available_subtypes("OGG")


def encode_ogg(samples: np.ndarray, sample_rate: int) -> bytes:
    """Mono samples (float, -1 to 1) as the bytes of an Ogg Vorbis file.

    Raises:
        RuntimeError: If the encoder cannot be loaded or encoding fails.
    """
    try:
        import soundfile
    except (ImportError, OSError) as error:
        raise RuntimeError(OGG_MISSING) from error
    out = io.BytesIO()
    try:
        with soundfile.SoundFile(
            out,
            "w",
            sample_rate,
            1,
            subtype="VORBIS",
            format="OGG",
            compression_level=1.0 - QUALITY,
        ) as sound:
            whole = np.asarray(samples, dtype=np.float32)
            for start in range(0, len(whole), BLOCK):
                sound.write(np.clip(whole[start : start + BLOCK], -1.0, 1.0))
    except (RuntimeError, soundfile.LibsndfileError) as error:
        raise RuntimeError(str(error)) from error
    return out.getvalue()
