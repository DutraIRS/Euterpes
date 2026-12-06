"""What a page of Options is made of: one record for each option, group and caption.

An :class:`Option` says once which setting it keeps, what it is called and how it is shown;
building its widget, loading the setting and keeping what is chosen all follow from that.
Every record places itself in a :class:`Column`. The dialog is handed to what needs it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, override

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLayout,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.i18n import _
from euterpes.ui import names

A4 = "A4"
"""The note a caption's ``{note}`` names: the tuner's reference, shown as Options names notes."""

Then = Callable[[Any, Any], None]
"""What to do, given the dialog and the new value, once a choice has been kept."""


def _unit(suffix: str) -> str:
    """A spin box's unit in the interface's language, with the space before it kept."""
    unit = suffix.lstrip()
    return suffix[: len(suffix) - len(unit)] + _(unit) if unit else suffix


class Column:
    """A column being filled. Rows that follow one another share one form."""

    def __init__(self, layout: QVBoxLayout) -> None:
        self.layout = layout
        self.form: QFormLayout | None = None

    def add(self, widget: QWidget) -> None:
        """Put a widget across the column."""
        self.form = None
        self.layout.addWidget(widget)

    def add_layout(self, layout: QLayout) -> None:
        """Put a layout across the column."""
        self.form = None
        self.layout.addLayout(layout)

    def row(self, label: str | QWidget, field: QWidget | QLayout) -> None:
        """Put a captioned field in the form that is being filled."""
        if self.form is None:
            self.form = QFormLayout()
            self.layout.addLayout(self.form)
        self.form.addRow(label, field)


@dataclass(frozen=True, kw_only=True)
class Option:
    """One preference.

    Attributes:
        name: The attribute of the dialog that holds its widget.
        key: The setting it keeps.
        label: What it is called, marked for translation.
        tip: Its tooltip, marked for translation.
        then: What follows when it changes.
    """

    name: str
    key: str
    label: str
    tip: str = ""
    then: Then | None = None

    def make(self, dialog: Any) -> QWidget:
        """The widget, showing the setting and keeping what is chosen in it."""
        raise NotImplementedError

    def build(self, dialog: Any) -> QWidget:
        """Make the widget, tip it, and hang it on the dialog under its name."""
        widget = self.make(dialog)
        if self.tip:
            widget.setToolTip(_(self.tip))
        setattr(dialog, self.name, widget)
        return widget

    def keep(self, dialog: Any, value: Any) -> None:
        """Keep a value in the settings and do what follows."""
        settings.put(self.key, value)
        if self.then is not None:
            self.then(dialog, value)

    def place(self, dialog: Any, column: Column) -> None:
        """Add the option as a captioned row.

        A caption that names a note (``{note}``, the tuner's A4) names it as Options chooses, and
        again whenever that choice changes.
        """
        caption = _(self.label)
        if "{note}" not in caption:
            column.row(caption, self.build(dialog))
            return
        label = QLabel(caption.format(note=names.display(A4)))
        dialog.name_caption(label, caption)
        column.row(label, self.build(dialog))


@dataclass(frozen=True, kw_only=True)
class Switch(Option):
    """An on-or-off preference: a check box that carries its own words.

    Attributes:
        in_form: Whether it stands among the fields of a form, under their column.
    """

    in_form: bool = False

    @override
    def make(self, dialog: Any) -> QCheckBox:
        box = QCheckBox(_(self.label))
        box.setChecked(bool(settings.get(self.key)))
        box.toggled.connect(lambda on: self.keep(dialog, on))
        return box

    @override
    def place(self, dialog: Any, column: Column) -> None:
        if self.in_form:
            column.row("", self.build(dialog))
        else:
            column.add(self.build(dialog))


@dataclass(frozen=True, kw_only=True)
class Choice(Option):
    """One of a few values, from a list.

    Attributes:
        choices: Gives each value with the words shown for it.
    """

    choices: Callable[[], Sequence[tuple[str, str]]]

    @override
    def make(self, dialog: Any) -> QComboBox:
        box = QComboBox()
        for value, words in self.choices():
            box.addItem(words, value)
        box.setCurrentIndex(max(box.findData(settings.get(self.key)), 0))
        box.currentIndexChanged.connect(lambda: self.keep(dialog, str(box.currentData())))
        return box


@dataclass(frozen=True, kw_only=True)
class Line(Option):
    """A line of text."""

    @override
    def make(self, dialog: Any) -> QLineEdit:
        box = QLineEdit(str(settings.get(self.key)))
        box.textChanged.connect(lambda text: self.keep(dialog, text))
        return box


@dataclass(frozen=True, kw_only=True)
class Whole(Option):
    """A whole number.

    Attributes:
        low: The least it can be.
        high: The most it can be.
        suffix: What is written after it.
        step: How much one press of an arrow changes it.
        lowest: Gives the words shown in place of the least value, for the dialog.
    """

    low: int
    high: int
    suffix: str = ""
    step: int = 1
    lowest: Callable[[Any], str] | None = None

    @override
    def make(self, dialog: Any) -> QSpinBox:
        box = QSpinBox()
        box.setRange(self.low, self.high)
        box.setSingleStep(self.step)
        box.setSuffix(_unit(self.suffix))
        if self.lowest is not None:
            box.setSpecialValueText(self.lowest(dialog))
        box.setValue(round(settings.get(self.key)))
        box.valueChanged.connect(lambda value: self.keep(dialog, value))
        return box


@dataclass(frozen=True, kw_only=True)
class Measure(Option):
    """A measure with one decimal.

    Attributes:
        low: The least it can be.
        high: The most it can be.
        step: How much one press of an arrow changes it.
        suffix: What is written after it.
    """

    low: float
    high: float
    step: float = 1.0
    suffix: str = ""

    @override
    def make(self, dialog: Any) -> QDoubleSpinBox:
        box = QDoubleSpinBox()
        box.setRange(self.low, self.high)
        box.setSingleStep(self.step)
        box.setDecimals(1)
        box.setSuffix(_unit(self.suffix))
        box.setValue(settings.get(self.key))
        box.valueChanged.connect(lambda value: self.keep(dialog, float(value)))
        return box


@dataclass(frozen=True)
class Caption:
    """A few words of explanation, small and wrapped.

    Attributes:
        text: Gives the words, translated.
    """

    text: Callable[[], str]

    def place(self, dialog: Any, column: Column) -> None:
        """Add the words."""
        label = QLabel(self.text())
        label.setWordWrap(True)
        label.setProperty("role", "caption")
        column.add(label)


@dataclass(frozen=True)
class Custom:
    """A part of a page that the dialog builds itself.

    Attributes:
        build: Given the dialog and the column, adds the part.
    """

    build: Callable[[Any, Column], None]

    def place(self, dialog: Any, column: Column) -> None:
        """Have the part built."""
        self.build(dialog, column)


@dataclass(frozen=True)
class Group:
    """A captioned box for the options of one subject.

    Attributes:
        title: The box's caption, marked for translation.
        rows: What is in it, top to bottom.
        form: The attribute of the dialog to keep its last form in, to hide rows of it.
        then: What follows once the box is filled.
    """

    title: str
    rows: tuple[Row, ...]
    form: str = ""
    then: Callable[[Any], None] | None = None

    def place(self, dialog: Any, column: Column) -> None:
        """Add the box and everything in it."""
        box = QGroupBox(_(self.title))
        inner = Column(QVBoxLayout(box))
        for row in self.rows:
            row.place(dialog, inner)
        if self.form:
            setattr(dialog, self.form, inner.form)
        column.add(box)
        if self.then is not None:
            self.then(dialog)


Row = Option | Caption | Custom | Group
"""Anything a page or a group can hold."""
