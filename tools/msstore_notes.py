"""Fill a Microsoft Store submission's "What's new" with the release's summary.

The release workflow runs it between `msstore publish --noCommit` and `msstore submission
publish`, on the JSON `msstore submission get` prints:

    python tools/msstore_notes.py submission.json website/version.json v1.2.3 updated.json

Each Store listing gets the version.json summary in its language (en-us falls back to en, and a
language without one to English), followed by a link to the GitHub release. The Partner Center
sign-in test runs it too, with ``--check``: then it writes nothing and only says which listings
would get which language's summary.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Not from euterpes: run as a script, this file sees only the standard library.
RELEASES = "https://github.com/DutraIRS/Euterpes/releases/tag/"


def summary_for(language: str, summaries: dict[str, str]) -> str:
    """The summary for a Store language code such as en-us or pt-br."""
    by_code = {code.lower().replace("_", "-"): text for code, text in summaries.items()}
    language = language.lower()
    return by_code.get(language) or by_code.get(language.split("-")[0]) or by_code["en"]


def _key(mapping: dict, name: str, upper: bool | None = None) -> str:
    """The mapping's own spelling of a key: the CLI writes "Listings", the Store API "listings".

    A missing key takes the case of its neighbours, or ``upper``'s when it has none.
    """
    for key in mapping:
        if key.lower() == name.lower():
            return key
    if mapping:
        upper = any(key[:1].isupper() for key in mapping)
    return name[0].upper() + name[1:] if upper else name


def listings_of(submission: object) -> dict:
    """The submission's listings by language; a submission without any is an error."""
    if isinstance(submission, dict):
        listings = submission.get(_key(submission, "listings"))
        if isinstance(listings, dict) and listings:
            return listings
        names: object = sorted(submission)
    else:
        names = type(submission).__name__
    # Only key names, never values: the workflow's log is public.
    sys.exit(f"The submission has no listings; its keys: {names}")


def with_release_notes(submission: dict, summaries: dict[str, str], tag: str) -> dict:
    """The submission with every listing's release notes set."""
    upper = _key(submission, "listings")[0].isupper()
    for language, listing in listings_of(submission).items():
        notes = f"{summary_for(language, summaries)}\n\n{RELEASES}{tag}"
        base = listing.setdefault(_key(listing, "baseListing", upper), {})
        base[_key(base, "releaseNotes", upper)] = notes
    return submission


def main(argv: list[str]) -> None:
    """Write the updated submission, or with --check say which summary each listing gets."""
    if argv and argv[0] == "--check":
        submission_path, version_path = argv[1:]
        output_path = None
    else:
        submission_path, version_path, tag, output_path = argv
    submission = json.loads(Path(submission_path).read_text(encoding="utf-8-sig"))
    summaries = json.loads(Path(version_path).read_text(encoding="utf-8"))["summary"]
    if output_path is None:
        # Only language codes and lengths: the log is public.
        for language in sorted(listings_of(submission)):
            print(f"{language}: {len(summary_for(language, summaries))} characters")
        return
    updated = with_release_notes(submission, summaries, tag)
    Path(output_path).write_text(json.dumps(updated, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
