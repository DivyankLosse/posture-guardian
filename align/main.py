"""Align -- the yoga instructor.

A sidebar shell over three pages: Home, Poses and Practice log. Practice
itself is full-screen and hides the sidebar; while the camera is running
the user should be looking at themselves, not at navigation.

The pose library is loaded once here and handed to the pages that need it.
YogaModeWindow owns practice state (programmes, progress, the sequence);
this shell only decides what is on screen.
"""

import sys
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget,
)

from align.onboarding import GoalChooser
from common.icons import set_button_icon
from common.paths import ALIGN_DIR_NAME, migrate_legacy_data, resource_path
from common.preferences import get_goal, load_preferences, save_preferences
from common.theme import (
    AMBER, BG, BORDER, INK, INK_MUTED, PANEL, RADIUS_MD, SIDEBAR_WIDTH,
    SIZE_BODY, SIZE_H3, SPACE_LG, SPACE_MD, SPACE_SM, SPACE_XL,
    body_font, display_font,
)
from yoga.poses.loader import load_pose_library
from yoga.pose_extraction.full_body_extractor import FullBodyExtractor
from yoga.ui.history_window import HistoryWindow
from yoga.ui.pose_browser import PoseBrowser
from yoga.ui.yoga_mode_window import YogaModeWindow

APP_NAME = "Align"

HOME, POSES, LOG = 0, 1, 2


def nav_button_style(selected: bool) -> str:
    """A selected item is marked by an amber left edge and brighter text --
    no filled pill, in keeping with the border-led design."""
    colour = INK if selected else INK_MUTED
    edge = AMBER if selected else "transparent"
    return f"""
        QPushButton {{
            background-color: transparent;
            border: none;
            border-left: 2px solid {edge};
            color: {colour};
            text-align: left;
            padding: {SPACE_SM}px {SPACE_MD}px;
            border-radius: 0px;
        }}
        QPushButton:hover {{ color: {INK}; }}
    """


class AlignApp(QWidget):
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle(APP_NAME)
        self.setStyleSheet(f"background-color: {BG};")
        self.resize(1180, 780)

        self.prefs = load_preferences()
        self.pose_library = load_pose_library(
            str(resource_path("yoga", "poses", "pose_library.yaml")))
        # Built lazily: constructing it loads the MediaPipe model, which is
        # slow and pointless for someone who only wants to browse poses.
        self._extractor: Optional[FullBodyExtractor] = None

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = self._build_sidebar()
        root.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, stretch=1)

        # Practice lives inside YogaModeWindow's own two-page stack. Adding
        # the whole window as the Home page keeps programme state in one
        # place; entering practice just flips its inner stack.
        # None for now; bound on the way into practice so that browsing
        # poses never pays for loading the MediaPipe model.
        self.yoga = YogaModeWindow(self.pose_library, None)
        self.yoga.stack.currentChanged.connect(self._on_practice_state_changed)

        self.browser = PoseBrowser(self.pose_library)
        self.browser.pose_chosen.connect(self.start_pose)

        self.history = HistoryWindow()

        self.stack.addWidget(self.yoga)      # HOME
        self.stack.addWidget(self.browser)   # POSES
        self.stack.addWidget(self.history)   # LOG
        self.stack.setCurrentIndex(HOME)

        if not self.prefs.goal:
            self.show_goal_chooser()

    @property
    def extractor(self) -> FullBodyExtractor:
        """Loaded on first use. Practice needs it; browsing does not."""
        if self._extractor is None:
            self._extractor = FullBodyExtractor(
                model_path=str(resource_path("models", "pose_landmarker_lite.task")),
                min_visibility=0.3,
            )
        return self._extractor

    # ---------- sidebar ----------

    def _build_sidebar(self) -> QWidget:
        bar = QWidget()
        bar.setFixedWidth(SIDEBAR_WIDTH)
        bar.setStyleSheet(
            f"background-color: {PANEL}; border-right: 1px solid {BORDER};")

        layout = QVBoxLayout(bar)
        layout.setContentsMargins(0, SPACE_XL, 0, SPACE_LG)
        layout.setSpacing(SPACE_LG)

        wordmark = QLabel(APP_NAME)
        wordmark.setFont(display_font(SIZE_H3))
        wordmark.setStyleSheet(
            f"color: {INK}; border: none; padding-left: {SPACE_LG}px;")
        layout.addWidget(wordmark)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons: list[QPushButton] = []
        for index, (label, icon_name) in enumerate(
                (("Home", "home"), ("Poses", "grid"), ("Practice log", "clock"))):
            button = QPushButton(f"  {label}")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFont(body_font(SIZE_BODY))
            set_button_icon(button, icon_name, INK_MUTED)
            button.setStyleSheet(nav_button_style(index == HOME))
            button.setChecked(index == HOME)
            button.clicked.connect(lambda _=False, i=index: self.go_to(i))
            self.nav_group.addButton(button, index)
            self.nav_buttons.append(button)
            layout.addWidget(button)

        layout.addStretch()

        self.goal_button = QPushButton()
        self.goal_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.goal_button.setFont(body_font(SIZE_BODY))
        set_button_icon(self.goal_button, "goal", INK_MUTED)
        self.goal_button.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                color: {INK_MUTED};
                text-align: left;
                padding: {SPACE_SM}px {SPACE_MD}px;
                margin-left: {SPACE_MD}px;
                margin-right: {SPACE_MD}px;
            }}
            QPushButton:hover {{ border-color: {AMBER}; color: {INK}; }}
        """)
        self.goal_button.clicked.connect(self.show_goal_chooser)
        layout.addWidget(self.goal_button)
        self.update_goal_button()
        return bar

    def update_goal_button(self) -> None:
        goal = get_goal(self.prefs.goal)
        self.goal_button.setText(f"  {goal.title}" if goal else "  Choose a goal")

    # ---------- navigation ----------

    def go_to(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for position, button in enumerate(self.nav_buttons):
            button.setChecked(position == index)
            button.setStyleSheet(nav_button_style(position == index))

    def start_pose(self, pose_id: str) -> None:
        """Chosen from the browser: hand off to the practice view. The
        sidebar hides via the stack-change signal."""
        self.stack.setCurrentIndex(HOME)
        self.yoga.start_pose(pose_id)

    def _on_practice_state_changed(self, inner_index: int) -> None:
        """YogaModeWindow's inner stack: 0 = its menu, 1 = practice."""
        practising = inner_index == 1
        if practising:
            # setCurrentIndex emits synchronously from start_pose, before
            # the 50ms frame timer fires, so the extractor is always in
            # place by the first frame.
            self.yoga.extractor = self.extractor
        self.sidebar.setVisible(not practising)
        if not practising:
            self.go_to(HOME)

    # ---------- goal ----------

    def show_goal_chooser(self) -> None:
        self.chooser = GoalChooser()
        self.chooser.goal_chosen.connect(self.on_goal_chosen)
        self.chooser.show()

    def on_goal_chosen(self, goal_key: str) -> None:
        self.prefs.goal = goal_key
        save_preferences(self.prefs)
        self.update_goal_button()
        self.yoga.prefs = self.prefs
        self.yoga.refresh_programme_section()
        if hasattr(self, "chooser"):
            self.chooser.close()

    def closeEvent(self, event):
        self.yoga.close()
        super().closeEvent(event)


def main() -> None:
    # Bring across state from the old shared PostureGuardian folder
    # before any window reads it. A no-op on a clean machine.
    migrate_legacy_data(ALIGN_DIR_NAME)

    app = QApplication.instance() or QApplication(sys.argv)
    shell = AlignApp()
    shell.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
