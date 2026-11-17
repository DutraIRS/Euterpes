"""Static Euterpes website, rendered with Rational Web."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from rational import App, Page, h, unsafe_html

ROOT = Path(__file__).resolve().parents[1]
SITE_STRINGS = json.loads((ROOT / "tools" / "site_strings.json").read_text(encoding="utf-8"))
REPO = "https://github.com/DutraIRS/Euterpes"
PAGES = [
    ("index", "Overview"),
    ("getting-started", "Getting started"),
    ("score-text", "Score text"),
    ("playback", "Playback and metronome"),
    ("faq", "FAQ"),
    ("architecture", "Architecture"),
    ("development", "Development"),
]


@dataclass(frozen=True)
class Doc:
    """A rendered documentation page."""

    stem: str
    title: str
    body: str


def language_menu(t, links: list[tuple[str, str]]):
    """Return a native, keyboard-accessible locale switcher."""
    return h(
        "details",
        h("summary", t("language")),
        h(
            "ul",
            [h("li", h("a", label, href=href)) for label, href in links],
            class_="locale-options",
        ),
        class_="locale-menu",
    )


def chrome(up: str, t, locale_links: list[tuple[str, str]]):
    """Return shared site navigation."""
    return [
        h("a", t("skip"), href="#main", class_="skip"),
        h(
            "header",
            h(
                "div",
                h(
                    "a",
                    h("img", src=f"{up}assets/lyre.svg", alt="", width="32", height="32"),
                    " Euterpes",
                    href=up,
                    class_="brand",
                ),
                h(
                    "nav",
                    h("a", t("features"), href=f"{up}#features"),
                    h("a", t("documentation"), href=f"{up}docs/"),
                    h(
                        "a",
                        f"♥ {t('donate')}",
                        href="https://ko-fi.com/dutrairs",
                        class_="nav-donate",
                    ),
                    h("a", t("github"), href=REPO),
                    language_menu(t, locale_links),
                    h(
                        "label",
                        t("theme"),
                        h(
                            "select",
                            h("option", t("system"), value="system"),
                            h("option", t("light"), value="light"),
                            h("option", t("dark"), value="dark"),
                            id="theme-selector",
                            aria_label=t("choose_theme"),
                        ),
                        class_="theme-picker",
                    ),
                    aria_label=t("main_navigation"),
                ),
                class_="wrap header",
            ),
        ),
    ]


def footer(t):
    """Return the shared site footer."""
    return h(
        "footer",
        h(
            "div",
            h("span", t("footer_license")),
            h("a", t("source_code"), href=REPO),
            h("a", f"♥ {t('donate')}", href="https://ko-fi.com/dutrairs", class_="nav-donate"),
            class_="wrap footer",
        ),
    )


def make_app(
    docs: dict[str, Doc],
    locale_links: list[tuple[str, str]] | None = None,
    home_locale_links: list[tuple[str, str]] | None = None,
    locale: str = "en",
) -> App:
    """Create landing and documentation routes for static export."""
    app = App()
    translation_path = ROOT / "tools" / "site_locales" / f"{locale}.json"
    translations = (
        json.loads(translation_path.read_text(encoding="utf-8"))
        if translation_path.is_file()
        else {}
    )

    def t(key: str) -> str:
        return translations.get(key, SITE_STRINGS[key])

    locale_links = locale_links or []
    home_locale_links = home_locale_links or []
    app.title = t("home_title")
    app.description = t("home_meta")

    @app.page("/")
    class Home(Page):
        """Landing page."""

        def mount(self):
            self.title = t("home_title")
            self.description = t("home_meta")
            self.head_end = (
                '<link rel="stylesheet" href="style.css"><script src="site.js" defer></script>'
            )

        def render(self):
            return [
                h("a", t("skip"), href="#main", class_="skip"),
                h(
                    "header",
                    h(
                        "div",
                        h(
                            "a",
                            h("img", src="assets/lyre.svg", alt="", width="32", height="32"),
                            " Euterpes",
                            href="./",
                            class_="brand",
                        ),
                        h(
                            "nav",
                            h("a", t("features"), href="#features"),
                            h("a", t("documentation"), href="docs/"),
                            h(
                                "a",
                                t("donate"),
                                href="https://ko-fi.com/dutrairs",
                                class_="nav-donate",
                            ),
                            h("a", t("github"), href=REPO),
                            language_menu(
                                t,
                                [
                                    (label, href.removesuffix("docs/"))
                                    for label, href in home_locale_links
                                ],
                            ),
                            h(
                                "label",
                                t("theme"),
                                h(
                                    "select",
                                    h("option", t("system"), value="system"),
                                    h("option", t("light"), value="light"),
                                    h("option", t("dark"), value="dark"),
                                    id="theme-selector",
                                    aria_label=t("choose_theme"),
                                ),
                                class_="theme-picker",
                            ),
                            aria_label=t("main_navigation"),
                        ),
                        class_="wrap header",
                    ),
                ),
                h(
                    "main",
                    h(
                        "section",
                        h("p", t("hero_eyebrow"), class_="eyebrow"),
                        h("h1", t("hero_title")),
                        h("p", t("hero_description")),
                        h("p", t("status"), class_="status"),
                        h(
                            "div",
                            h("a", t("read_docs"), href="docs/", class_="button primary"),
                            h("a", t("view_source"), href=REPO, class_="button secondary"),
                            class_="actions",
                        ),
                        class_="wrap hero",
                    ),
                    h(
                        "section",
                        h(
                            "div",
                            h("p", t("current_app"), class_="eyebrow"),
                            h("h2", t("source_truth")),
                            h("p", t("source_truth_description")),
                            h(
                                "figure",
                                h(
                                    "img",
                                    src="assets/score-preview.png",
                                    alt=t("score_alt"),
                                    loading="lazy",
                                ),
                                h("figcaption", t("score_caption")),
                                class_="score-shot",
                            ),
                            class_="wrap",
                        ),
                        id="features",
                        class_="section",
                    ),
                    h(
                        "section",
                        h(
                            "div",
                            h(
                                "ul",
                                [
                                    h(
                                        "li",
                                        h("h3", t("text_editing")),
                                        h("p", t("text_editing_description")),
                                    ),
                                    h(
                                        "li",
                                        h("h3", t("live_score")),
                                        h("p", t("live_score_description")),
                                    ),
                                    h(
                                        "li",
                                        h("h3", t("playback")),
                                        h("p", t("playback_description")),
                                    ),
                                    h(
                                        "li",
                                        h("h3", t("open_development")),
                                        h("p", t("open_development_description")),
                                    ),
                                ],
                                class_="cards",
                            ),
                            h("p", t("roadmap_limit")),
                            class_="wrap section",
                            id="limits",
                        ),
                    ),
                    h(
                        "section",
                        h(
                            "div",
                            h("h2", t("start_here")),
                            h(
                                "p",
                                h("a", t("getting_started"), href="docs/getting-started.html"),
                                " · ",
                                h("a", t("score_text"), href="docs/score-text.html"),
                                " · ",
                                h("a", t("development"), href="docs/development.html"),
                            ),
                            h("p", t("read_docs_in"), class_="language-label"),
                            h(
                                "ul",
                                [
                                    h("li", h("a", label, href=href))
                                    for label, href in home_locale_links
                                ],
                                class_="language-list",
                            ),
                            class_="wrap",
                        ),
                        class_="section tinted",
                    ),
                    id="main",
                ),
                h(
                    "footer",
                    h(
                        "div",
                        h("span", t("footer_license")),
                        h("a", t("github"), href=REPO),
                        class_="wrap footer",
                    ),
                ),
            ]

    @app.page("/docs/")
    class DocsIndex(Page):
        """Documentation index."""

        def mount(self):
            self.title = f"{docs['index'].title} — Euterpes"
            self.description = t("docs_meta")
            self.head_end = (
                '<link rel="stylesheet" href="../style.css">'
                '<script src="../site.js" defer></script>'
            )

        def render(self):
            return [
                *chrome("../", t, locale_links),
                h(
                    "main",
                    h("p", docs["index"].title, class_="eyebrow"),
                    h("div", unsafe_html(docs["index"].body), class_="prose"),
                    h(
                        "section",
                        h("h2", t("read_docs_other_language")),
                        h(
                            "ul",
                            [h("li", h("a", label, href=href)) for label, href in locale_links],
                        ),
                        class_="language-panel",
                    ),
                    id="main",
                    class_="wrap doc-main",
                ),
                footer(t),
            ]

    @app.page("/docs/{stem}.html", paths=[{"stem": stem} for stem in docs if stem != "index"])
    class Documentation(Page):
        """One generated documentation page."""

        stem: str

        def mount(self):
            self.doc = docs[self.stem]
            self.title = f"{self.doc.title} — Euterpes"
            self.description = f"{self.doc.title} {t('page_meta_suffix')}"
            self.head_end = (
                '<link rel="stylesheet" href="../style.css">'
                '<script src="../site.js" defer></script>'
            )

        def render(self):
            nav = h(
                "aside",
                h("h2", t("on_this_page")),
                h(
                    "ul",
                    [
                        h("li", h("a", doc.title, href=f"{doc.stem}.html"))
                        for doc in docs.values()
                        if doc.stem != "index"
                    ],
                ),
                class_="sidebar",
            )
            content = h("article", unsafe_html(self.doc.body), class_="prose")
            page_locale_links = [
                (label, f"{href.rstrip('/')}/{self.doc.stem}.html") for label, href in locale_links
            ]
            return [
                *chrome("../", t, page_locale_links),
                h(
                    "main",
                    h("p", t("documentation_eyebrow"), class_="eyebrow"),
                    h("h1", self.doc.title),
                    h("div", nav, content, class_="wrap doc-layout"),
                    id="main",
                    class_="doc-page",
                ),
                footer(t),
            ]

    return app
