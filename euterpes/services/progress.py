"""Long-term practice statistics, kept on this computer and nowhere else.

Only counts are stored: how many notes of each kind were tried and how many went wrong, in all
and bar by bar, per piece. A piece is known by a hash of its notes, never by its name or where
its file is. The file holds a bounded number of pieces; the least recently practiced are
dropped. Nothing is sent anywhere, and :meth:`Progress.forget` deletes the file.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from pathlib import Path

from euterpes.core.files import write_safely
from euterpes.core.model import Score
from euterpes.core.practice import Stats, Suggestion, Verdict, analyse, piece_key, suggest

log = logging.getLogger(__name__)

FILE_NAME = "practice-progress.json"
MAX_PIECES = 200
"""The most pieces that keep a record; the oldest are dropped first."""

_VERSION = 1


class Progress:
    """The statistics of every piece practiced, in a JSON file inside ``folder``."""

    def __init__(self, folder: Path) -> None:
        self._path = folder / FILE_NAME
        self._overall = Stats()
        self._pieces: dict[str, Stats] = {}
        self._untouched = False
        """Whether the file holds what was not read, which must not be written over: a later
        version's, or one another program had hold of."""
        self._load()

    def record(self, score: Score, verdicts: Iterable[tuple[int, Verdict]]) -> None:
        """Add a finished run of ``score``: the verdict of each event it judged."""
        run = analyse(score, verdicts)
        if not run.runs:
            return
        key = piece_key(score)
        before = self._pieces.pop(key, Stats())
        self._pieces[key] = before.merge(run)  # re-inserted last: the newest
        while len(self._pieces) > MAX_PIECES:
            del self._pieces[next(iter(self._pieces))]
        self._overall = self._overall.merge(run.without_bars())
        self._save()

    def suggestions(self, score: Score | None, limit: int = 3) -> list[Suggestion]:
        """What to practice next: about this piece first, then about any piece.

        Advice about the same kind of note is given once, from the piece when it has any.
        """
        piece = self._pieces.get(piece_key(score)) if score is not None else None
        found = suggest(piece, score) if piece is not None else []
        seen = {item.message for item in found}
        found += [item for item in suggest(self._overall) if item.message not in seen]
        return found[:limit]

    def forget(self) -> None:
        """Delete everything that was kept."""
        self._overall, self._pieces, self._untouched = Stats(), {}, False
        try:
            self._path.unlink(missing_ok=True)
        except OSError as error:
            log.warning("could not delete the practice history: %s", error)

    def _load(self) -> None:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            if data["version"] != _VERSION:
                self._untouched = data["version"] > _VERSION
                return
            self._overall = Stats.from_mapping(data["overall"])
            pieces = {key: Stats.from_mapping(item) for key, item in data["pieces"].items()}
            self._pieces = dict(list(pieces.items())[-MAX_PIECES:])
        except FileNotFoundError:
            pass
        except OSError as error:
            log.warning("could not read the practice history: %s", error)
            self._untouched = True
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            log.warning("ignoring an unreadable practice history: %s", error)
            self._overall, self._pieces = Stats(), {}
            self._set_aside()

    def _set_aside(self) -> None:
        """Keep an unreadable history under another name, rather than write over it."""
        try:
            self._path.replace(self._path.with_suffix(".unreadable"))
        except OSError as error:
            log.warning("could not set the practice history aside: %s", error)

    def _save(self) -> None:
        if self._untouched:
            return
        data = {
            "version": _VERSION,
            "overall": self._overall.to_mapping(),
            "pieces": {key: stats.to_mapping() for key, stats in self._pieces.items()},
        }
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            write_safely(self._path, json.dumps(data))
        except OSError as error:
            log.warning("could not save the practice history: %s", error)
