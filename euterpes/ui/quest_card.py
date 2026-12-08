"""The adventure's widgets: a card that teaches, and a spotlight on the control to use.

In the manner of ZettelApp's adventure. The card is a child of the main window that never takes
focus or blocks anything: it sits in a lower corner above the bottom bar, moving to the other
corner when it would cover the control it points at. An illustration fills its top; without the
picture, a soft banner with the chapter's symbol takes its place. The spotlight is an overlay
the mouse passes through, drawing a gently pulsing outline around that control, then a still one.
"""

from __future__ import annotations

import html
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QElapsedTimer, QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
    QRegion,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.paths import resource_path
from euterpes.ui import theme

CARD_WIDTH = 384
HERO_HEIGHT = 128
"""Illustrations are 3:1 (1200 by 400 pixels)."""
MARGIN = 16
RADIUS = 8.0

Target = QWidget | tuple[QWidget, QRect]
"""What a chapter points at: a widget, or a widget and a rectangle inside it."""


def target_rect(window: QWidget, target: Target | None) -> QRect | None:
    """The target's rectangle in the window's coordinates, or None when it cannot be seen."""
    if target is None:
        return None
    widget, rect = target if isinstance(target, tuple) else (target, target.rect())
    try:
        if not widget.isVisible() or widget.window() is not window.window():
            return None
        top_left = widget.mapTo(window, rect.topLeft())
    except RuntimeError:  # the widget was deleted
        return None
    found = QRect(top_left, rect.size()).intersected(window.rect())
    return found if found.width() > 2 and found.height() > 2 else None


def quest_pixmap(name: str) -> QPixmap | None:
    """A bundled illustration, or None when the file is missing or unreadable."""
    path = resource_path("quest", name)
    if not path.is_file():
        return None
    pixmap = QPixmap(str(path))
    return None if pixmap.isNull() else pixmap


class Illustration(QWidget):
    """The card's picture; a tinted banner with the chapter's symbol when there is none."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(HERO_HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.pixmap: QPixmap | None = None
        self.glyph = "♪"

    def set_image(self, name: str, glyph: str) -> None:
        """Show a bundled picture, or the symbol when the picture is missing."""
        self.pixmap = quest_pixmap(name)
        self.glyph = glyph
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Fill the top of the card, rounded at its top corners."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(self.rect())
        clip = QPainterPath()
        clip.moveTo(rect.left(), rect.bottom())
        clip.lineTo(rect.left(), rect.top() + RADIUS - 1)
        clip.quadTo(rect.left(), rect.top(), rect.left() + RADIUS - 1, rect.top())
        clip.lineTo(rect.right() - RADIUS + 1, rect.top())
        clip.quadTo(rect.right(), rect.top(), rect.right(), rect.top() + RADIUS - 1)
        clip.lineTo(rect.right(), rect.bottom())
        clip.closeSubpath()
        painter.setClipPath(clip)
        if self.pixmap is not None:
            source = QRectF(self.pixmap.rect())
            scale = max(rect.width() / source.width(), rect.height() / source.height())
            width, height = rect.width() / scale, rect.height() / scale
            crop = QRectF(
                source.center().x() - width / 2, source.center().y() - height / 2, width, height
            )
            painter.drawPixmap(rect, self.pixmap, crop)
            return
        self._banner(painter, rect)

    def _banner(self, painter: QPainter, rect: QRectF) -> None:
        current = theme.current()
        accent = current.q("accent")
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        start, end = QColor(accent), QColor(accent)
        start.setAlpha(70 if current.dark else 46)
        end.setAlpha(18 if current.dark else 12)
        gradient.setColorAt(0, start)
        gradient.setColorAt(1, end)
        painter.fillRect(rect, current.q("surface"))
        painter.fillRect(rect, gradient)
        disc = QColor(current.surface)
        disc.setAlpha(230)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(disc)
        painter.drawEllipse(rect.center(), 40, 40)
        font = QFont()
        font.setPixelSize(38)
        painter.setFont(font)
        painter.setPen(accent)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.glyph)


class ProgressDots(QWidget):
    """One dot per chapter: found (filled), skipped (hollow), current (ringed), to come."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.states: list[str] = []
        self.setFixedHeight(12)

    def set_states(self, states: list[str]) -> None:
        """Show the state of every chapter."""
        self.states = states
        self.setFixedWidth(max(0, len(states) * 12 - 4))
        self.setVisible(bool(states))
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint a dot for each chapter."""
        current = theme.current()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for index, state in enumerate(self.states):
            centre = QPointF(4 + index * 12, self.height() / 2)
            if state == "found":
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(current.q("accent"))
                painter.drawEllipse(centre, 4, 4)
            elif state == "current":
                painter.setPen(QPen(current.q("accent"), 1.6))
                painter.setBrush(current.q("accent_subtle"))
                painter.drawEllipse(centre, 4, 4)
            elif state == "skipped":
                painter.setPen(QPen(current.q("text_muted"), 1.2))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(centre, 3.4, 3.4)
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(current.q("border_strong"))
                painter.drawEllipse(centre, 2.5, 2.5)


@dataclass
class CardContent:
    """What the card shows."""

    image: str
    glyph: str
    kicker: str
    title: str
    story: str
    task: str = ""
    hint: str = ""
    progress: list[str] | None = None
    primary: tuple[str, Callable[[], None]] | None = None
    secondary: tuple[str, Callable[[], None]] | None = None
    hint_label: str = ""


PARAGRAPH_GAP = 8  # pixels between the story's paragraphs


def story_html(text: str) -> str:
    """Lay a story out as justified paragraphs with a gap between them.

    Args:
        text: The story, one paragraph per line; it is text, never markup.

    Returns:
        Rich text for a label: escaped paragraphs, no gap after the last.
    """
    paragraphs = [html.escape(line) for line in text.split("\n") if line.strip()]
    gaps = [PARAGRAPH_GAP] * (len(paragraphs) - 1) + [0]
    return "".join(
        f'<p align="justify" style="margin-top:0; margin-bottom:{gap}px">{line}</p>'
        for line, gap in zip(paragraphs, gaps, strict=False)
    )


def _label(role: str | None = None) -> QLabel:
    found = QLabel()
    found.setWordWrap(True)
    found.setTextFormat(Qt.TextFormat.PlainText)
    if role:
        found.setProperty("role", role)
    return found


def _link(text: str = "") -> QPushButton:
    button = QPushButton(text)
    button.setFlat(True)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setObjectName("LinkButton")
    return button


class QuestCard(QFrame):
    """A teaching card in a lower corner of the main window (see the module docstring)."""

    def __init__(self, window: QMainWindow, on_close: Callable[[], None], close_tip: str) -> None:
        super().__init__(window)
        self._window = window
        self.avoid: QRect | None = None
        self.setObjectName("QuestCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 70))
        self.setGraphicsEffect(shadow)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(1, 1, 1, 1)
        outer.setSpacing(0)
        self.hero = Illustration()
        outer.addWidget(self.hero)
        body = QVBoxLayout()
        body.setContentsMargins(16, 10, 8, 14)
        body.setSpacing(6)
        top = QHBoxLayout()
        top.setSpacing(8)
        self.kicker = _label("caption")
        self.kicker.setWordWrap(False)
        top.addWidget(self.kicker)
        self.dots = ProgressDots()
        top.addWidget(self.dots, 0, Qt.AlignmentFlag.AlignVCenter)
        top.addStretch(1)
        self.close_button = QToolButton()
        self.close_button.setText("×")
        self.close_button.setAutoRaise(True)
        self.close_button.setToolTip(close_tip)
        self.close_button.setAccessibleName(close_tip)
        self.close_button.clicked.connect(on_close)
        top.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignTop)
        body.addLayout(top)
        body.addLayout(self._text())
        outer.addLayout(body)
        self._primary_slot: Callable[[], None] | None = None
        self._secondary_slot: Callable[[], None] | None = None
        self.primary.clicked.connect(lambda: self._primary_slot and self._primary_slot())
        self.secondary.clicked.connect(lambda: self._secondary_slot and self._secondary_slot())
        for button in self.findChildren(QAbstractButton):
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # clicking never steals focus
        self.setFixedWidth(CARD_WIDTH)
        self.restyle()

    def _text(self) -> QVBoxLayout:
        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 8, 0)
        text.setSpacing(6)
        self.title = _label("heading")
        text.addWidget(self.title)
        self.story = _label("secondary")
        self.story.setTextFormat(Qt.TextFormat.RichText)  # justified paragraphs, escaped
        text.addWidget(self.story)
        self.task_box = QFrame()
        self.task_box.setObjectName("QuestTask")
        task_row = QHBoxLayout(self.task_box)
        task_row.setContentsMargins(10, 8, 10, 8)
        self.task = _label()
        task_row.addWidget(self.task, 1)
        text.addWidget(self.task_box)
        self.hint = _label("caption")
        text.addWidget(self.hint)
        buttons = QHBoxLayout()
        buttons.setSpacing(4)
        self.primary = QPushButton()
        self.primary.setProperty("accent", True)
        buttons.addWidget(self.primary)
        self.hint_button = _link()
        self.hint_button.clicked.connect(self._show_hint)
        buttons.addWidget(self.hint_button)
        buttons.addStretch(1)
        self.secondary = _link()
        buttons.addWidget(self.secondary)
        text.addSpacing(2)
        text.addLayout(buttons)
        return text

    def restyle(self) -> None:
        """Take the colours of the current theme."""
        t = theme.current()
        self.setStyleSheet(
            f"QFrame#QuestCard {{ background: {t.surface}; border: 1px solid {t.border};"
            f" border-radius: {RADIUS:.0f}px; }}"
            f"QFrame#QuestTask {{ background: {t.surface_alt}; border: 1px solid {t.border};"
            f" border-left: 3px solid {t.accent}; border-radius: 6px; }}"
            f"QPushButton#LinkButton {{ color: {t.link}; border: none; background: transparent;"
            " padding: 4px 6px; }"
            "QPushButton#LinkButton:hover { text-decoration: underline; }"
        )

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt's name
        """Follow a change of theme."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.StyleChange:
            self.hero.update()

    def set_content(self, content: CardContent) -> None:
        """Fill the card, fit it to its text and put it in its corner."""
        self.hero.set_image(content.image, content.glyph)
        self.kicker.setText(content.kicker)
        self.dots.set_states(content.progress or [])
        self.title.setText(content.title)
        self.setAccessibleName(content.title)
        self.story.setText(story_html(content.story))
        self.story.setVisible(bool(content.story))
        self.task.setText(content.task)
        self.task_box.setVisible(bool(content.task))
        self.hint.setText(content.hint)
        self.hint.setVisible(False)
        self.hint_button.setText(content.hint_label)
        self.hint_button.setVisible(bool(content.hint and content.hint_label))
        for button, action, slot in (
            (self.primary, content.primary, "_primary_slot"),
            (self.secondary, content.secondary, "_secondary_slot"),
        ):
            button.setVisible(action is not None)
            button.setText(action[0] if action else "")
            setattr(self, slot, action[1] if action else None)
        self.restyle()
        self.fit()

    def _show_hint(self) -> None:
        self.hint.setVisible(True)
        self.hint_button.setVisible(False)
        self.fit()

    def fit(self) -> None:
        """Take the height the text needs at the card's width, then find a corner."""
        layout = self.layout()
        layout.activate()
        self.setFixedHeight(layout.totalHeightForWidth(CARD_WIDTH))
        self.reposition()

    def reposition(self, avoid: QRect | None = None) -> None:
        """Sit in the trailing lower corner above the bottom bar, unless that covers ``avoid``."""
        if avoid is not None:
            self.avoid = avoid
        window = self._window
        bar = window.findChild(QWidget, "TransportBar")
        bar_top = (
            bar.mapTo(window, QPoint(0, 0)).y()
            if bar is not None and bar.isVisible()
            else window.height()
        )
        bottom = bar_top - MARGIN
        left_edge, right_edge = 0, window.width()
        rail = window.findChild(QWidget, "NavRail")
        if rail is not None and rail.isVisible():
            left_edge = rail.mapTo(window, QPoint(0, 0)).x() + rail.width()
        size = QSize(self.width(), self.height())
        top = window.menuWidget()  # the menu bar, or on Windows the title bar holding it
        top_limit = top.height() + 8 if top is not None and top.isVisible() else 8

        def place(x: int) -> QRect:
            rect = QRect(QPoint(x, bottom - size.height()), size)
            if rect.top() < top_limit:
                rect.moveTop(top_limit)
            return rect

        candidates = [place(right_edge - size.width() - MARGIN), place(left_edge + MARGIN)]
        if window.layoutDirection() == Qt.LayoutDirection.RightToLeft:
            candidates.reverse()
        if self.avoid is not None:
            target = self.avoid

            def overlap(rect: QRect) -> int:
                common = rect.intersected(target)
                return 0 if common.isEmpty() else common.width() * common.height()

            candidates.sort(key=overlap)  # stable: the preferred corner wins a tie
        self.move(candidates[0].topLeft())
        self.raise_()


class Spotlight(QWidget):
    """An overlay the mouse passes through, outlining the control the current task needs."""

    PULSE_MS = 1300
    PULSES = 4

    def __init__(self, window: QMainWindow) -> None:
        super().__init__(window)
        self._window = window
        self.resolve: Callable[[], Target | None] = lambda: None
        self.rect_now: QRect | None = None
        self.moved: Callable[[QRect | None], None] = lambda _rect: None
        """Called when the outlined area changes, so the card can move out of its way."""
        self.clock = QElapsedTimer()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.timer = QTimer(self, interval=33, timeout=self.tick)
        self.setGeometry(window.rect())
        self.hide()

    def point_at(self, resolve: Callable[[], Target | None]) -> None:
        """Outline what ``resolve`` finds, pulsing a few times first."""
        self.resolve = resolve
        self.setGeometry(self._window.rect())
        self.show()
        self.raise_()
        self.clock.start()
        self.timer.setInterval(33)
        self.timer.start()
        self.tick()

    def stop(self) -> None:
        """Outline nothing."""
        self.timer.stop()
        self.resolve = lambda: None
        self._invalidate(self.rect_now)
        self.rect_now = None
        self.hide()

    def pulsing(self) -> bool:
        """Whether the outline is still pulsing.

        Calm motion does without the pulse: the outline holds still from the start.
        """
        if settings.get(settings.CALM_MOTION):
            return False
        return self.clock.isValid() and self.clock.elapsed() < self.PULSE_MS * self.PULSES

    def tick(self) -> None:
        """Follow the target, and animate the pulse."""
        self.setGeometry(self._window.rect())
        rect = target_rect(self._window, self.resolve())
        if rect != self.rect_now:
            self._invalidate(self.rect_now)
            self.rect_now = rect
            self.moved(rect)
        self._invalidate(rect)
        if not self.pulsing() and self.timer.interval() != 250:
            self.timer.setInterval(250)  # settled: only follow the target around

    def _invalidate(self, rect: QRect | None) -> None:
        if rect is None:
            return
        outer = rect.adjusted(-20, -20, 20, 20)
        inner = rect.adjusted(6, 6, -6, -6)
        region = QRegion(outer)
        if inner.isValid() and not inner.isEmpty():
            region = region.subtracted(QRegion(inner))
        self.update(region)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Draw the outline, with a fading ring while it pulses."""
        if self.rect_now is None:
            return
        accent = theme.current().q("accent")
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ring = QRectF(self.rect_now).adjusted(-4, -4, 4, 4)
        if self.pulsing():
            phase = (self.clock.elapsed() % self.PULSE_MS) / self.PULSE_MS
            ease = 1 - (1 - phase) ** 3
            glow = QColor(accent)
            glow.setAlphaF(0.55 * (1 - ease))
            painter.setPen(QPen(glow, 2 + 4 * (1 - ease)))
            grow = 12 * ease
            painter.drawRoundedRect(ring.adjusted(-grow, -grow, grow, grow), 8 + grow, 8 + grow)
        halo = QColor(accent)
        halo.setAlphaF(0.22)
        painter.setPen(QPen(halo, 6))
        painter.drawRoundedRect(ring, 8, 8)
        painter.setPen(QPen(accent, 2))
        painter.drawRoundedRect(ring, 8, 8)
