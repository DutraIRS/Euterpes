"""The website builds cleanly: no broken links, every language, the Rational Web credit."""

from __future__ import annotations

import json
import posixpath
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

import pytest

from euterpes import HOMEPAGE_URL, RELEASES_URL, SPONSOR_URL
from euterpes.adapters.updates import MAX_RESPONSE_BYTES, MAX_SUMMARY
from euterpes.i18n import LANGUAGES
from tools import build_site, store_version
from tools.website import LANGS, RATIONAL_WEB

ROOT = Path(__file__).resolve().parents[1]
BASE = urlparse(HOMEPAGE_URL).path
LINK_ATTRS = {("a", "href"), ("link", "href"), ("img", "src"), ("script", "src")}


class Page(HTMLParser):
    """The parts of a page the tests look at."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.ids: set[str] = set()
        self.title = ""
        self.attrs: list[tuple[str, dict[str, str | None]]] = []
        self.inline_script = False
        self.text: list[str] = []
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        self.attrs.append((tag, data))
        if data.get("id"):
            self.ids.add(data["id"])
        if tag == "title":
            self._in_title = True
        if tag == "script" and not data.get("src"):
            self.inline_script = True
        for name, value in attrs:
            if (tag, name) in LINK_ATTRS and value:
                self.links.append((tag, value))

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        self.text.append(data)


@pytest.fixture(scope="module")
def site(tmp_path_factory) -> Path:
    """The site built into a temporary folder, beside the hand-made assets."""
    out = tmp_path_factory.mktemp("site")
    shutil.copytree(ROOT / "website" / "assets", out / "assets")
    build_site.build(out)
    return out


def parse(path: Path) -> Page:
    """Parse one built page."""
    page = Page()
    page.feed(path.read_text(encoding="utf-8"))
    return page


def pages(site: Path) -> list[Path]:
    """Every built HTML page."""
    return sorted(site.rglob("*.html"))


def resolve(site: Path, page: Path, href: str) -> Path | None:
    """The file a link points to inside the site, or None for outside links."""
    url = urlparse(href)
    if url.scheme or url.netloc:
        return None
    path = url.path
    if path.startswith("/"):  # the 404 page uses addresses from the site's root
        if not path.startswith(BASE):
            return None
        target = site / path[len(BASE) :]
    elif not path:
        return page
    else:
        target = (page.parent / path).resolve()
    return target / "index.html" if target.is_dir() or path.endswith("/") else target


def test_every_language_has_a_landing_page_and_docs(site):
    assert (site / "index.html").is_file()
    for folder in LANGS:
        assert (site / folder / "index.html").is_file(), folder
        assert (site / folder / "docs" / "index.html").is_file(), folder
    assert (site / "docs" / "index.html").is_file()
    assert (site / "404.html").is_file()


def test_no_broken_links_or_missing_assets(site):
    problems = []
    for page in pages(site):
        for tag, href in parse(page).links:
            target = resolve(site, page, href)
            if target is None:
                continue
            if not target.is_file():
                problems.append(f"{page.relative_to(site)}: <{tag}> {href}")
                continue
            fragment = unquote(urlparse(href).fragment)
            if fragment and target.suffix == ".html" and fragment not in parse(target).ids:
                problems.append(f"{page.relative_to(site)}: {href} has no such anchor")
    assert not problems, "\n".join(problems)


def test_assets_are_shared_not_copied_per_language(site):
    for folder in LANGS:
        assert not (site / folder / "assets").exists()
        assert not (site / folder / "style.css").exists()
    assert (site / "style.css").is_file()
    assert (site / "site.js").is_file()
    assert (site / "assets" / "lyre.svg").is_file()


def test_every_page_has_the_rational_web_credit(site):
    for page in pages(site):
        text = page.read_text(encoding="utf-8")
        assert "Proudly developed with" in text, page
        assert f'<a href="{RATIONAL_WEB}">RationalWeb</a>' in text, page


def test_csp_forbids_inline_script_and_style(site):
    for page in pages(site):
        parsed = parse(page)
        text = page.read_text(encoding="utf-8")
        assert "script-src 'self'" in text and "style-src 'self'" in text, page
        assert "unsafe-inline" not in text, page
        assert not parsed.inline_script, page
        assert "<style" not in text, page
        for tag, attrs in parsed.attrs:
            assert "style" not in attrs, (page, tag)
            assert not any(name.startswith("on") for name in attrs), (page, tag)


def test_titles_languages_and_skip_links(site):
    for page in pages(site):
        parsed = parse(page)
        assert parsed.title.strip(), page
        html_tag = next(attrs for tag, attrs in parsed.attrs if tag == "html")
        assert html_tag.get("lang"), page
        skip = [a for t, a in parsed.attrs if t == "a" and a.get("class") == "skip"]
        assert skip and skip[0]["href"].lstrip("#") in parsed.ids, page
    portuguese = parse(site / "pt-br" / "index.html")
    assert next(a for t, a in portuguese.attrs if t == "html").get("lang") == "pt-BR"
    arabic = parse(site / "ar" / "index.html")
    arabic_html = next(a for t, a in arabic.attrs if t == "html")
    assert arabic_html.get("lang") == "ar"
    assert arabic_html.get("dir") == "rtl"


def test_images_have_alt_text_and_landing_has_buttons(site):
    for page in pages(site):
        for tag, attrs in parse(page).attrs:
            if tag == "img":
                assert "alt" in attrs, (page, attrs.get("src"))
    for folder in ("", *LANGS):
        text = (site / folder / "index.html").read_text(encoding="utf-8")
        assert RELEASES_URL in text and SPONSOR_URL in text, folder
        assert "lyre.svg" in text and "write-dark.png" in text, folder
        for name in ("write", "practice", "tuner", "composition"):
            assert f"{name}-light.png" in text, (folder, name)


def test_the_update_file_says_what_is_new_in_every_language():
    data = json.loads((ROOT / "tools" / "release_summary.json").read_text(encoding="utf-8"))
    assert set(data["summary"]) == set(LANGUAGES)
    for code, sentence in data["summary"].items():  # one line the app will show as it is
        assert sentence == " ".join(sentence.split()) and sentence.isprintable(), code
        assert 0 < len(sentence) <= MAX_SUMMARY, code
    whole = json.dumps({"name": "Euterpes", "version": data["version"], **data}, indent=2)
    assert len(whole.encode("utf-8")) < MAX_RESPONSE_BYTES
    assert build_site.release_summary(data["version"]) == data["summary"]
    assert build_site.release_summary("0.0.1") == {}  # written ahead of the version bump
    with pytest.raises(SystemExit, match="what is new"):
        build_site.release_summary("999.0.0")  # left behind by one


def test_the_update_file_tells_windows_the_stores_version_only_when_asked(
    site, monkeypatch, capsys
):
    answers = iter(["1.2.0", None])  # the Microsoft Store's, as tools/store_version.py reads it
    asked = []

    def offered_version():
        asked.append(True)
        return next(answers)

    monkeypatch.setattr(store_version, "offered_version", offered_version)
    built = json.loads((site / "version.json").read_text(encoding="utf-8"))
    capsys.readouterr()
    assert "windows" not in built and json.loads(build_site.version_file()) == built
    assert not asked  # a build asks the Store only when told to
    assert json.loads(build_site.version_file(store=True)) == built | {"windows": "1.2.0"}
    assert capsys.readouterr().out == ""
    assert json.loads(build_site.version_file(store=True)) == built  # the Store did not answer
    assert capsys.readouterr().out.startswith("::warning::")  # shown on the workflow's run
    assert len(asked) == 2


def test_language_alternates_and_sitemap(site):
    landing = (site / "index.html").read_text(encoding="utf-8")
    assert landing.count('rel="alternate"') == len(LANGS) + 2  # every language and x-default
    assert 'hreflang="pt-BR"' in landing and 'hreflang="x-default"' in landing
    sitemap = (site / "sitemap.xml").read_text(encoding="utf-8")
    assert HOMEPAGE_URL in sitemap and f"{HOMEPAGE_URL}pt-br/" in sitemap
    assert "404" not in sitemap
    assert not re.search(r"<loc>(?!https://)", sitemap)
    assert posixpath.basename(HOMEPAGE_URL.rstrip("/"))  # served under a project path
