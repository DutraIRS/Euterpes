"""Render Markdown documentation and export the Rational Web app to website/."""

from __future__ import annotations

import asyncio
import json
import re
import tempfile
from pathlib import Path

from markdown_it import MarkdownIt
from rational.export import export_site

from euterpes import APP_NAME, __version__
from tools.website import PAGES, Doc, make_app

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
WEBSITE = ROOT / "website"
LANGUAGES = {
    "ar": "العربية",
    "de": "Deutsch",
    "es": "Español",
    "fr": "Français",
    "it": "Italiano",
    "ja": "日本語",
    "ko": "한국어",
    "pt_BR": "Português (Brasil)",
    "ru": "Русский",
    "zh_CN": "简体中文",
}


def render_docs(locale: str = "") -> dict[str, Doc]:
    """Read and render one complete documentation set."""
    markdown = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
    pages: dict[str, Doc] = {}
    for stem, _label in PAGES:
        source = DOCS / "locales" / locale / f"{stem}.md" if locale else DOCS / f"{stem}.md"
        text = source.read_text(encoding="utf-8")
        match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        title = match.group(1).strip() if match else stem.replace("-", " ").title()
        body = markdown.render(text)
        body = re.sub(r'href="(?!https?://)([^\"]+)\.md(#.*?)?"', r'href="\1.html\2"', body)
        pages[stem] = Doc(stem, title, body)
    return pages


def _complete_locales() -> dict[str, str]:
    """Return locales with complete documentation and website translations."""
    expected_docs = {stem for stem, _label in PAGES}
    expected_strings = set(
        json.loads((ROOT / "tools" / "site_strings.json").read_text(encoding="utf-8"))
    )
    complete: dict[str, str] = {}
    for code, label in LANGUAGES.items():
        doc_dir = DOCS / "locales" / code
        actual_docs = {path.stem for path in doc_dir.glob("*.md")}
        if not actual_docs >= expected_docs:
            continue
        translation_path = ROOT / "tools" / "site_locales" / f"{code}.json"
        try:
            translated_strings = set(json.loads(translation_path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
        if translated_strings == expected_strings:
            complete[code] = label
    return complete


def _export(app, target: Path) -> list[Path]:
    """Export one static app into a target directory."""
    report = asyncio.run(export_site(app, target, not_found=False))
    if report.skipped:
        raise RuntimeError(f"Rational Web skipped routes: {report.skipped}")
    return sorted(Path(target).rglob("*.html"))


def _copy_assets(base: Path) -> list[Path]:
    """Copy shared CSS, JavaScript and image assets into one site root."""
    written: list[Path] = []
    for source, relative in (
        (ROOT / "tools" / "site.css", Path("style.css")),
        (ROOT / "tools" / "site.js", Path("site.js")),
        (ROOT / "tools" / "lyre.svg", Path("assets") / "lyre.svg"),
        (ROOT / "tools" / "score-preview.png", Path("assets") / "score-preview.png"),
    ):
        target = base / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
        written.append(target)
    return written


def build() -> list[Path]:
    """Export English and every complete translated documentation set."""
    written: list[Path] = []
    locales = _complete_locales()
    with tempfile.TemporaryDirectory(prefix="euterpes-site-") as temp:
        temp_root = Path(temp)
        targets = [("", "English", render_docs())]
        for code, label in locales.items():
            targets.append((code, label, render_docs(code)))
        for code, _label, docs in targets:
            output_root = temp_root / code if code else temp_root / "en"
            locale_links = []
            home_locale_links = []
            for other_code, other_label, _other_docs in targets:
                rel = "../../" if code else "../"
                href = f"{rel}{other_code}/docs/" if other_code else f"{rel}docs/"
                locale_links.append((other_label, href))
                home_rel = "../" if code else "./"
                home_href = f"{home_rel}{other_code}/docs/" if other_code else f"{home_rel}docs/"
                home_locale_links.append((other_label, home_href))
            app = make_app(docs, locale_links, home_locale_links, locale=code)
            pages = _export(app, output_root)
            destination = WEBSITE / code if code else WEBSITE
            for page in pages:
                relative = page.relative_to(output_root)
                target = destination / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                html = page.read_text(encoding="utf-8")
                lang = code.replace("_", "-") or "en"
                direction = ' dir="rtl"' if code == "ar" else ""
                html = html.replace('<html lang="en">', f'<html lang="{lang}"{direction}>', 1)
                target.write_text(html, encoding="utf-8", newline="\n")
                written.append(target)
            written.extend(_copy_assets(destination))
    version_file = WEBSITE / "version.json"
    version_file.write_text(
        json.dumps({"name": APP_NAME, "version": __version__}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    written.append(version_file)
    nojekyll = WEBSITE / ".nojekyll"
    nojekyll.write_text("", encoding="utf-8")
    written.append(nojekyll)
    return written


if __name__ == "__main__":
    outputs = build()
    print(f"Wrote {len(outputs)} files under {WEBSITE}")
    print(f"Complete locales: {', '.join(_complete_locales()) or 'none'}")
