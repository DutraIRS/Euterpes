"""Reading a file someone else wrote, which may be damaged or built to do harm.

An entity declared in a file's own DTD is expanded wherever it is used, and one built of others
can turn a few megabytes into gigabytes in memory before any size check sees them. No score
needs one, so a file that declares any is refused before it is parsed.

A few characters can also ask for hundreds of millions of bars, each of which takes memory, so
music longer than any real piece is refused before its bars are made.
"""

from __future__ import annotations

import codecs
import re
from collections.abc import Sequence
from fractions import Fraction
from math import ceil
from xml.etree import ElementTree

from euterpes.core.model import TimeChange
from euterpes.core.text import N_, MarkedError

MOST_BARS = 20_000
"""The most bars, and the most whole notes, that music read from a file may last."""

_DECLARED = re.compile(rb"""^<\?xml[^>]*?encoding\s*=\s*["']([A-Za-z0-9._-]+)["']""")
_ENTITY = "<!ENTITY"


def too_long(times: Sequence[TimeChange], length: Fraction) -> bool:
    """Whether music of ``length`` whole notes under these metres is more than is read."""
    if length > MOST_BARS:
        return True
    ends = [change.position for change in times[1:]] + [length]
    bars = 0
    for change, end in zip(times, ends, strict=True):
        stretch: Fraction = max(min(end, length) - change.position, Fraction(0))
        bars += ceil(stretch / change.time.bar_length)
    return bars > MOST_BARS


def parse_xml(data: bytes, error: type[MarkedError]) -> ElementTree.Element:
    """The root element of an XML file, refused if it declares entities.

    Raises:
        MarkedError: Of the kind ``error``, if the file declares an entity or is not
            well-formed XML.
    """
    if _ENTITY in _as_text(data):
        raise error(N_("the file declares XML entities, which are never read"))
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError as found:
        raise error(N_("not well-formed XML: {error}"), error=str(found)) from found


def _as_text(data: bytes) -> str:
    """The file read as the XML parser reads it: by its byte order mark, else as it declares.

    Bytes that do not fit the encoding are replaced: the parser reports those itself.
    """
    for mark, encoding in (
        (codecs.BOM_UTF32_LE, "utf-32-le"),
        (codecs.BOM_UTF32_BE, "utf-32-be"),
        (codecs.BOM_UTF8, "utf-8"),
        (codecs.BOM_UTF16_LE, "utf-16-le"),
        (codecs.BOM_UTF16_BE, "utf-16-be"),
    ):
        if data.startswith(mark):
            return data[len(mark) :].decode(encoding, errors="replace")
    if data.startswith(b"<\x00"):
        return data.decode("utf-16-le", errors="replace")
    if data.startswith(b"\x00<"):
        return data.decode("utf-16-be", errors="replace")
    declared = _DECLARED.match(data[:200].lstrip())
    encoding = declared.group(1).decode("ascii") if declared else "utf-8"
    try:
        return data.decode(encoding, errors="replace")
    except LookupError:
        return data.decode("utf-8", errors="replace")  # the parser refuses the encoding itself
