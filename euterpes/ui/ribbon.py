"""A ribbon in the manner of a word processor's: tabs of captioned groups of tools.

Each tab holds groups side by side, each group with a caption under it, large buttons with
their name under the icon and small ones in rows. On a window narrower than a tab's groups
they scroll sideways instead of pushing the window wider. Tools that matter on every tab
stand at the far left, before the tabs, as a word processor's quick tools do.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import (
    QFont,
    QFontMetrics,
    QIcon,
    QIconEngine,
    QPainter,
    QPixmap,
    QResizeEvent,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTabBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes.i18n import _
from euterpes.ui.theme import RIBBON_TAB_PAD_X, TAB_CHOSEN_WEIGHT

LEADING_GAP = 28
"""Pixels between the last tab and the file and history tools after it."""

TOOL_SPACING = 2
"""Pixels between two tools of the row of tabs."""

TAB_ROOM = 2 * RIBBON_TAB_PAD_X + 18
"""Pixels a tab has beside its name: the padding painted, and as much more as leaves Import,
Record and Export their names in every language in a window of 1440 pixels."""

YIELDING_GAP = 14
"""Pixels between the file and history tools and the tools that yield to a narrow window."""

LARGE_ICON = 24
"""The icon size of a large ribbon button, in pixels at 100 % scaling."""

LARGE_WIDTH = 48
"""The least width of a large ribbon button."""

SMALL_ICON = 18
"""The height of the icon of a button with its name beside it, in pixels at 100 % scaling."""

FINE_ICON = 22
"""The icon of a small button whose drawing has fine parts, such as a magnifying glass."""

ROWS = 3
"""The most rows of small tools in a group."""

ICON_LABEL_GAP = 5
"""Logical pixels between a ribbon tool's icon and its label."""


def icon_content_size(button: QToolButton) -> QSize:
    """Return the size of a ribbon icon without its label gap."""
    size = button.iconSize()
    if button.property("ribbonIconSpaced"):
        size.setWidth(size.width() - ICON_LABEL_GAP)
    return size


class _SpacedIcon(QIconEngine):
    def __init__(self, icon: QIcon, right_to_left: bool) -> None:
        super().__init__()
        self._icon = icon
        self._right_to_left = right_to_left

    def clone(self) -> QIconEngine:
        return _SpacedIcon(self._icon, self._right_to_left)

    def paint(self, painter: QPainter, rect: QRect, mode: QIcon.Mode, state: QIcon.State) -> None:
        content = rect.adjusted(
            ICON_LABEL_GAP if self._right_to_left else 0,
            0,
            0 if self._right_to_left else -ICON_LABEL_GAP,
            0,
        )
        self._icon.paint(painter, content, mode=mode, state=state)

    def pixmap(self, size: QSize, mode: QIcon.Mode, state: QIcon.State) -> QPixmap:
        return self.scaledPixmap(size, mode, state, 1.0)

    def scaledPixmap(  # noqa: N802 - Qt's name
        self, size: QSize, mode: QIcon.Mode, state: QIcon.State, scale: float
    ) -> QPixmap:
        pixmap = QPixmap(round(size.width() * scale), round(size.height() * scale))
        pixmap.setDevicePixelRatio(scale)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        self.paint(painter, QRect(0, 0, size.width(), size.height()), mode, state)
        painter.end()
        return pixmap


def set_spaced_icon(button: QToolButton, icon: QIcon) -> None:
    """Set an icon, retaining a transparent gap for a horizontal ribbon label."""
    if not button.property("ribbonIconSpaced"):
        button.setIcon(icon)
        return
    button.setIcon(
        QIcon(_SpacedIcon(icon, button.layoutDirection() == Qt.LayoutDirection.RightToLeft))
    )


class RibbonTabs(QTabBar):
    """The ribbon's tabs: a hint that counts the padding the theme paints and the chosen weight.

    Qt's own hint cut the last name, and a chosen tab, painted heavier, grew when chosen and
    pushed its neighbours aside; every tab reserves the chosen width, so choosing one moves
    nothing.
    """

    def tabSizeHint(self, index: int) -> QSize:  # noqa: N802 - Qt's name
        """A tab's width: its name at the weight it takes when chosen, and the padding.

        Qt's own width is not used: on Linux it differs by a pixel between a chosen tab and the
        same tab beside it, which moved the tools and brought up scroll arrows.
        """
        chosen = QFontMetrics(self._chosen).horizontalAdvance(self.tabText(index))
        return QSize(chosen + TAB_ROOM, super().tabSizeHint(index).height())

    @property
    def _chosen(self) -> QFont:
        """The tab's font at the weight the theme gives a chosen tab."""
        font = QFont(self.font())
        font.setWeight(QFont.Weight(TAB_CHOSEN_WEIGHT))
        return font


class RibbonGroup(QFrame):
    """A captioned group of tools: large ones side by side, small ones in rows."""

    def __init__(self, caption: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("RibbonGroup")
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 2, 6, 1)
        column.setSpacing(0)
        self._row = QHBoxLayout()
        self._row.setSpacing(2)
        column.addStretch(1)  # a group shorter than the ribbon stands in the middle
        column.addLayout(self._row)
        column.addStretch(1)  # and every caption sits at the foot
        self.caption = QLabel(caption)
        self.caption.setObjectName("RibbonCaption")
        self.caption.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom)
        self.caption.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        column.addWidget(self.caption)

    def add_large(self, button: QToolButton) -> QToolButton:
        """Add a large button: the icon above its name."""
        button.setObjectName("RibbonLarge")
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        button.setIconSize(QSize(LARGE_ICON, LARGE_ICON))
        button.setMinimumWidth(LARGE_WIDTH)
        self._row.addWidget(button)
        return button

    def add_stack(self, buttons: Sequence[QToolButton], icon: int | None = None) -> None:
        """Add small buttons with their names beside the icons, one under another.

        ``icon`` is the height of icons with fine drawings, which keep their own shape.
        """
        for button in buttons:
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            drawn = button.iconSize()
            if icon:
                button.setIconSize(QSize(drawn.width() * icon // drawn.height(), icon))
            else:
                width = drawn.width() * SMALL_ICON // LARGE_ICON
                button.setIconSize(QSize(width, SMALL_ICON))
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.add_rows(buttons)

    def add_rows(self, widgets: Sequence[QWidget], rows: int = ROWS) -> None:
        """Add small tools in at most ``rows`` rows, filled across."""
        grid = QGridLayout()
        grid.setSpacing(1)
        grid.setContentsMargins(0, 0, 0, 0)
        columns = max(-(-len(widgets) // rows), 1)
        for index, widget in enumerate(widgets):
            grid.addWidget(widget, index // columns, index % columns)
        grid.setRowStretch(rows, 1)  # fewer rows than the ribbon is tall stay at the top
        self._row.addLayout(grid)

    def add_widget(self, widget: QWidget) -> None:
        """Add any widget, as it is."""
        self._row.addWidget(widget)


class RibbonPage(QWidget):
    """The groups of one tab, side by side from the left."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("RibbonPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._row = QHBoxLayout(self)
        self._row.setContentsMargins(4, 3, 4, 2)
        self._row.setSpacing(0)
        self._row.addStretch(1)
        self.groups: list[RibbonGroup] = []

    def add_group(self, caption: str) -> RibbonGroup:
        """Add a captioned group after the others."""
        group = RibbonGroup(caption)
        self._row.insertWidget(self._row.count() - 1, group)
        self.groups.append(group)
        return group


class Ribbon(QWidget):
    """Tabs of tool groups, with the tools that matter on every tab at the far left."""

    tab_changed = Signal(int)
    """Another tab was chosen: its index."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._narrowest = 0
        self._with_words = 0
        self._with_yielding = 0
        self._names = 0
        self.setObjectName("Ribbon")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # As tall as its tabs and groups, never taller: height the page below does not take
        # went to the row of tabs, which then stood apart from its groups, more on one page
        # than another.
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        top = QHBoxLayout()
        top.setContentsMargins(6, 0, 6, 0)
        top.setSpacing(TOOL_SPACING)
        self.tabs = RibbonTabs()
        self.tabs.setDrawBase(False)
        self.tabs.setExpanding(False)
        # In a window too short for every name the bar scrolls under an arrow;
        # a cut name is that window's business, not the bar's.
        self.tabs.setUsesScrollButtons(True)
        # The quick tools stand at the far left, before the tabs, as a word processor's do.
        self._leading = QHBoxLayout()
        self._leading.setSpacing(TOOL_SPACING)
        top.addLayout(self._leading)
        self._yielding = QWidget()
        """More tools after the leading ones, put away in a window without the room."""
        self._yielding_row = QHBoxLayout(self._yielding)
        self._yielding_row.setContentsMargins(0, 0, 0, 0)
        self._yielding_row.setSpacing(TOOL_SPACING)
        self._yielding_row.addSpacing(YIELDING_GAP)
        self._yielding.hide()
        self._offered = False
        top.addWidget(self._yielding)
        top.addSpacing(LEADING_GAP)
        top.addWidget(self.tabs)
        top.addStretch(1)
        self._corner = QHBoxLayout()
        self._corner.setSpacing(TOOL_SPACING)
        top.addLayout(self._corner)
        column.addLayout(top)
        self._pages = QStackedWidget()
        # A window narrower than a tab's groups scrolls them sideways rather than widening.
        self._scroll = QScrollArea()
        self._scroll.setWidget(self._pages)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.pinned = RibbonPage()
        """Groups that stand still before a tab's own, on the tabs given to `pin_on`."""
        self.pinned.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.pinned.hide()
        self._pinned_tabs: frozenset[int] = frozenset()
        groups = QHBoxLayout()
        groups.setSpacing(0)
        groups.addWidget(self.pinned, alignment=Qt.AlignmentFlag.AlignTop)
        groups.addWidget(self._scroll, 1)
        column.addLayout(groups)
        # A tab without a scroll bar after one with it is lower: until the window has followed,
        # the height left over stands here, not over the groups, which would jump.
        column.addStretch(1)
        self.tabs.currentChanged.connect(self._show)
        self.tabs.tabBarClicked.connect(lambda _index: self.set_collapsed(False))
        self.tabs.tabBarDoubleClicked.connect(lambda _index: self.set_collapsed(True))
        self.tabs.setToolTip(
            _("Double-click a tab to fold the ribbon away; click one to bring it back")
        )

    collapsed_changed = Signal(bool)
    """The ribbon was folded away to its tabs (True) or opened again (False)."""

    @property
    def collapsed(self) -> bool:
        """Whether only the tabs show, the groups folded away, as a word processor can."""
        return self._scroll.isHidden()

    def set_collapsed(self, collapsed: bool) -> None:
        """Fold the groups away, leaving the tabs, or bring them back."""
        if collapsed != self.collapsed:
            self._scroll.setVisible(not collapsed)
            self._pin()
            self.layout().activate()  # the height it asks for follows at once
            self.collapsed_changed.emit(collapsed)

    def pin_on(self, tabs: Iterable[int]) -> None:
        """Show the pinned groups on these tabs, and on no other."""
        self._pinned_tabs = frozenset(tabs)
        self._pin()
        self._fit()

    def _pin(self) -> None:
        """Show the pinned groups, or not, for the tab chosen; the tab's own take what is left."""
        shown = not self.collapsed and self.tabs.currentIndex() in self._pinned_tabs
        if shown is self.pinned.isHidden():
            self.pinned.setVisible(shown)
            self.layout().activate()  # so that the tab's own groups are fitted to the new width

    def _corner_words(self, shown: bool) -> None:
        """Show the corner tools' names beside their icons, or only the icons."""
        style = (
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon
            if shown
            else Qt.ToolButtonStyle.ToolButtonIconOnly
        )
        for index in range(self._corner.count()):
            button = self._corner.itemAt(index).widget()
            if isinstance(button, QToolButton) and button.text():
                if button.property("fullWidth") is None:
                    button.setProperty("fullWidth", button.minimumWidth())
                button.setMinimumWidth(button.property("fullWidth") if shown else 0)
                button.setToolButtonStyle(style)
                button.updateGeometry()
        self._corner.invalidate()
        self.layout().invalidate()
        self.layout().activate()  # so that its smallest size is measured with the new styles

    def _measured(self) -> None:
        """The widths from which the row may hold more, the tabs keeping their names.

        The corner tools' names go first in a narrow window, then the tools that yield.
        """
        extra = max(self.tabs.sizeHint().width() - self.tabs.minimumSizeHint().width(), 0)
        yielding = self._yielding_row.sizeHint().width() + TOOL_SPACING
        tools = yielding if self._offered else 0
        shown = 0 if self._yielding.isHidden() else yielding
        self._corner_words(True)
        self._with_words = self.layout().minimumSize().width() - shown + tools + extra
        self._corner_words(False)
        self._narrowest = self.layout().minimumSize().width() - shown
        self._with_yielding = self._narrowest + tools + extra
        self._names = self.tabs.sizeHint().width()
        # Measured whenever the layout asks, so the names are left as the width wants them:
        # left shown, they pushed tabs grown wider under scroll arrows.
        self._corner_words(self.width() >= self._with_words)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """As narrow as the ribbon can go: the corner tools down to their icons."""
        if self._narrowest == 0 or self._names != self.tabs.sizeHint().width():
            self._measured()
        return QSize(self._narrowest, super().minimumSizeHint().height())

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Keep the groups whole: room for a scroll bar under them only when they need it."""
        super().resizeEvent(event)
        self._corner_fit(event.size().width())
        self._fit()

    def _corner_fit(self, width: int) -> None:
        """The corner tools give their names up when the row runs short; the tabs keep theirs."""
        self.minimumSizeHint()  # measured again when the tabs' names change size
        self._corner_words(width >= self._with_words)
        self._yielding.setVisible(self._offered and width >= self._with_yielding)

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 - Qt's name
        """Fit the height to the groups once they are laid out."""
        super().showEvent(event)
        self._fit()

    def _fit(self) -> None:
        pages = [self._pages.widget(i) for i in range(self._pages.count())]
        if not pages:
            return
        content = max(page.sizeHint().height() for page in pages)
        current = self._pages.currentWidget()
        # Only the tab shown asks for width: a wider tab must not make this one scroll.
        for page in pages:
            wanted = QSizePolicy.Policy.Preferred if page is current else QSizePolicy.Policy.Ignored
            page.setSizePolicy(wanted, QSizePolicy.Policy.Preferred)
        # A large button's whole name: the layout may hold a width measured before the
        # button had its menu and style, and cut the name in the middle.
        for group in current.findChildren(RibbonGroup) if current is not None else []:
            for button in group.findChildren(QToolButton, "RibbonLarge"):
                button.setMinimumWidth(max(LARGE_WIDTH, button.sizeHint().width()))
        self._pages.updateGeometry()
        wide = current is not None and current.sizeHint().width() > self._scroll.width()
        # The bar's own height: the style's metric counts the theme's margins twice.
        extent = self._scroll.horizontalScrollBar().sizeHint().height() if wide else 0
        self._scroll.setFixedHeight(content + extent)
        self.pinned.setFixedHeight(content)  # its caption on the line of the others

    def add_tab(self, name: str) -> RibbonPage:
        """Add a tab and give back its page, to put groups in."""
        page = RibbonPage()
        self._pages.addWidget(page)
        self.tabs.addTab(name)
        return page

    def space_tool_labels(self) -> None:
        """Add a small icon-to-label gap to horizontal tools across the ribbon."""
        for button in self.findChildren(QToolButton):
            if (
                button.toolButtonStyle() != Qt.ToolButtonStyle.ToolButtonTextBesideIcon
                or not button.text()
                or button.icon().isNull()
            ):
                continue
            width = max(button.minimumWidth(), button.sizeHint().width()) + ICON_LABEL_GAP
            fixed = button.minimumWidth() == button.maximumWidth()
            icon = button.icon()
            size = button.iconSize()
            size.setWidth(size.width() + ICON_LABEL_GAP)
            button.setIconSize(size)
            button.setProperty("ribbonIconSpaced", True)
            set_spaced_icon(button, icon)
            if fixed:
                button.setFixedWidth(width)
            else:
                button.setMinimumWidth(width)

    def add_corner(self, widget: QWidget) -> None:
        """Put a tool at the far right, shown whichever tab is chosen."""
        self._place(self._corner, widget)
        self._narrowest = 0  # measured again with this tool in

    def add_leading(self, widget: QWidget) -> None:
        """Put a tool at the far left, before the tabs, shown whichever tab is chosen."""
        self._place(self._leading, widget)

    def add_yielding(self, widget: QWidget) -> None:
        """Put a tool after the leading ones, where the window has the room and it is offered."""
        self._yielding_row.addWidget(widget)
        self._narrowest = 0

    def offer_yielding(self, offered: bool) -> None:
        """Offer the tools that yield, or keep them away whatever the room."""
        if offered is not self._offered:
            self._offered = offered
            self._narrowest = 0
            self._corner_fit(self.width())

    @staticmethod
    def _place(row: QHBoxLayout, widget: QWidget) -> None:
        if isinstance(widget, QFrame) and widget.frameShape() is QFrame.Shape.VLine:
            widget.setFixedHeight(20)
        row.addWidget(widget)

    def page(self, index: int) -> RibbonPage:
        """The page of a tab."""
        page = self._pages.widget(index)
        assert isinstance(page, RibbonPage)
        return page

    def set_tab_shown(self, index: int, shown: bool) -> None:
        """Show or hide a tab; a hidden current tab gives way to the first shown one."""
        self.tabs.setTabVisible(index, shown)
        if not shown and self.tabs.currentIndex() == index:
            first = next((i for i in range(self.tabs.count()) if self.tabs.isTabVisible(i)), 0)
            self.tabs.setCurrentIndex(first)
        self.tabs.updateGeometry()  # the bar's width follows the tabs it shows
        # Other tabs take another width: the corner tools' names, kept or given up for the
        # tabs that were shown, would otherwise push these under scroll arrows.
        self._corner_fit(self.width())

    def _show(self, index: int) -> None:
        self._pages.setCurrentIndex(index)
        self._pin()
        self._fit()
        self.tab_changed.emit(index)
