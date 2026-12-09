"""The Euterpes website as a Rational Web app (https://github.com/DutraIRS/Rational-Web).

Pages are built from components: the head, the header with its language menu and theme
toggle, the footer, the landing page and the documentation layout. Content is data: the
landing page's strings come from tools/site_strings.json (English) and
tools/site_locales/<locale>.json, and the documentation pages from docs/ (see build_site.py).

The app is only ever exported (tools/build_site.py). Every page is static, every link is
relative (shared assets live once at the site root), and there is no Rational theme, runtime or
inline style or script, so the site keeps its own stylesheet and its strict
Content-Security-Policy.
"""

from __future__ import annotations

import json
import posixpath
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from rational import App, Page, h, unsafe_html

from euterpes import (
    HOMEPAGE_URL,
    ISSUES_URL,
    MS_STORE_URL,
    RELEASES_URL,
    REPO_URL,
    SNAP_URL,
    SPONSOR_URL,
)

TOOLS = Path(__file__).resolve().parent
RATIONAL_WEB = "https://github.com/DutraIRS/Rational-Web"
ENGLISH = json.loads((TOOLS / "site_strings.json").read_text(encoding="utf-8"))

# Sidebar order and English names (file stem, label). Pages present in docs/ but missing here
# follow the listed ones; listed pages that do not exist yet are left out.
PAGES = [
    ("index", "Overview"),
    ("tutorial", "Tutorial: first 30 minutes"),
    ("getting-started", "Getting started"),
    ("writing", "Writing in text and on the staff"),
    ("score-text", "Score text"),
    ("playback", "Playback and metronome"),
    ("practice", "Practice"),
    ("tuner", "Tuner"),
    ("library", "Library"),
    ("composition", "Composition"),
    ("import-export", "Import and export"),
    ("command-line", "Command line"),
    ("options", "Options"),
    ("privacy", "Privacy"),
    ("keyboard-shortcuts", "Keyboard shortcuts"),
    ("faq", "FAQ"),
    ("architecture", "Architecture"),
    ("development", "Development"),
]
TUTORIAL_STEMS = ("tutorial", "getting-started", "index")

CSP = (
    "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; "
    "media-src 'self'; "
    "base-uri 'none'; form-action 'none'"
)

# Every translation the site could have: folder -> (native name, HTML language, right-to-left,
# browser language prefixes that redirect to it, locale code of docs/locales and
# tools/site_locales).
ALL_LANGS = {
    "ar": ("العربية", "ar", True, ["ar"], "ar"),
    "de": ("Deutsch", "de", False, ["de"], "de"),
    "es": ("Español", "es", False, ["es"], "es"),
    "fr": ("Français", "fr", False, ["fr"], "fr"),
    "it": ("Italiano", "it", False, ["it"], "it"),
    "ja": ("日本語", "ja", False, ["ja"], "ja"),
    "ko": ("한국어", "ko", False, ["ko"], "ko"),
    "pt-br": ("Português (Brasil)", "pt-BR", False, ["pt"], "pt_BR"),
    "ru": ("Русский", "ru", False, ["ru"], "ru"),
    "zh-cn": ("简体中文", "zh-CN", False, ["zh"], "zh_CN"),
}
SHIPPED_LANGS = tuple(ALL_LANGS)
LANGS = {folder: ALL_LANGS[folder] for folder in SHIPPED_LANGS}
GLOBE_ICON = (
    '<svg class="globe" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" '
    'focusable="false"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.4 2.5 3.6 5.5 '
    '3.6 9s-1.2 6.5-3.6 9c-2.4-2.5-3.6-5.5-3.6-9s1.2-6.5 3.6-9z"/></svg>'
)
THEME_ICONS = (
    '<svg class="i-system" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" '
    'focusable="false"><circle cx="12" cy="12" r="8.5"/><path d="M12 3.5v17a8.5 8.5 0 0 0 0-17z" '
    'class="fill"/></svg>'
    '<svg class="i-light" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" '
    'focusable="false"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5'
    'M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8"/></svg>'
    '<svg class="i-dark" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" '
    'focusable="false"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></svg>'
)
SHOT_SIZES: dict[str, tuple[int, int]] = {}
DEFAULT_SHOT_SIZE = (1440, 900)
"""The window of tools/screenshots.py."""
PHONE_SHOT_SIZE = (540, 1200)
"""A phone screenshot: the emulator's 1080 × 2400 screen at half size."""
PHONE_SHOTS = (
    ("write", "shot_write"),
    ("practice", "shot_practice"),
    ("tools", "phone_tools"),
    ("library", "shot_library"),
)
"""The phone pages shown, each ``assets/screenshots/phone-<name>-<theme>.png``, and caption."""


def rel(src: str, dest: str) -> str:
    """The relative link from the page file *src* to *dest* (a directory ends with "/")."""
    is_dir = dest.endswith("/") or dest == "."
    out = posixpath.relpath(dest.rstrip("/") or ".", posixpath.dirname(src) or ".")
    if is_dir:
        out = "./" if out == "." else out + "/"
    return out


def landing_dir(folder: str) -> str:
    """The directory holding a language's landing page ("." for English)."""
    return f"{folder}/" if folder else "."


def landing_file(folder: str) -> str:
    """The file of a language's landing page, relative to the site root."""
    return f"{folder}/index.html" if folder else "index.html"


def doc_file(folder: str, stem: str) -> str:
    """The file of a documentation page, relative to the site root."""
    return f"{folder}/docs/{stem}.html" if folder else f"docs/{stem}.html"


def absolute(dest: str) -> str:
    """The public address of a site path, for canonical and alternate links."""
    dest = "" if dest == "." else dest
    return HOMEPAGE_URL + dest


@dataclass(frozen=True)
class Doc:
    """One rendered documentation page."""

    folder: str  # "" for English
    stem: str
    title: str  # the page's own heading
    label: str  # its name in the documentation menu
    description: str
    body: str  # rendered Markdown
    source_url: str
    menu: tuple[tuple[str, str, bool], ...]  # (stem, label, is the English fallback)


class Strings:
    """The interface text of one language, with English for anything not yet translated."""

    def __init__(self, folder: str) -> None:
        """Load the strings of language *folder* ("" for English)."""
        self.folder = folder
        self.data = dict(ENGLISH)
        if folder:
            path = TOOLS / "site_locales" / f"{LANGS[folder][4]}.json"
            if path.is_file():
                self.data.update(json.loads(path.read_text(encoding="utf-8")))

    def __call__(self, key: str) -> str:
        """Return the string for *key*."""
        return self.data[key]

    def around(self, key: str) -> tuple[str, str]:
        """Split a string at its "{link}" placeholder into the text before and after."""
        before, _sep, after = self.data[key].partition("{link}")
        return before, after


@dataclass(frozen=True)
class Ctx:
    """Where a page is, so that its links are right: relative, or rooted for the 404 page."""

    folder: str
    file: str  # the page's file, relative to the site root
    t: Strings
    tutorial: str | None  # site path of the tutorial page, if there is one
    docs_folders: frozenset[str] = frozenset()  # languages that have documentation of their own
    rooted: str | None = None  # the URL path prefix, for the 404 page only

    @property
    def docs_index(self) -> str:
        """The documentation overview in this language, or English if it has none."""
        return self.to(doc_file(self.folder if self.folder in self.docs_folders else "", "index"))

    def to(self, dest: str) -> str:
        """Link to the site path *dest* from this page."""
        if self.rooted is None:
            return rel(self.file, dest)
        return self.rooted + ("" if dest == "." else dest)

    @property
    def home(self) -> str:
        """This language's landing page."""
        return self.to(landing_dir(self.folder))


def link(text: str, href: str, rel_: str | None = None):
    """An anchor."""
    return h("a", text, href=href, rel=rel_ or None)


# --- head -----------------------------------------------------------------------------------


def head_start() -> str:
    """The Content-Security-Policy, first in the head."""
    return f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'


def head_end(c: Ctx, alternates: list[tuple[str, str]], canonical: str | None) -> str:
    """Icons, styles, the theme script and the language alternates."""
    parts = [
        '<meta name="referrer" content="strict-origin-when-cross-origin">',
        '<meta name="color-scheme" content="light dark">',
        f'<link rel="icon" type="image/png" href="{c.to("assets/favicon.png")}">',
        f'<link rel="stylesheet" href="{c.to("style.css")}">',
        f'<script src="{c.to("site.js")}"></script>',
        f'<script src="{c.to("assets/lang.js")}" defer></script>',
    ]
    if canonical:
        parts.append(f'<link rel="canonical" href="{canonical}">')
    for code, href in alternates:
        parts.append(f'<link rel="alternate" hreflang="{code}" href="{href}">')
    return "".join(parts)


# --- language links -------------------------------------------------------------------------


def language_entries() -> list[tuple[str, str, str]]:
    """(folder, native name, HTML language) of every language, English first."""
    return [("", "English", "en")] + [(f, v[0], v[1]) for f, v in LANGS.items()]


def language_targets(
    c: Ctx, docs: dict[tuple[str, str], Doc], stem: str | None
) -> list[tuple[str, str, str, str]]:
    """(folder, name, HTML language, site path) to reach this page in each language."""
    out = []
    for folder, name, code in language_entries():
        if stem is None:
            dest = landing_dir(folder)
        elif (folder, stem) in docs:
            dest = doc_file(folder, stem)
        else:
            dest = doc_file(folder, "index")
        out.append((folder, name, code, dest))
    return out


def language_items(c: Ctx, targets):
    """List items linking to each language (native names, no flags)."""
    return [
        h(
            "li",
            h(
                "a",
                name,
                href=c.to(dest),
                lang=code,
                hreflang=code,
                aria_current="true" if folder == c.folder else None,
            ),
        )
        for folder, name, code, dest in targets
    ]


# --- chrome ---------------------------------------------------------------------------------


def header(c: Ctx, targets):
    """The sticky header: brand, links, language menu, theme toggle, Donate and Download."""
    t = c.t
    features = f"{c.home}#features"
    download = f"{c.home}#download"
    heart = h("span", "♥", aria_hidden="true")

    def nav_links():
        links = [h("li", h("a", t("features"), href=features))]
        if c.tutorial:
            links.append(h("li", h("a", t("tutorial"), href=c.to(c.tutorial))))
        links.append(h("li", h("a", t("docs"), href=c.docs_index)))
        links.append(h("li", h("a", "GitHub", href=REPO_URL)))
        return links

    theme_label = t("theme")
    return h(
        "header",
        h(
            "div",
            h(
                "a",
                h("img", src=c.to("assets/favicon.png"), alt="", width="28", height="28"),
                " ",
                h("span", "Euterpes", class_="brand-name"),
                class_="brand",
                href=c.home,
            ),
            h(
                "nav",
                h(
                    "ul",
                    nav_links(),
                    h(
                        "li",
                        h(
                            "a",
                            heart,
                            f" {t('donate')}",
                            class_="nav-donate",
                            href=SPONSOR_URL,
                            rel="noopener",
                        ),
                    ),
                    h("li", h("a", t("download"), class_="nav-cta", href=download)),
                    class_="nav",
                ),
                class_="nav-wide",
                aria_label=t("nav_label"),
            ),
            h(
                "details",
                h("summary", unsafe_html(GLOBE_ICON), h("span", t("languages"), class_="sr-only")),
                h(
                    "ul",
                    language_items(c, targets),
                    class_="lang-switch-panel",
                    aria_label=t("languages"),
                ),
                class_="lang-switch",
            ),
            h(
                "button",
                unsafe_html(THEME_ICONS),
                h("span", theme_label, class_="sr-only"),
                type="button",
                class_="theme-toggle",
                id="theme-toggle",
                aria_label=theme_label,
                title=theme_label,
                data_label=theme_label,
                data_system=t("theme_system"),
                data_light=t("theme_light"),
                data_dark=t("theme_dark"),
            ),
            h(
                "div",
                h(
                    "a",
                    heart,
                    h("span", t("donate"), class_="hbtn-text", aria_hidden="true"),
                    class_="hbtn donate",
                    href=SPONSOR_URL,
                    rel="noopener",
                    aria_label=t("donate"),
                ),
                h("a", t("download"), class_="hbtn cta", href=download),
                h(
                    "details",
                    h(
                        "summary",
                        h("span", class_="menu-icon", aria_hidden="true"),
                        h("span", t("menu"), class_="sr-only"),
                    ),
                    h("ul", nav_links(), class_="menu-panel"),
                    class_="menu",
                ),
                class_="header-actions",
            ),
            class_="wrap header-row",
        ),
        class_="site-header",
    )


def footer(c: Ctx, targets):
    """The footer: licence, links, every language and the Rational Web credit."""
    t = c.t
    before, after = t.around("license")
    licence = h(
        "span",
        before,
        h("a", t("unlicense"), href=f"{REPO_URL}/blob/main/LICENSE"),
        after,
    )
    links = [
        link(t("documentation"), c.docs_index),
        link("GitHub", REPO_URL),
        link(t("issues"), ISSUES_URL),
        link(t("donate"), SPONSOR_URL, "noopener"),
    ]
    return h(
        "footer",
        h(
            "div",
            h(
                "p",
                h("img", src=c.to("assets/favicon.png"), alt="", width="20", height="20"),
                " ",
                licence,
            ),
            h("ul", [h("li", item) for item in links], class_="nav"),
            class_="wrap footer-row",
        ),
        h("ul", language_items(c, targets), class_="nav lang-row", aria_label=t("languages")),
        h(
            "p",
            "Proudly developed with ",
            h("a", "RationalWeb", href=RATIONAL_WEB),
            class_="made-with",
        ),
        class_="site-footer",
    )


# --- landing page ---------------------------------------------------------------------------


def shot(c: Ctx, name: str, eager: bool = False, phone: bool = False):
    """A screenshot in both colour schemes; the stylesheet shows the one that matches.

    A phone's (``phone-<name>-<theme>.png``) stands in a frame of its own.
    """
    if phone:
        width, height = PHONE_SHOT_SIZE
        file, alt = f"phone-{name}", c.t(f"alt_phone_{name}")
    else:
        width, height = SHOT_SIZES.get(name, DEFAULT_SHOT_SIZE)
        file, alt = name, c.t(f"alt_{name}")

    def image(theme: str):
        return h(
            "img",
            class_=f"for-{theme}",
            src=c.to(f"assets/screenshots/{file}-{theme}.png"),
            width=str(width),
            height=str(height),
            alt=alt,
            loading=None if eager else "lazy",
            decoding="async",
        )

    return h("figure", image("light"), image("dark"), class_="shot phone" if phone else "shot")


def phone_section(c: Ctx):
    """The Android app: its pages in phone frames, in light or dark like the rest."""
    t = c.t
    return h(
        "section",
        h(
            "div",
            h("h2", t("phone_title"), class_="section-title"),
            h("p", t("phone_lead"), class_="section-lead"),
            h(
                "ul",
                [
                    h("li", shot(c, name, phone=True), h("p", t(caption), class_="caption"))
                    for name, caption in PHONE_SHOTS
                ],
                class_="phones",
            ),
            play_badge(c, class_="actions"),
            class_="wrap",
        ),
        class_="section",
        id="android",
    )


def store_badge(c: Ctx, asset: str, alt: str, width: int, href: str):
    """A store's own badge, kept with the site (the page loads nothing from elsewhere)."""
    image = h("img", src=c.to(f"assets/{asset}"), alt=alt, width=str(width), height="56")
    return h("a", image, class_="store-badge", href=href, rel="noopener")


def store_installer(page: str) -> str:
    """The link of Microsoft's badge, for the app whose Store page is ``page``.

    It downloads the Store's small installer for the app, which installs it from the Store.
    """
    product = page.rstrip("/").rsplit("/", 1)[-1].lower()
    return f"https://get.microsoft.com/installer/download/{product}?referrer=appbadge"


def play_badge(c: Ctx, class_: str):
    """Google Play's badge in a row of its own; nothing while there is no listing."""
    if not PLAY_STORE_URL:
        return []
    badge = store_badge(c, "google-play.png", c.t("download_play"), 188, PLAY_STORE_URL)
    return h("div", badge, class_=class_)


def video_section(c: Ctx):
    """The clips from ``assets/videos/manifest.json``, when they have been rendered.

    Each entry is one clip in this page's language (English for the root), with
    its poster, captions and a native player. When the manifest is missing the
    section disappears: the site builds either way.
    """
    manifest_path = (
        Path(__file__).resolve().parent.parent / "website" / "assets" / "videos" / "manifest.json"
    )
    if not manifest_path.is_file():
        return None
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    folder = LANGS.get(c.folder, ("", "en", False, [], "en"))[4]
    mine = [
        entry
        for entry in manifest
        if entry.get("locale", "en") == folder
        or (folder == "en" and entry.get("locale", "en") == "en")
    ]
    if not mine:
        return None

    def player(entry: dict):
        poster = c.to(f"assets/videos/{entry['poster']}")
        source = c.to(f"assets/videos/{entry['video']}")
        captions = c.to(f"assets/videos/{entry['captions']}")
        code = LANGS.get(c.folder, ("", "en", False, [], "en"))[1]
        return h(
            "video",
            h("source", src=source, type="video/mp4"),
            h("track", kind="captions", src=captions, srclang=code, label=code, default=True),
            poster=poster,
            width="640",
            height="360",
            controls=True,
            preload="none",
            aria_label=entry["title"],
        )

    cards = [
        h(
            "li",
            player(entry),
            h("p", entry["title"], class_="caption"),
        )
        for entry in mine
    ]
    return h(
        "section",
        h(
            "div",
            h("h2", c.t("videos_title"), class_="section-title"),
            h("p", c.t("videos_lead"), class_="section-lead"),
            h("ul", cards, class_="videos"),
            class_="wrap",
        ),
        class_="section",
        id="videos",
    )


def buttons(c: Ctx, extra_class: str = ""):
    """Download and Donate, side by side."""
    t = c.t
    return h(
        "div",
        h("a", t("download_win"), class_="button primary", href=RELEASES_URL, rel="noopener"),
        h(
            "a",
            h("span", "♥", aria_hidden="true"),
            " ",
            t("donate_kofi"),
            class_="button donate",
            href=SPONSOR_URL,
            rel="noopener",
        ),
        class_=f"actions {extra_class}".strip(),
    )


# The Microsoft Store's address is MS_STORE_URL in euterpes/__init__.py, which the program reads
# too. Emptying Google Play's hides its badge and the Android row; the "install_1" strings name
# Google Play, so change them with it.
PLAY_STORE_URL = "https://play.google.com/store/apps/details?id=io.github.dutrairs.euterpes"
"""The Google Play listing. Empty: no badge, and no Android row."""
DOWNLOADS = f"{RELEASES_URL}/download"
"""Where the release workflow puts each file; the names carry no version."""


def downloads(c: Ctx):
    """Every way to get Euterpes, as ZettelApp lists them: Windows, Android, then Linux.

    Each store's own badge comes first, kept with the site (the page loads nothing from
    elsewhere); the files of the GitHub release stay beside them as the other way.
    """
    t = c.t

    def button(label: str, href: str, primary: bool = False):
        return h(
            "a",
            label,
            class_="button primary" if primary else "button secondary",
            href=href,
            rel="noopener",
        )

    windows = [
        button(t("download_exe"), f"{DOWNLOADS}/Euterpes-Setup.exe", primary=not MS_STORE_URL),
        button(t("download_zip"), f"{DOWNLOADS}/Euterpes-Portable.zip"),
    ]
    if MS_STORE_URL:
        link = store_installer(MS_STORE_URL)
        store = store_badge(c, "microsoft-store.svg", t("download_store"), 205, link)
        windows.insert(0, store)
    linux = [
        button(t("download_deb"), f"{DOWNLOADS}/Euterpes-Linux-amd64.deb"),
        button(t("download_tar"), f"{DOWNLOADS}/Euterpes-Linux-x86_64.tar.gz"),
        button(t("download_flatpak"), f"{DOWNLOADS}/Euterpes-Linux-x86_64.flatpak"),
    ]
    if SNAP_URL:
        snap_alt = t("download_snap_label").rstrip(":： ")
        linux.insert(0, store_badge(c, "snap-store.svg", snap_alt, 182, SNAP_URL))
        snap = h(
            "p",
            t("download_snap_label"),
            " ",
            h("code", "sudo snap install euterpes"),
            class_="fine",
        )
    else:
        snap = h("p", t("download_snap_soon"), class_="fine")
    android_row = (
        [h("p", t("download_android"), class_="eyebrow"), play_badge(c, class_="actions")]
        if PLAY_STORE_URL
        else []
    )
    return h(
        "div",
        h(
            "div",
            h("p", t("download_windows"), class_="eyebrow"),
            h("div", windows, class_="actions"),
            android_row,
            h("p", t("download_linux"), class_="eyebrow"),
            h("div", linux, class_="actions"),
            snap,
            h(
                "p",
                t("download_checksums_note"),
                " ",
                h("a", t("all_releases"), href=RELEASES_URL, rel="noopener"),
                class_="fine",
            ),
            class_="downloads",
        ),
    )


def split(c: Ctx, name: str, reverse: bool, section_id: str | None = None):
    """A feature: text with three points beside a screenshot."""
    t = c.t
    return h(
        "section",
        h(
            "div",
            h(
                "div",
                h("p", t(f"{name}_eyebrow"), class_="eyebrow"),
                h("h2", t(f"{name}_title")),
                h("p", t(f"{name}_text")),
                h("ul", [h("li", t(f"{name}_{n}")) for n in (1, 2, 3)], class_="ticks"),
                class_="split-text",
            ),
            shot(c, name, eager=False),
            class_="wrap split reverse" if reverse else "wrap split",
        ),
        class_="showcase",
        id=section_id,
    )


def card(title: str, text: str):
    """A small feature card."""
    return h("li", h("h3", title), h("p", text), class_="card")


def landing_body(c: Ctx, targets, docs: dict[tuple[str, str], Doc]):
    """The landing page."""
    t = c.t
    faq_href = c.to(doc_file(c.folder if (c.folder, "faq") in docs else "", "faq"))
    more = [
        card(t(f"more_{k}_title"), t(f"more_{k}_text"))
        for k in ("import", "export", "library", "themes", "cli", "text")
    ]
    hero = h(
        "section",
        h(
            "div",
            h(
                "img",
                class_="hero-icon",
                src=c.to("assets/lyre.svg"),
                alt="",
                width="96",
                height="96",
            ),
            h("p", t("hero_kicker"), class_="eyebrow kicker"),
            h("h1", t("hero_title")),
            h("p", t("hero_lead"), class_="lead"),
            buttons(c),
            h(
                "p",
                t("download_note"),
                " · ",
                h("a", t("all_releases"), href=RELEASES_URL, rel="noopener"),
                class_="fine",
            ),
            class_="wrap hero-inner",
        ),
        h("div", shot(c, "write", eager=True), class_="wrap hero-shot"),
        class_="hero",
    )
    gallery = h(
        "section",
        h(
            "div",
            h("h2", t("gallery_title"), class_="section-title"),
            h("p", t("gallery_lead"), class_="section-lead"),
            h(
                "ul",
                [
                    h("li", shot(c, n), h("p", t(f"shot_{n}"), class_="caption"))
                    for n in ("metronome", "library", "tutorial")
                ],
                class_="gallery",
            ),
            class_="wrap",
        ),
        class_="section tinted",
        id="gallery",
    )
    more_section = h(
        "section",
        h(
            "div",
            h("h2", t("more_title"), class_="section-title"),
            h("p", t("more_lead"), class_="section-lead"),
            h("ul", more, class_="cards"),
            class_="wrap",
        ),
        class_="section",
    )
    videos = video_section(c)
    privacy = h(
        "section",
        h(
            "div",
            h("p", t("privacy_eyebrow"), class_="eyebrow"),
            h("h2", t("privacy_title")),
            h("p", t("privacy_text")),
            h("ul", [h("li", t(f"privacy_{n}")) for n in (1, 2, 3)], class_="ticks"),
            class_="wrap narrow",
        ),
        class_="section tinted",
        id="privacy",
    )
    install = h(
        "section",
        h(
            "div",
            h("h2", t("install_title"), class_="section-title"),
            h("p", t("install_lead"), class_="section-lead"),
            h("ol", [h("li", t(f"install_{n}")) for n in (1, 2, 3)], class_="steps"),
            downloads(c),
            h(
                "p",
                h(
                    "a",
                    t("install_source"),
                    href=c.to(
                        doc_file(
                            c.folder if (c.folder, "getting-started") in docs else "",
                            "getting-started",
                        )
                    ),
                ),
                class_="fine center",
            ),
            class_="wrap narrow",
        ),
        class_="section",
        id="download",
    )
    faq = h(
        "section",
        h(
            "div",
            h("h2", t("faq_title"), class_="section-title"),
            h(
                "ul",
                [card(t(f"faq_q{n}"), t(f"faq_a{n}")) for n in (1, 2, 3)],
                class_="cards",
            ),
            h("p", h("a", t("faq_more"), href=faq_href, class_="more"), class_="center"),
            class_="wrap",
        ),
        class_="section tinted",
        id="faq",
    )
    support = h(
        "section",
        h(
            "div",
            h("h2", t("support_title")),
            h("p", t("support_text")),
            h(
                "div",
                h(
                    "a",
                    h("span", "♥", aria_hidden="true"),
                    " ",
                    t("donate_kofi"),
                    class_="button donate",
                    href=SPONSOR_URL,
                    rel="noopener",
                ),
                class_="actions",
            ),
            class_="wrap support",
        ),
        class_="section",
    )
    return [
        h("a", t("skip"), class_="skip", href="#main"),
        header(c, targets),
        h(
            "main",
            hero,
            split(c, "write", False, "features"),
            split(c, "practice", True),
            split(c, "tuner", False),
            split(c, "composition", True),
            gallery,
            phone_section(c),
            videos,
            more_section,
            privacy,
            install,
            faq,
            support,
            id="main",
        ),
        footer(c, targets),
    ]


# --- documentation pages --------------------------------------------------------------------


def doc_body(c: Ctx, doc: Doc, targets):
    """A documentation page: sidebar (a menu on phones), the page and a link to edit it."""
    t = c.t

    def menu_items():
        items = []
        for stem, label, fallback in doc.menu:
            folder = "" if fallback else doc.folder
            items.append(
                h(
                    "li",
                    h(
                        "a",
                        label,
                        href=c.to(doc_file(folder, stem)),
                        lang="en" if fallback and doc.folder else None,
                        aria_current="page" if stem == doc.stem else None,
                    ),
                )
            )
        return items

    before, after = t.around("mistake")
    return [
        h("a", t("skip"), class_="skip", href="#content"),
        header(c, targets),
        h(
            "div",
            h(
                "nav",
                h(
                    "details",
                    h(
                        "summary",
                        h(
                            "span",
                            h("span", t("documentation"), class_="docs-menu-label"),
                            h("span", doc.label, class_="docs-menu-current"),
                            class_="docs-menu-text",
                        ),
                    ),
                    h("ul", menu_items()),
                    class_="docs-menu",
                ),
                h("div", h("h2", t("documentation")), h("ul", menu_items()), class_="docs-list"),
                class_="docs-nav",
                aria_label=t("documentation"),
            ),
            h(
                "main",
                unsafe_html(doc.body),
                h("p", before, h("a", t("edit"), href=doc.source_url), after, class_="doc-footer"),
                id="content",
                class_="doc",
            ),
            class_="wrap docs-layout",
        ),
        footer(c, targets),
    ]


# --- the app ----------------------------------------------------------------------------------


def make_app(docs: dict[tuple[str, str], Doc]) -> App:  # noqa: C901 (route classes nest here)
    """Every page of the site: the landing pages, *docs* keyed by (folder, stem), and a 404."""
    app = App(title="Euterpes", theme=None, favicon=False)
    docs_folders = frozenset(folder for folder, _stem in docs)
    folders = list(LANGS)

    def ctx(folder: str, file: str, rooted: str | None = None) -> Ctx:
        tutorial = None
        for scope in (folder, ""):
            if (scope, "tutorial") in docs:
                tutorial = doc_file(scope, "tutorial")
                break
        strings = Strings(folder)
        return Ctx(folder, file, strings, tutorial, docs_folders, rooted)

    def language(page: Page, folder: str) -> None:
        if folder:
            _name, page.lang, rtl, _prefixes, _locale = LANGS[folder]
            page.dir = "rtl" if rtl else None
        else:
            page.lang = "en"

    def alternates(targets, docs_only: bool):
        out = []
        for folder, _name, code, dest in targets:
            if docs_only and not dest.startswith(doc_file(folder, "")):
                continue
            out.append((code, absolute(dest)))
        english = [href for code, href in out if code == "en"]
        return [*out, ("x-default", english[0])] if english else out

    def landing_setup(page: Page, folder: str) -> tuple[Ctx, list]:
        c = ctx(folder, landing_file(folder))
        page.title, page.description = c.t("title"), c.t("description")
        language(page, folder)
        targets = language_targets(c, docs, None)
        page.head_start = head_start()
        page.head_end = head_end(c, alternates(targets, False), absolute(landing_dir(folder)))
        return c, targets

    @app.page("/")
    class Home(Page):
        """The English landing page."""

        def mount(self):
            self.c, self.targets = landing_setup(self, "")

        def render(self):
            return landing_body(self.c, self.targets, docs)

    @app.page("/{folder}/", paths=[{"folder": f} for f in folders])
    class TranslatedHome(Page):
        """A translated landing page."""

        folder: str

        def mount(self):
            self.c, self.targets = landing_setup(self, self.folder)

        def render(self):
            return landing_body(self.c, self.targets, docs)

    def doc_setup(page: Page, doc: Doc) -> tuple[Ctx, list]:
        c = ctx(doc.folder, doc_file(doc.folder, doc.stem))
        page.title = c.t("doc_title").format(t=doc.title)
        page.description = doc.description
        language(page, doc.folder)
        targets = language_targets(c, docs, doc.stem)
        page.head_start = head_start()
        exact = [x for x in targets if (x[0], doc.stem) in docs]
        page.head_end = head_end(c, alternates(exact, True), absolute(c.file))
        return c, targets

    @app.page("/docs/{stem}.html", paths=[{"stem": s} for (f, s) in docs if not f])
    class EnglishDoc(Page):
        """An English documentation page."""

        stem: str

        def mount(self):
            self.doc = docs[("", self.stem)]
            self.c, self.targets = doc_setup(self, self.doc)

        def render(self):
            return doc_body(self.c, self.doc, self.targets)

    @app.page(
        "/{folder}/docs/{stem}.html", paths=[{"folder": f, "stem": s} for (f, s) in docs if f]
    )
    class TranslatedDoc(Page):
        """A translated documentation page."""

        folder: str
        stem: str

        def mount(self):
            self.doc = docs[(self.folder, self.stem)]
            self.c, self.targets = doc_setup(self, self.doc)

        def render(self):
            return doc_body(self.c, self.doc, self.targets)

    @app.page("/404.html")
    class NotFound(Page):
        """The page GitHub Pages shows for an address that does not exist."""

        def mount(self):
            base = urlparse(HOMEPAGE_URL).path
            self.c = ctx("", "404.html", rooted=base)
            self.title = self.c.t("nf_title") + " – Euterpes"
            self.description = self.c.t("nf_text")
            self.lang = "en"
            self.targets = language_targets(self.c, docs, None)
            self.head_start = head_start()
            self.head_end = head_end(self.c, [], None).replace(
                f'<script src="{self.c.to("assets/lang.js")}" defer></script>', ""
            )

        def render(self):
            c = self.c
            return [
                h("a", c.t("skip"), class_="skip", href="#main"),
                header(c, self.targets),
                h(
                    "main",
                    h(
                        "div",
                        h("h1", c.t("nf_title")),
                        h("p", c.t("nf_text"), class_="lead"),
                        h("p", h("a", c.t("nf_home"), href=c.home, class_="button primary")),
                        class_="wrap hero-inner",
                    ),
                    class_="hero",
                    id="main",
                ),
                footer(c, self.targets),
            ]

    return app
