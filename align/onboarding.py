from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                               QLabel, QFrame, QGridLayout)
from PySide6.QtCore import Qt, Signal

from common.preferences import GOALS
from common.theme import (
    INK, INK_SOFT, PANEL, PANEL_LIFT, BORDER, AMBER,
    SIZE_TITLE, SIZE_H3, SIZE_SMALL, SPACE_MD,
    RADIUS_CARD, eyebrow_font, display_font, body_font
)
from common.components import Card

class GoalCard(Card):
    chosen = Signal(str)
    
    def __init__(self, goal):
        super().__init__(interactive=True)
        self.goal = goal
        self.setMinimumHeight(150)
        
        title_label = QLabel(goal.title)
        title_label.setFont(display_font(SIZE_H3))
        title_label.setStyleSheet(f"color: {INK}; border: none; background: transparent;")
        self.body.addWidget(title_label)
        
        blurb_label = QLabel(goal.blurb)
        blurb_label.setWordWrap(True)
        blurb_label.setFont(body_font(SIZE_SMALL))
        blurb_label.setStyleSheet(f"color: {INK_SOFT}; border: none; background: transparent;")
        blurb_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.body.addWidget(blurb_label, stretch=1)
        
        self.clicked.connect(lambda: self.chosen.emit(self.goal.key))


class GoalChooser(QWidget):
    goal_chosen = Signal(str)
    
    def __init__(self):
        super().__init__()
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(56, 48, 56, 40)
        layout.setSpacing(0)
        
        # Eyebrow
        eyebrow = QLabel("FIRST, ONE QUESTION")
        eyebrow.setFont(eyebrow_font())
        eyebrow.setStyleSheet(f"color: {INK_SOFT}; border: none;")
        layout.addWidget(eyebrow)
        
        # Heading
        heading = QLabel("What are you here for?")
        heading.setFont(display_font(SIZE_TITLE))
        heading.setStyleSheet(f"color: {INK}; border: none;")
        layout.addWidget(heading)
        
        # Subtitle
        sub = QLabel("This shapes what the app suggests. You can change it whenever you like.")
        sub.setFont(body_font())
        sub.setWordWrap(True)
        sub.setMaximumWidth(460)
        sub.setStyleSheet(f"color: {INK_SOFT}; border: none;")
        layout.addWidget(sub)
        
        # Grid of goal cards
        grid_layout = QGridLayout()
        grid_layout.setSpacing(SPACE_MD)
        
        # Dynamically place goals in a grid (2 columns max)
        cols = 2
        for i, goal in enumerate(GOALS):
            row = i // cols
            col = i % cols
            card = GoalCard(goal)
            card.chosen.connect(self.goal_chosen.emit)
            grid_layout.addWidget(card, row, col)
            grid_layout.setRowStretch(row, 1)
            grid_layout.setColumnStretch(col, 1)
            
        layout.addLayout(grid_layout)
        layout.addStretch(1)
