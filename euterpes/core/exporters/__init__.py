"""Writing a score out in other formats: MusicXML.

The text of a score stays LilyPond; an exporter only reads the score model and produces the
other format. Each exporter is a pure function from a :class:`~euterpes.core.model.Score`.
"""

from euterpes.core.exporters.musicxml import write_musicxml

__all__ = ["write_musicxml"]
