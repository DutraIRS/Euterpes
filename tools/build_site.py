"""Build the website into website/ with Rational Web (see tools/website.py).

Run with:  .venv/Scripts/python tools/build_site.py [--store]

Exports the landing page and the documentation of every language, then writes the shared
files once at the site root: style.css, site.js, assets/lang.js, assets/lyre.svg, sitemap.xml,
robots.txt and version.json. Screenshots and icons already in website/assets are kept.
Documentation is rendered from docs/*.md (English) and docs/locales/<code>/*.md, with
markdown-it-py and raw HTML disabled, like the app.

--store asks the Microsoft Store which version of Euterpes it offers (tools/store_version.py)
and writes it into version.json as "windows", the version Windows copies' update notice tells
of; the Pages workflow passes it. Without --store, or when the Store does not answer,
version.json has no "windows", and the build makes no network request.
"""

from __future__ import annotations

import argparse
import asyncio
import html
import json
import posixpath
import re
import shutil
import sys
import tempfile
import unicodedata
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt
from rational.export import export_site

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from euterpes import APP_NAME, REPO_URL, __version__  # noqa: E402
from euterpes.adapters.updates import parse_version  # noqa: E402
from tools import store_version  # noqa: E402
from tools.website import (  # noqa: E402
    ENGLISH,
    LANGS,
    PAGES,
    Doc,
    absolute,
    doc_file,
    landing_dir,
    make_app,
)

DOCS = ROOT / "docs"
WEBSITE = ROOT / "website"
TOOLS = ROOT / "tools"
BLOB = f"{REPO_URL}/blob/main/"
OLD_FOLDERS = ("pt_BR", "zh_CN", "zh-cn", "ar", "de", "es", "fr", "it", "ja", "ko", "ru")
"""Language folders not built now (or of earlier builds), removed so no stale pages stay behind.
"""


def slugify(text: str) -> str:
    """GitHub-style heading anchors, so #links work on GitHub and on the site."""
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    form = "NFC" if any("\uac00" <= char <= "\ud7af" for char in text) else "NFKD"
    text = unicodedata.normalize(form, text).lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.strip().replace(" ", "-")


def renderer() -> MarkdownIt:
    """The Markdown renderer: CommonMark with tables and strikethrough, no raw HTML."""
    return MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])


def source_dir(folder: str) -> Path:
    """Where the Markdown pages of a language live."""
    return DOCS / "locales" / LANGS[folder][4] if folder else DOCS


def stems_in(folder: str) -> set[str]:
    """The documentation pages a language has."""
    directory = source_dir(folder)
    if not directory.is_dir():
        return set()
    return {p.stem for p in directory.glob("*.md")}


def first_heading(text: str, default: str) -> str:
    """The page's own title."""
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else default


class Linker:
    """Maps the links and images of a Markdown page to their place on the site."""

    def __init__(self, folder: str, pages: dict[str, set[str]], stem: str) -> None:
        """Link for a page of language *folder*; *pages* is the stems each folder has."""
        self.folder = folder
        self.pages = pages
        self.stem = stem
        self.up = "../../" if folder else "../"
        self._anchors = {}
        for translated in pages:
            if not translated:
                continue
            for stem in pages[translated]:
                self._anchors[(translated, stem)] = self._translated_anchors(translated, stem)

    def page(self, folder: str, stem: str) -> str:
        """The link to a documentation page of *folder* from a page of this language."""
        if folder == self.folder:
            return f"{stem}.html"
        return self.up + doc_file(folder, stem)

    def rewrite(self, href: str) -> str:
        """Rewrite one href or src; links to files outside the site go to GitHub."""
        path, _, fragment = href.partition("#")
        fragment = unquote(fragment)
        if path.endswith("playback.md") and "soundfont" in fragment.lower():
            path, fragment = path.removesuffix("playback.md") + "soundfonts.md", ""
        if not path:
            anchors = self._anchors.get((self.folder, self.stem), {})
            source = slugify(fragment)
            translated = anchors.get(source, source if source in anchors.values() else fragment)
            return f"#{translated}" if translated else href
        if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or path.startswith("/"):
            return href
        tail = f"#{fragment}" if fragment else ""
        base = f"docs/locales/{LANGS[self.folder][4]}" if self.folder else "docs"
        target = posixpath.normpath(posixpath.join(base, path))
        if target.endswith(".md"):
            stem = posixpath.splitext(posixpath.basename(target))[0]
            owner = {"docs": ""} | {f"docs/locales/{v[4]}": f for f, v in LANGS.items()}
            folder = owner.get(posixpath.dirname(target))
            if folder is not None and stem in self.pages.get(folder, ()):
                anchors = self._anchors.get((folder, stem), {})
                source = slugify(fragment)
                translated = anchors.get(source, source if source in anchors.values() else fragment)
                tail = f"#{translated}" if translated else ""
                return self.page(folder, stem) + tail
            if folder is not None and stem in self.pages[""]:  # not translated yet
                return self.page("", stem) + tail
        elif target.startswith("website/"):
            return self.up + target[len("website/") :] + tail
        return BLOB + target + tail

    @staticmethod
    def _translated_anchors(folder: str, stem: str) -> dict[str, str]:
        """English source anchors mapped to the same heading in one translation."""
        english = DOCS / f"{stem}.md"
        translated = source_dir(folder) / f"{stem}.md"
        if not english.is_file() or not translated.is_file():
            return {}
        return dict(
            zip(
                _headings(english.read_text(encoding="utf-8")),
                _headings(translated.read_text(encoding="utf-8")),
                strict=False,
            )
        )


def _headings(markdown: str) -> list[str]:
    """The slugs of headings in source order."""
    return [
        slugify(match.group(1).strip())
        for match in re.finditer(r"^#{1,6}\s+(.+)$", markdown, re.MULTILINE)
    ]


def postprocess(body: str, linker: Linker) -> str:
    """Heading anchors, site links, scrollable tables and lazy images."""
    used: dict[str, int] = {}

    def heading(m: re.Match) -> str:
        level, content = m.group(1), m.group(2)
        slug = slugify(content) or "section"
        n = used.get(slug, 0)
        used[slug] = n + 1
        return f'<h{level} id="{slug}{f"-{n}" if n else ""}">{content}</h{level}>'

    body = re.sub(r"<h([1-6])>(.*?)</h\1>", heading, body, flags=re.S)
    body = re.sub(
        r'(href|src)="([^"]*)"',
        lambda m: (
            f'{m.group(1)}="{html.escape(linker.rewrite(html.unescape(m.group(2))), quote=True)}"'
        ),
        body,
    )
    body = body.replace("<table>", '<div class="table-wrap"><table>')
    body = body.replace("</table>", "</table></div>")
    return body.replace("<img ", '<img loading="lazy" ')


def description(markdown: str) -> str:
    """The first paragraph, as plain text."""
    for block in markdown.split("\n\n"):
        block = block.strip()
        if block and not block.startswith(("#", "!", "|", "```", "-", "1.")):
            text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", " ".join(block.split()))
            return re.sub(r"[*_`]", "", text)[:180]
    return f"{APP_NAME} documentation"


def ordered(stems: set[str]) -> list[str]:
    """Sidebar order: the pages listed in PAGES, then any others alphabetically."""
    listed = [stem for stem, _label in PAGES if stem in stems]
    return listed + sorted(stems - set(listed))


def load_docs(md: MarkdownIt) -> dict[tuple[str, str], Doc]:
    """Every documentation page, keyed by (language folder, stem); English is folder ""."""
    english = stems_in("")
    pages = {"": english} | {f: stems_in(f) for f in LANGS if stems_in(f)}
    names = dict(PAGES)
    english_titles = {}
    for stem in english:
        text = (DOCS / f"{stem}.md").read_text(encoding="utf-8")
        english_titles[stem] = names.get(stem) or first_heading(text, stem)
    docs: dict[tuple[str, str], Doc] = {}
    for folder, have in pages.items():
        texts = {s: (source_dir(folder) / f"{s}.md").read_text(encoding="utf-8") for s in have}
        titles = {s: first_heading(texts[s], s) for s in have}
        labels = {s: (english_titles[s] if not folder else titles[s]) for s in have}
        menu = tuple(
            (stem, labels.get(stem, english_titles[stem]), stem not in have)
            for stem in ordered(english)
        )
        source = f"{BLOB}docs/{f'locales/{LANGS[folder][4]}/' if folder else ''}"
        for stem in have:
            linker = Linker(folder, pages, stem)
            docs[(folder, stem)] = Doc(
                folder=folder,
                stem=stem,
                title=titles[stem],
                label=labels[stem],
                description=description(texts[stem]),
                body=postprocess(md.render(texts[stem]), linker),
                source_url=f"{source}{stem}.md",
                menu=menu,
            )
    return docs


def check_strings() -> None:
    """Every language must translate exactly the English strings, save the narration block.

    The ``videos`` entry is narration data for ``tools/videos.py``, not site text:
    the scripts are the English source, so it is exempt from parity.
    """
    problems = []
    for _n, _h, _r, _p, code in LANGS.values():
        path = TOOLS / "site_locales" / f"{code}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data.pop("videos", None)
        missing, extra = set(ENGLISH) - set(data), set(data) - set(ENGLISH)
        if missing or extra:
            problems.append(f"{path.name}: missing {sorted(missing)}, unknown {sorted(extra)}")
    if problems:
        raise SystemExit("Site translations out of step:\n" + "\n".join(problems))


def release_summary(current: str = __version__) -> dict[str, str]:
    """What is new in this version, a sentence by language, for the update notice.

    tools/release_summary.json says which version it is about. One written ahead of a version
    bump is left out; one left behind by a bump stops the build, so that none goes out stale.
    """
    data = json.loads((TOOLS / "release_summary.json").read_text(encoding="utf-8"))
    about, now = parse_version(data["version"]), parse_version(current)
    assert about is not None and now is not None
    if about < now:
        raise SystemExit(
            f"tools/release_summary.json is about {data['version']}: "
            f"say there, in every language, what is new in {current}."
        )
    return data["summary"] if about == now else {}


def version_file(store: bool = False) -> str:
    """version.json, which the program's update notice reads (euterpes/adapters/updates.py).

    The newest version and what is new in it; with *store*, also "windows": the version the
    Microsoft Store offers, which Windows copies tell of, left out (with a warning for the
    workflow's run) when the Store does not answer.
    """
    version: dict[str, object] = {"name": APP_NAME, "version": __version__}
    if summary := release_summary():
        version["summary"] = summary
    if store:
        if offered := store_version.offered_version():
            version["windows"] = offered
        else:  # an annotation on the workflow's run, which it does not fail
            print(
                "::warning::The Microsoft Store offers no version of Euterpes: version.json has"
                ' no "windows", so Windows copies show no update notice.'
            )
    return json.dumps(version, indent=2, ensure_ascii=False) + "\n"


def clean() -> None:
    """Remove what an earlier build wrote, keeping hand-made assets (screenshots, icons)."""
    for name in (*LANGS, *OLD_FOLDERS, "docs"):
        shutil.rmtree(WEBSITE / name, ignore_errors=True)
    for name in ("index.html", "404.html", "style.css", "site.js", "sitemap.xml", "robots.txt"):
        (WEBSITE / name).unlink(missing_ok=True)
    (WEBSITE / "assets" / "score-preview.png").unlink(missing_ok=True)


def write(path: Path, text: str) -> Path:
    """Write a text file with Unix newlines."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def lang_script(docs: dict[tuple[str, str], Doc]) -> str:
    """assets/lang.js: the browser-language redirect, configured for these pages."""
    config = {
        "prefixes": {"": ["en"], **{f: v[3] for f, v in LANGS.items()}},
        "docs": {
            folder: sorted(s for (f, s) in docs if f == folder)
            for folder in sorted({f for f, _ in docs})
        },
    }
    template = (TOOLS / "site_lang.js").read_text(encoding="utf-8")
    return template.replace("/*CONFIG*/ null", json.dumps(config, ensure_ascii=False))


def sitemap(files: list[str]) -> str:
    """sitemap.xml for the pages (their public addresses)."""
    urls = []
    for file in files:
        if file == "404.html":
            continue
        loc = file[: -len("index.html")] if file.endswith("/index.html") else file
        loc = "" if file == "index.html" else loc
        urls.append(f"  <url><loc>{html.escape(absolute(loc))}</loc></url>")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )


def build(out: Path = WEBSITE, store: bool = False) -> list[Path]:
    """Export every page with Rational Web and write the shared files; return what was written.

    With *store*, version.json tells the version the Microsoft Store offers (version_file).
    """
    check_strings()
    docs = load_docs(renderer())
    app = make_app(docs)
    written: list[Path] = []
    pages: list[str] = []
    with tempfile.TemporaryDirectory(prefix="euterpes-site-") as tmp:
        report = asyncio.run(export_site(app, tmp, not_found=False))
        if report.skipped:
            raise SystemExit(f"Pages not exported: {report.skipped}")
        if out == WEBSITE:
            clean()
        for page in sorted(Path(tmp).rglob("*.html")):
            relative = page.relative_to(tmp)
            written.append(write(out / relative, page.read_text(encoding="utf-8")))
            pages.append(relative.as_posix())
    written.append(write(out / "style.css", (TOOLS / "site.css").read_text(encoding="utf-8")))
    written.append(write(out / "site.js", (TOOLS / "site.js").read_text(encoding="utf-8")))
    written.append(write(out / "assets" / "lang.js", lang_script(docs)))
    lyre = out / "assets" / "lyre.svg"
    lyre.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TOOLS / "lyre.svg", lyre)
    written.append(lyre)
    written.append(write(out / "sitemap.xml", sitemap(pages)))
    robots = f"User-agent: *\nAllow: /\n\nSitemap: {absolute('sitemap.xml')}\n"
    written.append(write(out / "robots.txt", robots))
    written.append(write(out / "version.json", version_file(store)))
    written.append(write(out / ".nojekyll", ""))
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the website into website/.")
    parser.add_argument(
        "--store",
        action="store_true",
        help='ask the Microsoft Store which version it offers, for version.json\'s "windows"',
    )
    files = build(store=parser.parse_args().store)
    print(f"Wrote {len(files)} files under {WEBSITE}")
    for folder in ("", *LANGS):
        print(f"  {folder or 'en'}: {landing_dir(folder)}")
