"""Colours with a meaning stand out from what they sit on, in every theme (WCAG contrast)."""

import pytest

from euterpes.ui.theme import THEMES, build_theme, on_success

GRAPHICS = 3.0
"""The contrast an icon or a control needs against its background."""

TEXT = 4.5
"""The contrast text needs against its background."""


def _luminance(colour: str) -> float:
    value = colour.lstrip("#")[-6:]
    red, green, blue = (int(value[index : index + 2], 16) / 255 for index in (0, 2, 4))

    def linear(channel: float) -> float:
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4

    return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)


def contrast(first: str, second: str) -> float:
    """The WCAG contrast ratio of two colours, from 1 to 21."""
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


@pytest.mark.parametrize("name", [name for name in THEMES if name != "system"])
def test_meaningful_colours_stand_out_in_every_theme(name):
    theme = build_theme(name)
    for background in (theme.window, theme.surface):
        assert contrast(theme.success, background) >= GRAPHICS  # the green Play
    assert contrast(theme.heart, theme.sidebar) >= GRAPHICS  # the pink Donate
    assert contrast(on_success(theme), theme.success) >= TEXT  # text on a green button
    assert contrast(theme.accent, theme.window) >= GRAPHICS  # the microphone while listening
    assert contrast(theme.danger, theme.window) >= GRAPHICS  # a muted microphone, errors


def test_contrast_is_measured_as_wcag_measures_it():
    assert contrast("#000000", "#ffffff") == pytest.approx(21.0)
    assert contrast("#777777", "#777777") == pytest.approx(1.0)
