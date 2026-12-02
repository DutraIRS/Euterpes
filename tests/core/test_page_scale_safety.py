"""Physical page fitting must not return an overflowing result."""

from types import SimpleNamespace

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.lilypond import parse
from euterpes.core.page_scale import PageLayoutError, fit_page_layout, staff_space_mm


@pytest.mark.parametrize(
    ("space", "height", "margin"),
    [(1, 20, 10), (1, 20, 20), (0, 100, 10), (1, float("nan"), 10), (1, 100, -1)],
)
def test_invalid_page_is_rejected_before_layout(space, height, margin):
    def unexpected(_scale):
        pytest.fail("invalid dimensions must not be laid out")

    with pytest.raises(PageLayoutError):
        fit_page_layout(space, height, margin, unexpected)


def test_nonconverging_reflow_does_not_return_an_overflowing_layout():
    calls = []

    def never_fits(scale):
        calls.append(scale)
        return SimpleNamespace(
            height=20 / scale,
            systems=(SimpleNamespace(top=0.0, bottom=20 / scale),),
        )

    with pytest.raises(PageLayoutError, match="could not be fitted"):
        fit_page_layout(1, 10, 0, never_fits)
    assert len(calls) == 33


def test_the_layout_after_the_last_allowed_reflow_is_checked():
    calls = []

    def eventually_fits(scale):
        calls.append(scale)
        physical_height = 2 if len(calls) == 33 else 20
        return SimpleNamespace(
            height=physical_height / scale,
            systems=(SimpleNamespace(top=0.0, bottom=physical_height / scale),),
        )

    scale, layout = fit_page_layout(1, 10, 0, eventually_fits)
    assert len(calls) == 33
    assert layout.systems[0].bottom * scale < 10


def test_a_title_without_systems_is_fitted_too():
    score = parse(r'\header { title = "A title" } { }').score
    scale, layout = fit_page_layout(
        1.75, 4, 0, lambda _scale: layout_score(score, LayoutOptions(width=100))
    )
    assert not layout.systems
    assert layout.height * scale <= 4
    assert scale < 1.75


def test_nonfinite_system_bounds_do_not_pass_maximum_calculation():
    def broken(_scale):
        return SimpleNamespace(
            height=10,
            systems=(
                SimpleNamespace(top=0.0, bottom=1.0),
                SimpleNamespace(top=float("nan"), bottom=2.0),
            ),
        )

    with pytest.raises(PageLayoutError, match="invalid vertical dimensions"):
        fit_page_layout(1, 100, 0, broken)


@pytest.mark.parametrize("percent", [float("nan"), float("inf"), -float("inf")])
def test_nonfinite_explicit_print_size_is_rejected(percent):
    with pytest.raises(PageLayoutError, match="finite"):
        staff_space_mm(None, percent)
