"""Collect the interface text and check the translation catalogues.

    python tools/i18n.py extract   write euterpes/resources/locales/messages.json
    python tools/i18n.py check     report missing, stale and broken translations
    python tools/i18n.py rename OLD NEW   keep the translations of reworded English text
    python tools/i18n.py merge FILE       extract, then add the translations of a JSON file
                                          ({"text": {"de": "…"}}) and drop the stale ones

``messages.json`` lists every string passed to ``_()``, ``N_()`` and ``n_()``, with its plural
form and where it is used. It is what translators work from. Each ``<code>.json`` catalogue maps
the English text to its translation, or to a list of plural forms for ``n_()`` strings.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from euterpes.i18n import placeholders, samples  # noqa: E402 - needs the path set above

PACKAGE = ROOT / "euterpes"
LOCALES = PACKAGE / "resources" / "locales"
TEMPLATE = LOCALES / "messages.json"
PLURAL_FORMS: dict[str, int] = {"ar": 6, "ja": 1, "ko": 1, "ru": 3, "zh_CN": 1}
"""Languages whose number of plural forms is not two."""


def extract(package: Path = PACKAGE) -> dict[str, dict]:
    """Every interface string of the package: text to its plural and the places it is used."""
    messages: dict[str, dict] = {}
    for path in sorted(package.rglob("*.py")):
        where = path.relative_to(package.parent).as_posix()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            found = _marked_text(node)
            if found is None:
                continue
            text, plural = found
            entry = messages.setdefault(text, {"plural": None, "where": []})
            entry["plural"] = plural or entry["plural"]
            entry["where"].append(f"{where}:{node.lineno}")
    return dict(sorted(messages.items(), key=lambda item: item[0].casefold()))


def _marked_text(node: ast.AST) -> tuple[str, str | None] | None:
    """The text and plural of a ``_()``, ``N_()`` or ``n_()`` call with literal arguments."""
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
        return None
    literal = [
        arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else None
        for arg in node.args
    ]
    name = node.func.id
    if name in ("_", "N_") and literal and literal[0]:
        return literal[0], None
    if name in ("n_", "NP_") and len(literal) >= 2 and literal[0] and literal[1]:
        return literal[0], literal[1]
    return None


def problems(language: str, catalogue: dict, messages: dict[str, dict]) -> dict[str, list[str]]:
    """The missing, stale and broken entries of one catalogue."""
    found: dict[str, list[str]] = {"missing": [], "stale": [], "broken": []}
    for key, value in catalogue.items():
        if key not in messages:
            found["stale"].append(key)
        else:
            found["broken"].extend(_broken(language, key, value, messages[key]["plural"]))
    found["missing"] = [key for key in messages if key not in catalogue]
    return found


def _broken(language: str, key: str, value: object, plural: str | None) -> list[str]:
    """What is wrong with one translation, as messages. Empty when it is sound."""
    forms = value if isinstance(value, list) else [value]
    wanted = PLURAL_FORMS.get(language, 2) if plural else None
    if (wanted is None) == isinstance(value, list) or (wanted and len(forms) != wanted):
        return [f"{key!r}: expected {wanted or 'a single'} form(s)"]
    values = samples(key, plural or "")
    return [issue for form in forms if (issue := _form_issue(key, form, values))]


def _form_issue(key: str, form: object, values: dict[str, int | str]) -> str | None:
    """What is wrong with one form of a translation, or None."""
    if not isinstance(form, str) or not form.strip():
        return f"{key!r}: empty translation"
    if not placeholders(form) <= values.keys():
        return f"{key!r}: unknown placeholder in {form!r}"
    try:
        form.format(**values)
    except (IndexError, KeyError, ValueError) as error:
        return f"{key!r}: {error}"
    return None


def catalogues() -> dict[str, dict]:
    """Every catalogue on disk, by language code."""
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(LOCALES.glob("*.json"))
        if path.name != TEMPLATE.name
    }


def write_template() -> int:
    """Write ``messages.json`` and return how many strings it lists."""
    messages = extract()
    LOCALES.mkdir(parents=True, exist_ok=True)
    text = json.dumps(messages, ensure_ascii=False, indent=1) + "\n"
    TEMPLATE.write_text(text, encoding="utf-8", newline="\n")
    return len(messages)


def check() -> int:
    """Print the state of every catalogue. Returns 1 when any has a problem."""
    messages = extract()
    status = 0
    for language, catalogue in catalogues().items():
        found = problems(language, catalogue, messages)
        translated = len(catalogue) - len(found["stale"])
        counts = ", ".join(f"{len(found[kind])} {kind}" for kind in ("missing", "stale", "broken"))
        print(f"{language}: {translated}/{len(messages)} translated, {counts}")
        for issue in found["broken"][:10]:
            print("   broken:", issue)
        status |= int(any(found.values()))
    return status


def rename(old: str, new: str) -> int:
    """Carry every catalogue's translation of ``old`` over to ``new``, the same meaning reworded.

    For an English change that leaves the translations right. Returns how many catalogues
    changed; a catalogue kept in alphabetical order stays so.
    """
    changed = 0
    for language, catalogue in catalogues().items():
        if old not in catalogue or new in catalogue:
            continue
        keys = list(catalogue)
        ordered = keys == sorted(keys, key=str.casefold)
        renamed = {new if key == old else key: value for key, value in catalogue.items()}
        if ordered:
            renamed = dict(sorted(renamed.items(), key=lambda item: item[0].casefold()))
        text = json.dumps(renamed, ensure_ascii=False, indent=2) + "\n"
        (LOCALES / f"{language}.json").write_text(text, encoding="utf-8", newline="\n")
        changed += 1
    return changed


def merge(added: dict[str, dict[str, str | list[str]]]) -> list[str]:
    """Put translations into the catalogues, and take out those of text no longer used.

    ``added`` maps an English text to its translation by language code. New ones go to the end
    of a catalogue. Returns what is still wrong, one line a problem.
    """
    messages = extract()
    left = []
    for language, catalogue in catalogues().items():
        mine = {text: by[language] for text, by in added.items() if language in by}
        merged = {text: value for text, value in (catalogue | mine).items() if text in messages}
        if merged != catalogue:
            text = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
            (LOCALES / f"{language}.json").write_text(text, encoding="utf-8", newline="\n")
        for kind, found in problems(language, merged, messages).items():
            left.extend(f"{language}: {kind}: {issue}" for issue in found)
    return left + [f"not in the interface: {text}" for text in added if text not in messages]


def main(argv: list[str]) -> int:
    """Run ``extract``, ``merge FILE``, ``rename OLD NEW`` or ``check`` (the default)."""
    if argv[1:2] == ["merge"] and len(argv) == 3:
        print(f"{write_template()} strings written to {TEMPLATE.relative_to(ROOT)}")
        left = merge(json.loads(Path(argv[2]).read_text(encoding="utf-8")))
        print("\n".join(left) or "every catalogue is complete")
        return int(bool(left))
    if argv[1:2] == ["extract"]:
        print(f"{write_template()} strings written to {TEMPLATE.relative_to(ROOT)}")
        return 0
    if argv[1:2] == ["rename"] and len(argv) == 4:
        print(f"{rename(argv[2], argv[3])} catalogues changed")
        return 0
    return check()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
