import time
from datetime import datetime, timezone
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QFrame
from PySide6.QtCore import Signal
from qfluentwidgets import (BodyLabel, CaptionLabel, CardWidget, SmoothScrollArea,
                            SubtitleLabel, TitleLabel)

from common.theme import SPACE_LG, SPACE_MD, SPACE_SM, SPACE_XL, SPACE_XS
from yoga.ui.yoga_mode_window import format_duration
from yoga.history.practice_log import (read_records, summarize, format_total_duration,
                                       format_relative_date, recent_records)
from yoga.history.streak import summarize_streak, local_practice_dates

class HistoryWindow(QWidget):
    returned_to_menu = Signal()

    def __init__(self):
        super().__init__()
        self.initUI()
        
    def initUI(self):
        self.resize(900, 700)
        self.setMinimumSize(760, 560)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(SPACE_XL, SPACE_XL, SPACE_XL, SPACE_XL)
        main_layout.setSpacing(SPACE_LG)

        # read_records is documented never to raise: a missing file returns
        # [] and a malformed line is skipped. A try/except here would only
        # hide a real error, which is how a missing import once shipped.
        records = read_records()

        heading = QVBoxLayout()
        heading.setSpacing(SPACE_XS)
        heading.addWidget(CaptionLabel("Practice log"))
        heading.addWidget(TitleLabel("Your practice"))
        main_layout.addLayout(heading)

        if not records:
            empty = CardWidget()
            empty_layout = QVBoxLayout(empty)
            empty_layout.setContentsMargins(SPACE_LG, SPACE_LG, SPACE_LG, SPACE_LG)
            empty_layout.addWidget(SubtitleLabel("No practice yet."))
            hint = BodyLabel("Your sessions will appear here once you have held a pose.")
            hint.setWordWrap(True)
            empty_layout.addWidget(hint)
            main_layout.addWidget(empty)
            main_layout.addStretch()
            return

        now = datetime.now(timezone.utc)
        summary = summarize(records, now, days=7)
        recent = recent_records(records, 10)
        streak_summary = summarize_streak(local_practice_dates(records), now.astimezone().date())

        def stat_card(value: str, caption: str) -> CardWidget:
            card = CardWidget()
            card.setFixedHeight(104)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(SPACE_LG, SPACE_MD, SPACE_LG, SPACE_MD)
            card_layout.setSpacing(SPACE_XS)
            card_layout.addWidget(TitleLabel(value))
            card_layout.addWidget(CaptionLabel(caption))
            return card

        tiles = QHBoxLayout()
        tiles.setSpacing(SPACE_MD)
        tiles.addWidget(stat_card(str(streak_summary.current_streak), "day streak"), stretch=1)
        tiles.addWidget(stat_card(str(summary.session_count), "sessions"), stretch=1)
        tiles.addWidget(stat_card(format_total_duration(summary.total_held_seconds), "time practised"), stretch=1)
        tiles.addWidget(stat_card(str(summary.days_practised), "days practised"), stretch=1)
        main_layout.addLayout(tiles)

        columns = QHBoxLayout()
        columns.setSpacing(SPACE_XL)

        best = CardWidget()
        best_layout = QVBoxLayout(best)
        best_layout.setContentsMargins(SPACE_LG, SPACE_LG, SPACE_LG, SPACE_LG)
        best_layout.setSpacing(SPACE_SM)
        best_layout.addWidget(SubtitleLabel("Best holds"))
        poses_sorted = sorted(summary.per_pose.values(), key=lambda p: p["best_held_seconds"], reverse=True)
        for p in poses_sorted:
            row = QHBoxLayout()
            row.addWidget(BodyLabel(p["display_name"]))
            row.addStretch()
            row.addWidget(CaptionLabel(f"{format_duration(p['best_held_seconds'])} · {p['count']}x"))
            best_layout.addLayout(row)
        best_layout.addStretch()
        columns.addWidget(best, stretch=1)

        recent_card = CardWidget()
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(SPACE_LG, SPACE_LG, SPACE_LG, SPACE_LG)
        recent_layout.setSpacing(SPACE_SM)
        recent_layout.addWidget(SubtitleLabel("Recent sessions"))

        scroll = SmoothScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        scroll.viewport().setStyleSheet("background: transparent;")
        recent_list = QWidget()
        recent_list.setStyleSheet("background: transparent;")
        recent_list_layout = QVBoxLayout(recent_list)
        recent_list_layout.setContentsMargins(0, 0, SPACE_MD, 0)
        recent_list_layout.setSpacing(SPACE_SM)
        for rec in recent:
            row = QHBoxLayout()
            left = QVBoxLayout()
            left.setSpacing(0)
            left.addWidget(BodyLabel(rec.display_name))
            left.addWidget(CaptionLabel(format_relative_date(rec.timestamp, now)))
            row.addLayout(left)
            row.addStretch()
            row.addWidget(CaptionLabel(format_duration(rec.held_seconds)))
            recent_list_layout.addLayout(row)
        recent_list_layout.addStretch()
        scroll.setWidget(recent_list)
        recent_layout.addWidget(scroll, stretch=1)
        columns.addWidget(recent_card, stretch=1)

        main_layout.addLayout(columns, stretch=1)
