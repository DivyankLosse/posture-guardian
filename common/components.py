"""Shared Qt components for Poise and Align.

Every widget here draws its colours, sizes and spacing from common.theme.
Nothing in this file may contain a literal colour, pixel size or font name --
theme.py is the single source of truth and a test enforces it.

Design rules, translated from a border-led design system into Qt:
  - a 1px border does the work; there are no drop shadows
  - hover changes the BORDER colour only, never the fill
  - text has exactly three levels: INK, INK_SOFT, INK_MUTED
  - everything sits on a 4px spacing grid

A styled QFrame passes its border down to child labels, which is why every
child label below sets `border: none`. Leaving it out draws a box around
each line of text -- it looks like a rendering bug and is easy to miss.
"""

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from common.theme import (
    AMBER, BORDER, CLAY, INK, INK_FAINT, INK_MUTED, PANEL, PANEL_LIFT, SAGE,
    SLATE,
    RADIUS_CARD, RADIUS_MD, RADIUS_PILL, RADIUS_SM,
    SIZE_BODY, SIZE_EYEBROW, SIZE_H2, SIZE_H3, SIZE_SMALL, SIZE_TITLE,
    SPACE_LG, SPACE_MD, SPACE_SM, SPACE_XL, SPACE_XS,
    body_font, button_style, card_style, display_font, eyebrow_font,
)

# Padding strings are built from spacing tokens so buttons stay on the grid.
_PAD_BUTTON = f"{SPACE_SM}px {SPACE_LG}px"
_PAD_BADGE = f"{SPACE_XS}px {SPACE_SM}px"

_LABEL_RESET = "border: none; background: transparent;"

# Semantic tones. Deliberately separate from the accent colour: "needs
# attention" must never read as "this is interactive".
TONES = {
    "neutral": INK_MUTED,
    "good": SAGE,
    "attention": CLAY,
    "idle": SLATE,
    "accent": AMBER,
}


def _label(text: str, font, colour: str, wrap: bool = False) -> QLabel:
    """A label that will not inherit its parent frame's border."""
    lab = QLabel(text)
    lab.setFont(font)
    lab.setStyleSheet(f"color: {colour}; {_LABEL_RESET}")
    lab.setWordWrap(wrap)
    return lab


class Divider(QFrame):
    """A 1px rule. Used to separate content, never to decorate."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedHeight(1)
        self.setStyleSheet(f"background-color: {BORDER}; border: none;")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)


class PrimaryButton(QPushButton):
    """The one action on a screen that matters. At most one per view."""

    def __init__(self, text: str, parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self.setStyleSheet(button_style(
            border=AMBER, hover_border=AMBER, color=INK,
            radius=RADIUS_MD, padding=_PAD_BUTTON, font_size=SIZE_BODY,
        ))
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class GhostButton(QPushButton):
    """Secondary action. Present, but not competing with the primary."""

    def __init__(self, text: str, parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self.setStyleSheet(button_style(
            border=BORDER, hover_border=AMBER, color=INK_MUTED,
            radius=RADIUS_MD, padding=_PAD_BUTTON, font_size=SIZE_BODY,
        ))
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class Badge(QLabel):
    """A small status pill in one of the semantic tones."""

    def __init__(self, text: str, tone: str = "neutral",
                 parent: Optional[QWidget] = None):
        super().__init__(text.upper(), parent)
        colour = TONES.get(tone, INK_MUTED)
        self.setFont(eyebrow_font(SIZE_EYEBROW))
        self.setStyleSheet(
            f"color: {colour};"
            f"border: 1px solid {colour};"
            f"border-radius: {RADIUS_PILL}px;"
            f"padding: {_PAD_BADGE};"
            "background: transparent;"
        )
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)


class Card(QFrame):
    """A bordered container. Pass interactive=True for a hover border and a
    clicked signal; leave it off for plain content grouping.

    Each instance gets a unique objectName because Qt stylesheet selectors
    are global -- styling `QFrame` alone would repaint every frame in the app.
    """

    clicked = Signal()

    _counter = 0

    def __init__(self, interactive: bool = False,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        Card._counter += 1
        name = f"card{Card._counter}"
        self.setObjectName(name)
        self._interactive = interactive

        style = card_style(name, background=PANEL, border=BORDER,
                           radius=RADIUS_CARD)
        if interactive:
            style += (
                f"QFrame#{name}:hover {{ border-color: {AMBER};"
                f" background-color: {PANEL_LIFT}; }}"
            )
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(style)

        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(SPACE_LG, SPACE_LG, SPACE_LG, SPACE_LG)
        self.body.setSpacing(SPACE_MD)

    def mousePressEvent(self, event):
        if self._interactive and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class SectionHeader(QWidget):
    """Eyebrow, title, and an optional action on the right. Gives every
    screen the same vertical rhythm without each one reinventing it."""

    def __init__(self, title: str, eyebrow: str = "",
                 action: Optional[QPushButton] = None,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(SPACE_XS)

        if eyebrow:
            outer.addWidget(_label(eyebrow.upper(), eyebrow_font(), INK_MUTED))

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(SPACE_MD)
        row.addWidget(_label(title, display_font(SIZE_H2), INK))
        row.addStretch()
        if action is not None:
            row.addWidget(action)
        outer.addLayout(row)


class StatTile(QFrame):
    """One number and what it means. Used for streaks and history totals."""

    _counter = 0

    def __init__(self, value: str, label: str, tone: str = "neutral",
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        StatTile._counter += 1
        name = f"stat{StatTile._counter}"
        self.setObjectName(name)
        self.setStyleSheet(card_style(name, background=PANEL, border=BORDER,
                                      radius=RADIUS_CARD))

        # Fixed vertically: in a column layout a tile would otherwise stretch
        # to fill the height and read as an empty panel with a number in it.
        self.setSizePolicy(QSizePolicy.Policy.Preferred,
                           QSizePolicy.Policy.Fixed)

        colour = TONES.get(tone, INK)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACE_LG, SPACE_LG, SPACE_LG, SPACE_LG)
        layout.setSpacing(SPACE_XS)
        layout.addWidget(_label(value, display_font(SIZE_TITLE), colour))
        layout.addWidget(_label(label, body_font(SIZE_SMALL), INK_MUTED, wrap=True))


class Meter(QFrame):
    """A thin horizontal fill, 0.0 to 1.0. The hold timer and the alignment
    bar both want this. Colour is caller-chosen so the semantic tones stay
    meaningful."""

    def __init__(self, height: int = SPACE_XS,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._value = 0.0
        self._colour = SAGE

        self._track = QHBoxLayout(self)
        self._track.setContentsMargins(0, 0, 0, 0)
        self._track.setSpacing(0)
        self._fill = QFrame()
        self._rest = QFrame()
        self._rest.setStyleSheet(
            f"background-color: {SLATE}; border-radius: {RADIUS_SM}px;")
        self._track.addWidget(self._fill, 0)
        self._track.addWidget(self._rest, 1)
        self._paint_fill()
        self.set_value(0.0)

    def _paint_fill(self) -> None:
        self._fill.setStyleSheet(
            f"background-color: {self._colour}; border-radius: {RADIUS_SM}px;")

    def set_value(self, value: float, colour: Optional[str] = None) -> None:
        """value is clamped to 0..1. Anything outside that range is a caller
        bug, but a clamped bar beats a crashed practice session."""
        self._value = max(0.0, min(1.0, value))
        if colour is not None and colour != self._colour:
            self._colour = colour
            self._paint_fill()
        filled = int(round(self._value * 1000))
        self._track.setStretch(0, filled)
        self._track.setStretch(1, 1000 - filled)

    def value(self) -> float:
        return self._value


class EmptyState(QWidget):
    """Shown when a list has nothing in it. Never scolds; always offers the
    next step. An empty practice history is a beginning, not a failure."""

    def __init__(self, headline: str, body: str = "",
                 action: Optional[QPushButton] = None,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACE_XL, SPACE_XL, SPACE_XL, SPACE_XL)
        layout.setSpacing(SPACE_SM)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        head = _label(headline, display_font(SIZE_H3), INK, wrap=True)
        head.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(head)

        if body:
            sub = _label(body, body_font(SIZE_BODY), INK_MUTED, wrap=True)
            sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(sub)

        if action is not None:
            row = QHBoxLayout()
            row.addStretch()
            row.addWidget(action)
            row.addStretch()
            layout.addLayout(row)


class Chip(QPushButton):
    """A checkable filter pill. Used for pose categories."""

    def __init__(self, text: str, parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFont(body_font(SIZE_SMALL))
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {BORDER};
                color: {INK_MUTED};
                border-radius: {RADIUS_PILL}px;
                padding: {_PAD_BADGE};
            }}
            QPushButton:hover {{ border-color: {INK_FAINT}; }}
            QPushButton:checked {{
                border-color: {AMBER};
                color: {INK};
            }}
        """)


__all__ = [
    "TONES", "Badge", "Card", "Chip", "Divider", "EmptyState", "GhostButton",
    "Meter", "PrimaryButton", "SectionHeader", "StatTile",
]
