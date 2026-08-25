"""The pose browser: search, category chips, and a reflowing grid.

Extracted from the old menu page, which stacked the streak, the programme
section, a heading, search, chips AND the grid on one screen. With 50 poses
that left the grid a two-row window onto a thirteen-row library.

The grid reflows on resize: columns are derived from the viewport width, so
a wider window shows more poses instead of wider cards.
"""

from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLineEdit, QScrollArea,
    QVBoxLayout, QWidget,
)

from common.components import Chip, EmptyState, SectionHeader
from common.icons import icon
from common.theme import (
    BORDER, INK, INK_MUTED, POSE_CARD_MIN_WIDTH, RADIUS_MD, SIZE_BODY,
    SPACE_LG, SPACE_MD, SPACE_SM, SPACE_XL, body_font,
)
from yoga.ui.yoga_mode_window import (
    PoseCard, available_categories, filter_poses,
)


class PoseBrowser(QWidget):
    """Owns nothing but presentation. The library is passed in; choosing a
    pose emits its id and lets the shell decide what happens next."""

    pose_chosen = Signal(str)

    def __init__(self, pose_library: dict, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.pose_library = pose_library
        self.pose_cards: list[PoseCard] = []
        self._columns = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(SPACE_XL, SPACE_XL, SPACE_XL, SPACE_XL)
        root.setSpacing(SPACE_LG)

        root.addWidget(SectionHeader(
            "Poses", eyebrow=f"{len(pose_library)} in the library"))

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search poses")
        self.search_input.setFont(body_font(SIZE_BODY))
        self.search_input.addAction(
            icon("search", INK_MUTED), QLineEdit.ActionPosition.LeadingPosition)
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: transparent;
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: {SPACE_SM}px {SPACE_MD}px;
                color: {INK};
            }}
            QLineEdit:focus {{ border-color: {INK_MUTED}; }}
        """)
        self.search_input.textChanged.connect(self.rebuild)
        root.addWidget(self.search_input)

        chips_row = QHBoxLayout()
        chips_row.setContentsMargins(0, 0, 0, 0)
        chips_row.setSpacing(SPACE_SM)
        self.chip_group = QButtonGroup(self)
        self.chip_group.setExclusive(True)
        for category in available_categories(list(pose_library.values())):
            chip = Chip(category.title())
            chip.setProperty("category_value", category)
            if category == "all":
                chip.setChecked(True)
            self.chip_group.addButton(chip)
            chips_row.addWidget(chip)
        self.chip_group.buttonClicked.connect(lambda _: self.rebuild())
        chips_row.addStretch()
        root.addLayout(chips_row)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet(
            "QScrollArea { border: none; background-color: transparent; }")
        self.grid_container = QWidget()
        self.grid_container.setStyleSheet("background-color: transparent;")
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(SPACE_MD)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.grid_container)
        # stretch=1: the grid takes every pixel left after the header,
        # search and chips. This is the whole point of the split.
        root.addWidget(self.scroll, stretch=1)

        self.empty_state = EmptyState(
            "No poses match that.",
            "Try another word, or pick a different category.")
        self.empty_state.hide()
        root.addWidget(self.empty_state)

        # The viewport has no width until the first layout pass; without
        # this the column count would be computed from a zero-width widget.
        QTimer.singleShot(0, self.rebuild)

    # ---------- state ----------

    def current_category(self) -> str:
        checked = self.chip_group.checkedButton()
        if checked is None:
            return "all"
        return checked.property("category_value") or "all"

    def column_count(self) -> int:
        width = self.scroll.viewport().width()
        if width <= 0:
            return 1
        return max(1, width // POSE_CARD_MIN_WIDTH)

    def visible_pose_ids(self) -> list[str]:
        return [card.pose_id for card in self.pose_cards]

    # ---------- rendering ----------

    def rebuild(self) -> None:
        columns = self.column_count()
        for card in self.pose_cards:
            self.grid_layout.removeWidget(card)
            card.setParent(None)
            card.deleteLater()
        self.pose_cards = []

        matches = filter_poses(
            list(self.pose_library.values()),
            self.current_category(),
            self.search_input.text(),
        )

        if not matches:
            self.scroll.hide()
            self.empty_state.show()
            self._columns = columns
            return

        self.empty_state.hide()
        self.scroll.show()
        for index, pose in enumerate(matches):
            card = PoseCard(pose)
            card.pose_id = pose.pose_id
            card.chosen.connect(
                lambda pid=pose.pose_id: self.pose_chosen.emit(pid))
            self.grid_layout.addWidget(card, index // columns, index % columns)
            self.pose_cards.append(card)

        for column in range(columns):
            self.grid_layout.setColumnStretch(column, 1)
        for column in range(columns, self.grid_layout.columnCount()):
            self.grid_layout.setColumnStretch(column, 0)
        self._columns = columns

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Only rebuild when the column count actually changes; otherwise
        # every pixel of a window drag would rebuild 50 cards.
        if self.column_count() != self._columns:
            self.rebuild()
