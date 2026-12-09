from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QGridLayout
from qfluentwidgets import BodyLabel, CaptionLabel, CardWidget, PushButton, SubtitleLabel, TitleLabel

from common.preferences import GOALS
from common.theme import SPACE_LG, SPACE_MD, SPACE_SM, SPACE_XL, SPACE_XS


class GoalCard(CardWidget):
    chosen = Signal(str)

    def __init__(self, goal):
        super().__init__()
        self.goal = goal
        self.setMinimumHeight(150)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACE_LG, SPACE_LG, SPACE_LG, SPACE_LG)
        layout.setSpacing(SPACE_SM)
        layout.addWidget(SubtitleLabel(goal.title))
        blurb = BodyLabel(goal.blurb)
        blurb.setWordWrap(True)
        layout.addWidget(blurb, stretch=1)
        choose = PushButton("Choose")
        choose.clicked.connect(lambda: self.chosen.emit(self.goal.key))
        layout.addWidget(choose, alignment=Qt.AlignmentFlag.AlignLeft)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.chosen.emit(self.goal.key)
        super().mouseReleaseEvent(event)


class GoalChooser(QWidget):
    goal_chosen = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Choose a goal")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACE_XL, SPACE_XL, SPACE_XL, SPACE_XL)
        layout.setSpacing(SPACE_XS)

        layout.addWidget(CaptionLabel("First, one question"))
        layout.addWidget(TitleLabel("What are you here for?"))
        sub = BodyLabel("This shapes what the app suggests. You can change it whenever you like.")
        sub.setWordWrap(True)
        layout.addWidget(sub)
        layout.addSpacing(SPACE_MD)

        grid = QGridLayout()
        grid.setSpacing(SPACE_MD)
        columns = 2
        for index, goal in enumerate(GOALS):
            card = GoalCard(goal)
            card.chosen.connect(self.goal_chosen.emit)
            grid.addWidget(card, index // columns, index % columns)
            grid.setRowStretch(index // columns, 1)
            grid.setColumnStretch(index % columns, 1)
        layout.addLayout(grid)
        layout.addStretch(1)
