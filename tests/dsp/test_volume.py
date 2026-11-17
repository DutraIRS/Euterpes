"""The master switch of the sound."""

import numpy as np

from euterpes.dsp.volume import MasterVolume


def steady(frames):
    return np.ones(frames, dtype=np.float32)


def test_sound_passes_while_not_muted():
    assert MasterVolume(steady).render(8).tolist() == [1.0] * 8


def test_muting_fades_over_one_block_then_stays_silent_while_still_rendering():
    rendered = []
    volume = MasterVolume(lambda frames: rendered.append(frames) or steady(frames))
    volume.muted = True
    fade = volume.render(4)
    assert fade[0] == 1.0 and fade[-1] < 0.3 and np.all(np.diff(fade) < 0)
    assert volume.render(4).tolist() == [0.0] * 4
    assert rendered == [4, 4]


def test_unmuting_fades_back_in():
    volume = MasterVolume(steady)
    volume.muted = True
    volume.render(4)
    volume.muted = False
    fade = volume.render(4)
    assert fade[0] == 0.0 and np.all(np.diff(fade) > 0)
    assert volume.render(4).tolist() == [1.0] * 4
