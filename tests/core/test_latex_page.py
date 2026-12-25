"""A LaTeX block written as a page for the phone's web view, its formulas in MathML."""

from __future__ import annotations

import json

import pytest

from euterpes.core.latex_page import (
    BAD_FORMULA,
    EMPTY,
    UNCLOSED,
    UNKNOWN_COMMAND,
    UNKNOWN_ENVIRONMENT,
    LatexPageError,
    block_page,
)
from euterpes.mobile_score import _mathml as mathml


def body(text: str) -> str:
    """The page's body, without its head and style."""
    return block_page(text, mathml).split("<body>", 1)[1].removesuffix("</body></html>")


def test_formulas_are_written_by_the_converter_given() -> None:
    page = block_page(r"$x$ and $$y$$", lambda latex, shown: f"<{latex}{'!' if shown else ''}>")
    assert '<div class="par"><x> and <y!></div>' in page


def test_words_and_an_inline_formula() -> None:
    written = body(r"Hello \textbf{world} -- see $E = mc^2$.")
    assert written.startswith('<div class="par">Hello <b>world</b> – see <math')
    assert 'display="inline"' in written
    assert "<msup><mi>c</mi><mn>2</mn></msup>" in written
    assert written.endswith("</math>.</div>")


def test_the_page_is_set_as_the_desktops_block() -> None:
    page = block_page("x", mathml)
    assert page.startswith("<!DOCTYPE html>")
    assert "font: 20px/1.2" in page  # 10 pt read at 144 dpi
    assert "max-width: 690px" in page  # the article class's 345 pt line


@pytest.mark.parametrize(
    "latex",
    [r"$$\int_0^1 x\,dx$$", r"\[ \sum_i i \]", r"\begin{equation*} a = b \end{equation*}"],
)
def test_displayed_formulas(latex: str) -> None:
    assert 'display="block"' in body(latex)


def test_align_keeps_its_rows_aligned() -> None:
    written = body(r"\begin{align*} a &= b \\ c &= d \end{align*}")
    assert written.count("<mtr>") == 2
    assert '<mtd columnalign="right"><mi>a</mi></mtd>' in written


def test_paragraphs_lines_and_declarations() -> None:
    written = body("{\\large Big} words\\\\next\n\nAnother")
    assert '<span style="font-size: 1.2em">Big</span>' in written
    assert "words<br>next" in written
    assert written.count('<div class="par">') == 2


def test_accents_signs_and_escapes() -> None:
    written = body(r"\'el\`eve na\"ive \c{c}a, 50\% \& \$5~ok --- ``yes''")
    assert "élève naïve ça, 50% &amp; $5 ok — “yes”" in written


def test_a_comment_is_left_out_but_a_percent_sign_is_kept() -> None:
    assert body("kept % dropped\n100\\%") == '<div class="par">kept 100%</div>'
    assert body("one\\\\% dropped\ntwo") == '<div class="par">one<br>two</div>'


def test_a_list() -> None:
    written = body(r"\begin{itemize}\item one \item two\end{itemize}")
    assert "<ul><li>one </li><li>two</li></ul>" in written


def test_a_blank_line_inside_a_list_or_a_group_does_not_end_it() -> None:
    listed = body("\\begin{itemize}\n\n\\item one\n\n\\item two\\end{itemize}\n\nafter")
    assert "<ul><li>one<br></li><li>two</li></ul>" in listed
    assert listed.endswith('<div class="par">after</div>')
    assert ">Title<br>Words</div>" in body("\\begin{center}Title\n\nWords\\end{center}")
    assert 'em">big<br>still big</span></span> small' in body("{\\large big\n\nstill big} small")


def test_html_in_the_words_is_shown_as_written() -> None:
    assert "&lt;b&gt;" in body("<b>")


@pytest.mark.parametrize(
    ("latex", "message", "values"),
    [
        (r"\foo bar", UNKNOWN_COMMAND, {"command": "foo"}),
        (r"\begin{tabular}{c}x\end{tabular}", UNKNOWN_ENVIRONMENT, {"name": "tabular"}),
        (r"$\frac{1}{$", BAD_FORMULA, {"formula": r"\frac{1}{"}),
        ("$x", UNCLOSED, {"opened": "$"}),
        (r"\textbf{x", UNCLOSED, {"opened": "}"}),
        ("  % only a comment", EMPTY, {}),
    ],
)
def test_what_the_phone_cannot_draw_is_refused(
    latex: str, message: str, values: dict[str, str]
) -> None:
    with pytest.raises(LatexPageError) as refused:
        block_page(latex, mathml)
    assert refused.value.message == message
    assert refused.value.values == values


def test_the_phone_is_told_why_in_its_language() -> None:
    from euterpes import i18n
    from euterpes.mobile_score import latex_page

    assert json.loads(latex_page("$x$"))["error"] == ""
    i18n.load("de")
    try:
        refused = json.loads(latex_page(r"\foo"))
    finally:
        i18n.load("en")
    assert refused == {
        "page": "",
        "error": "Das Telefon kann \\foo in einem LaTeX-Block nicht zeichnen.",
    }
