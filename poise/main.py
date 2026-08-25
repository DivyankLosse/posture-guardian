"""Poise -- the desk guardian.

The landing window owns the app; the floating widget is something it opens
and closes. Dismissing the overlay returns to the landing window rather
than quitting, so closing it never kills monitoring by accident.

setQuitOnLastWindowClosed is deliberately False: minimising to the tray
hides every window, and the default would exit the app at that moment.
Quitting is always explicit.
"""

import sys
from typing import Optional

from PySide6.QtWidgets import QApplication

from common.paths import POISE_DIR_NAME, migrate_legacy_data
from client.main import PostureWidget
from poise.window import PoiseWindow


class PoiseController:
    """Owns the window/widget pair. Separate from main() so the wiring can
    be constructed headlessly in a test without entering an event loop."""

    def __init__(self, app: QApplication):
        self.app = app
        self.window = PoiseWindow()
        self.widget: Optional[PostureWidget] = None

        self.window.start_requested.connect(self.start_monitoring)
        self.window.pause_requested.connect(self.pause_monitoring)
        self.window.show_widget_requested.connect(self.show_widget)
        self.window.quit_requested.connect(self.quit)

    def start_monitoring(self) -> None:
        if self.widget is None:
            self.widget = PostureWidget()
            self.widget.setWindowTitle("Poise")
            # The widget's "hide to landing" action reuses this signal. The
            # old shell used it to switch modes, which Poise no longer has.
            self.widget.returned_to_menu.connect(self.hide_widget)
        self.widget.start()
        self.widget.show()
        self.window.set_monitoring(True)

    def pause_monitoring(self) -> None:
        if self.widget is not None:
            self.widget.pause_watching()
            self.widget.hide()
        self.window.set_monitoring(False)
        self.window.refresh_stats()

    def show_widget(self) -> None:
        """Bring the overlay forward without changing monitoring state."""
        if self.widget is None:
            self.start_monitoring()
            return
        self.widget.show()
        self.widget.raise_()

    def hide_widget(self) -> None:
        """Dismissing the overlay returns to the landing window; it does
        not quit and does not stop monitoring."""
        if self.widget is not None:
            self.widget.hide()
        self.window.restore_from_tray()

    def quit(self) -> None:
        if self.widget is not None:
            self.widget.close()
            self.widget = None
        self.app.quit()


def main() -> None:
    # Bring across state from the old shared PostureGuardian folder
    # before any window reads it. A no-op on a clean machine.
    migrate_legacy_data(POISE_DIR_NAME)

    app = QApplication.instance() or QApplication(sys.argv)
    # Minimising to tray hides all windows; the default would quit here.
    app.setQuitOnLastWindowClosed(False)

    controller = PoiseController(app)
    controller.window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
