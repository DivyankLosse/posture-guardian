"""The Poise landing window.

Poise is one mode, so this is a home screen rather than a menu: it shows
whether monitoring is on, what the last session looked like, and gets out
of the way. The floating widget is launched from here and returns here.

Minimising hides to the system tray. If no tray is available the window
minimises normally instead -- hiding a window to a tray that does not
exist would leave the user with no way to get it back.
"""

from typing import Optional

from PySide6.QtGui import QAction
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QMenu, QSystemTrayIcon, QVBoxLayout, QWidget,
)

from common.components import (
    Badge, Divider, GhostButton, PrimaryButton, SectionHeader, StatTile,
)
from common.icons import icon, set_button_icon
from common.theme import (
    BG, INK, INK_MUTED, SIZE_BODY, SIZE_TITLE, SPACE_LG, SPACE_MD, SPACE_SM,
    SPACE_XL, body_font, display_font,
)
from poise.stats import (
    PoiseSummary, format_duration, format_ratio, load_session_summary,
)

APP_NAME = "Poise"
TAGLINE = "Sits with you. Speaks up only when it matters."


class PoiseWindow(QWidget):
    """Signals are the whole interface to the widget: this window never
    imports or touches PostureWidget, so it can be constructed and tested
    without a camera."""

    start_requested = Signal()
    pause_requested = Signal()
    show_widget_requested = Signal()
    quit_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle(APP_NAME)
        self.setStyleSheet(f"background-color: {BG};")
        self.setMinimumWidth(420)
        self._monitoring = False
        self._tray: Optional[QSystemTrayIcon] = None
        self._tray_toggle: Optional[QAction] = None

        root = QVBoxLayout(self)
        root.setContentsMargins(SPACE_XL, SPACE_XL, SPACE_XL, SPACE_XL)
        root.setSpacing(SPACE_LG)

        wordmark = QLabel(APP_NAME)
        wordmark.setFont(display_font(SIZE_TITLE))
        wordmark.setStyleSheet(f"color: {INK}; border: none;")
        root.addWidget(wordmark)

        tagline = QLabel(TAGLINE)
        tagline.setFont(body_font(SIZE_BODY))
        tagline.setStyleSheet(f"color: {INK_MUTED}; border: none;")
        tagline.setWordWrap(True)
        root.addWidget(tagline)

        root.addWidget(Divider())

        status_row = QHBoxLayout()
        status_row.setSpacing(SPACE_MD)
        self.status_badge = Badge("Paused", tone="idle")
        status_row.addWidget(self.status_badge)
        status_row.addStretch()
        root.addLayout(status_row)

        self.toggle_button = PrimaryButton("Start monitoring")
        set_button_icon(self.toggle_button, "play", INK)
        self.toggle_button.clicked.connect(self._on_toggle)
        root.addWidget(self.toggle_button)

        root.addWidget(SectionHeader("Last session", eyebrow="at your desk"))

        self._tiles_row = QHBoxLayout()
        self._tiles_row.setSpacing(SPACE_MD)
        root.addLayout(self._tiles_row)
        self._tiles: list[StatTile] = []
        self.refresh_stats()

        root.addStretch()

        actions = QHBoxLayout()
        actions.setSpacing(SPACE_SM)
        self.show_widget_button = GhostButton("Show widget")
        set_button_icon(self.show_widget_button, "posture", INK_MUTED)
        self.show_widget_button.clicked.connect(self.show_widget_requested.emit)

        self.minimize_button = GhostButton("Minimise")
        set_button_icon(self.minimize_button, "minimize", INK_MUTED)
        self.minimize_button.clicked.connect(self.minimise_to_tray)

        self.quit_button = GhostButton("Quit")
        set_button_icon(self.quit_button, "close", INK_MUTED)
        self.quit_button.clicked.connect(self.quit_requested.emit)

        actions.addWidget(self.show_widget_button)
        actions.addWidget(self.minimize_button)
        actions.addStretch()
        actions.addWidget(self.quit_button)
        root.addLayout(actions)

        self._install_tray()

    # ---------- monitoring state ----------

    def set_monitoring(self, monitoring: bool) -> None:
        """Single source of truth for the button, badge and tray entry, so
        they can never disagree about whether the camera is running."""
        self._monitoring = bool(monitoring)
        if self._monitoring:
            self.status_badge.setText("MONITORING")
            self.toggle_button.setText("Pause")
            set_button_icon(self.toggle_button, "skip", INK)
        else:
            self.status_badge.setText("PAUSED")
            self.toggle_button.setText("Start monitoring")
            set_button_icon(self.toggle_button, "play", INK)
        self._restyle_badge()
        if self._tray_toggle is not None:
            self._tray_toggle.setText(
                "Pause" if self._monitoring else "Start monitoring")

    def is_monitoring(self) -> bool:
        return self._monitoring

    def _restyle_badge(self) -> None:
        tone = "good" if self._monitoring else "idle"
        self.status_badge.setStyleSheet(
            Badge(self.status_badge.text(), tone=tone).styleSheet())

    def _on_toggle(self) -> None:
        if self._monitoring:
            self.pause_requested.emit()
        else:
            self.start_requested.emit()

    # ---------- last session ----------

    def refresh_stats(self, summary: Optional[PoiseSummary] = None) -> None:
        if summary is None:
            summary = load_session_summary()
        for tile in self._tiles:
            self._tiles_row.removeWidget(tile)
            tile.setParent(None)
            tile.deleteLater()
        self._tiles = []

        if not summary.has_data:
            tiles = [StatTile("--", "no session yet", tone="idle")]
        else:
            tiles = [
                StatTile(format_duration(summary.monitored_seconds), "monitored"),
                StatTile(format_ratio(summary.good_ratio), "upright",
                         tone="good" if summary.good_ratio >= 0.7 else "attention"),
                StatTile(str(summary.alert_count), "reminders"),
            ]
        for tile in tiles:
            self._tiles_row.addWidget(tile)
            self._tiles.append(tile)

    # ---------- minimise / tray ----------

    def _install_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self._tray = QSystemTrayIcon(icon("posture", INK), self)
        self._tray.setToolTip(APP_NAME)

        menu = QMenu()
        show = QAction("Show Poise", self)
        show.triggered.connect(self.restore_from_tray)
        menu.addAction(show)

        self._tray_toggle = QAction("Start monitoring", self)
        self._tray_toggle.triggered.connect(self._on_toggle)
        menu.addAction(self._tray_toggle)

        menu.addSeparator()
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_requested.emit)
        menu.addAction(quit_action)

        self._tray.setContextMenu(menu)
        # Keep a Python reference: a QMenu owned only by C++ is collected
        # and the tray menu silently stops appearing.
        self._tray_menu = menu
        self._tray.activated.connect(self._on_tray_activated)
        self._tray.show()

    def has_tray(self) -> bool:
        return self._tray is not None

    def _on_tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.restore_from_tray()

    def minimise_to_tray(self) -> None:
        """Hide to the tray when there is one; otherwise minimise the
        window normally. Never hide with no way back."""
        if self._tray is not None:
            self.hide()
        else:
            self.showMinimized()

    def restore_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()
