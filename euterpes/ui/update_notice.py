"""A quiet, non-modal notice for a newer release."""

from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QPalette
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QToolButton,
    QVBoxLayout,
)

from euterpes import APP_NAME
from euterpes.adapters.updates import Update, download_url
from euterpes.i18n import _, language

MARGIN = 16
WIDTH = 380


class UpdateNotice(QFrame):
    """A lower-right card that never grabs focus or blocks the editor."""

    def __init__(self, window: QMainWindow, update: Update) -> None:
        super().__init__(window)
        self.window = window
        self.setObjectName("UpdateNotice")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAccessibleName(
            _("{name} {version} is available").format(name=APP_NAME, version=update.version)
        )
        summary = update.summary.get(language()) or update.summary.get("en", "")
        self.setAccessibleDescription(summary)
        self._apply_style(window.palette())
        self._cast_shadow()
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 12, 8, 12)
        row.setSpacing(10)
        row.addLayout(self._content(update.version, summary), 1)
        row.addWidget(self._close_button(), 0, Qt.AlignmentFlag.AlignTop)
        self.setFixedWidth(WIDTH)
        self.setFixedHeight(row.totalHeightForWidth(WIDTH))  # the sentences wrap to the width
        window.installEventFilter(self)
        self.reposition()

    def _cast_shadow(self) -> None:
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(26)
        shadow.setOffset(0, 5)
        shadow.setColor(QColor(0, 0, 0, 65))
        self.setGraphicsEffect(shadow)

    def _content(self, version: str, summary: str) -> QVBoxLayout:
        """What the card says, and what can be done about it."""
        content = QVBoxLayout()
        content.setSpacing(5)
        title = QLabel(_("Update available"))
        title.setObjectName("UpdateTitle")
        message = QLabel(
            _("{name} {version} is ready to download.").format(name=APP_NAME, version=version)
        )
        message.setWordWrap(True)
        content.addWidget(title)
        content.addWidget(message)
        if summary:
            news = QLabel()
            news.setObjectName("UpdateSummary")
            news.setTextFormat(Qt.TextFormat.PlainText)  # from the network: never markup
            news.setText(summary)
            news.setWordWrap(True)
            content.addWidget(news)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        download = QPushButton(_("Download"))
        download.setObjectName("UpdateDownload")
        download.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        download.clicked.connect(self._download)
        silence = QPushButton(_("Don't check for updates"))
        silence.setObjectName("UpdateSilence")
        silence.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        silence.clicked.connect(self._silence)
        actions.addWidget(download)
        actions.addWidget(silence)
        actions.addStretch(1)
        content.addLayout(actions)
        return content

    def _close_button(self) -> QToolButton:
        close = QToolButton()
        close.setText("×")
        close.setAccessibleName(_("Close"))
        close.setToolTip(_("Close"))
        close.setObjectName("UpdateClose")
        close.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        close.clicked.connect(self.close)
        return close

    def _apply_style(self, palette: QPalette) -> None:
        background = palette.color(QPalette.ColorRole.Window).name()
        foreground = palette.color(QPalette.ColorRole.WindowText).name()
        border = palette.color(QPalette.ColorRole.Mid).name()
        accent = palette.color(QPalette.ColorRole.Highlight).name()
        accent_text = palette.color(QPalette.ColorRole.HighlightedText).name()
        muted = palette.color(QPalette.ColorRole.PlaceholderText).name()
        self.setStyleSheet(
            "QFrame#UpdateNotice {"
            f"background: {background}; color: {foreground}; border: 1px solid {border};"
            "border-radius: 8px;}"
            "QLabel#UpdateTitle {font-weight: 600; border: none;}"
            "QLabel {border: none;}"
            "QPushButton#UpdateDownload {"
            f"background: {accent}; color: {accent_text}; border: none; padding: 6px 12px;"
            "border-radius: 4px;}"
            "QPushButton#UpdateSilence {"
            f"color: {muted}; background: transparent; border: none; padding: 6px 2px;"
            "text-decoration: underline;}"
            "QToolButton#UpdateClose {"
            f"color: {muted}; background: transparent; border: none; font-size: 18px;"
            "padding: 0 4px;}"
        )

    def reposition(self) -> None:
        """Keep the card at the lower-right of its owner."""
        self.move(
            self.window.width() - self.width() - MARGIN,
            self.window.height() - self.height() - MARGIN,
        )
        self.raise_()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt's name
        """Keep the notice in its corner while the window is resized."""
        if watched is self.window and event.type() == QEvent.Type.Resize:
            self.reposition()
        return False

    def _download(self) -> None:
        QDesktopServices.openUrl(QUrl(download_url()))
        self.close()

    def _silence(self) -> None:
        self.window.set_update_checks(False)
        self.window.statusBar().showMessage(
            _("Update checks are off. Turn them on in Help ▸ Check for updates at startup."),
            8000,
        )
        self.close()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt's name
        """Stop watching the window and free the card."""
        self.window.removeEventFilter(self)
        super().closeEvent(event)
        self.deleteLater()
