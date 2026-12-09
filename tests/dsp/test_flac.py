"""The FLAC encoder: files a decoder reads back sample for sample."""

import tracemalloc

import numpy as np
import pytest

from euterpes.dsp import flac
from euterpes.dsp.flac import BLOCK, encode_flac, pcm16

miniaudio = pytest.importorskip("miniaudio")


def decoded(data: bytes) -> np.ndarray:
    sound = miniaudio.decode(
        data, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=44100
    )
    return np.frombuffer(sound.samples, dtype=np.int16)


@pytest.mark.parametrize(
    "samples",
    [
        0.5 * np.sin(np.arange(3 * BLOCK + 123) / 7)
        + 0.01 * np.random.default_rng(1).standard_normal(3 * BLOCK + 123),
        np.zeros(BLOCK + 5),
        np.full(10, 0.3),
        np.linspace(-1, 1, 17),
    ],
)
def test_a_flac_file_holds_the_samples_exactly(samples):
    data = encode_flac(samples, 44100)
    assert data.startswith(b"fLaC")
    assert np.array_equal(decoded(data), pcm16(samples))


def weighed_one_by_one(residual: np.ndarray, size: int, order: int) -> tuple[int, int, list[int]]:
    """What the encoder's plan is meant to be, worked out a partition and a parameter at a time."""
    folded = [int(2 * r if r >= 0 else -2 * r - 1) for r in residual]
    plans = []
    for partition_order in range(7):
        if size % (1 << partition_order) or (size >> partition_order) <= order:
            break
        part = size >> partition_order
        cost, parameters, at = 6, [], 0
        for index in range(1 << partition_order):
            numbers = folded[at : at + part - (order if index == 0 else 0)]
            at += len(numbers)
            mean = sum(numbers) / len(numbers)
            guess = int(np.log2(mean)) if mean >= 1 else 0
            bits, parameter = min(
                (sum(n >> p for n in numbers) + len(numbers) * (p + 1), p)
                for p in range(min(max(guess - 1, 0), 14), min(guess + 2, 14) + 1)
            )
            cost += 4 + bits
            parameters.append(parameter)
        plans.append((cost, partition_order, parameters))
    return min(plans)  # the cheapest, the coarsest of equals


@pytest.mark.parametrize(
    "size, order", [(BLOCK, 0), (BLOCK, 4), (4000, 2), (192, 3), (65, 1), (3, 2)]
)
@pytest.mark.parametrize("loudness", [0.2, 9.0, 800.0, 200_000.0])
def test_the_rice_plan_is_the_cheapest_of_those_weighed(size, order, loudness):
    random = np.random.default_rng(size + order)
    residual = np.round(random.standard_normal(size - order) * loudness).astype(np.int64)
    residual[: len(residual) // 3] //= 50  # a quiet stretch before a loud one

    assert flac._rice_plan(residual, size, order) == weighed_one_by_one(residual, size, order)


def test_a_burst_in_a_flat_stretch_is_held_exactly():
    # One partition's residual is so far above the block's that the parameter its mean points
    # at does not exist; the largest there is takes it.
    samples = np.ones(BLOCK, dtype=np.float32)
    samples[-64:] = np.where(np.arange(64) % 2, 1.0, -1.0)

    assert np.array_equal(decoded(encode_flac(samples, 44100)), pcm16(samples))


def test_a_long_sound_is_not_copied_whole_while_it_is_encoded():
    samples = np.zeros(1024 * BLOCK, dtype=np.float32)

    tracemalloc.start()
    try:
        encode_flac(samples, 44100)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()

    assert peak < samples.nbytes / 2


def test_flac_is_smaller_than_the_samples_it_holds():
    tone = 0.5 * np.sin(np.arange(44100) * 2 * np.pi * 440 / 44100)
    assert len(encode_flac(tone, 44100)) < len(tone) * 2 * 0.7
