import time
from datetime import datetime, timezone
from PySide6.QtWidgets import (QWidget, QLabel, QVBoxLayout, QHBoxLayout,
                               QPushButton, QFrame, QScrollArea)
from PySide6.QtCore import Qt, Signal
from common.components import SectionHeader, StatTile, EmptyState
from common.icons import set_button_icon, icon_pixmap
from common.theme import (
    BG, BORDER, INK, INK_SOFT, PANEL, INK_FAINT, ICON_SM,
    display_font, body_font, eyebrow_font, button_style,
    RADIUS_CARD, SIZE_H2, SIZE_BODY, SIZE_H4, SIZE_META, SIZE_TINY,
    FONT_MONO, FONT_BODY, FONT_DISPLAY,
    AMBER, SAGE, RADIUS_LG
)
from yoga.ui.yoga_mode_window import format_duration
from yoga.history.practice_log import (read_records, summarize, format_total_duration,
                                       format_relative_date, recent_records)
from yoga.history.streak import summarize_streak, local_practice_dates, streak_line

class HistoryWindow(QWidget):
    returned_to_menu = Signal()

    def __init__(self):
        super().__init__()
        self.initUI()
        
    def initUI(self):
        self.resize(900, 700)
        self.setMinimumSize(760, 560)
        self.setStyleSheet(f"background-color: {BG};")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(48, 40, 48, 32)
        main_layout.setSpacing(24)
        
        # a) Top bar
        top_bar = QWidget()
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(0, 0, 0, 0)
        
        self.back_btn = QPushButton("← Back to modes")
        self.back_btn.setStyleSheet(button_style(radius=RADIUS_LG))
        self.back_btn.clicked.connect(self.returned_to_menu.emit)
        top_layout.addWidget(self.back_btn)
        top_layout.addStretch()
        main_layout.addWidget(top_bar)
        
        # read_records is documented never to raise: a missing file returns
        # [] and a malformed line is skipped. A try/except here would only
        # hide a real error, which is how a missing import once shipped.
        records = read_records()

        if not records:
            empty_state = EmptyState(
                "No practice yet.",
                "Your sessions will appear here once you have held a pose.")
            main_layout.addWidget(empty_state, stretch=1)
            return

        now = datetime.now(timezone.utc)
        summary = summarize(records, now, days=7)
        recent = recent_records(records, 10)
        
        header_widget = QWidget()
        header_layout = QVBoxLayout(header_widget)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(4)
        
        heading = SectionHeader("Your practice", "LAST 7 DAYS")
        header_layout.addWidget(heading)
        
        streak_summary = summarize_streak(local_practice_dates(records), now.astimezone().date())
        s_lines = streak_line(streak_summary).split('\n')
        
        streak_tile = StatTile(s_lines[0], s_lines[1])
        spark_icon = QLabel()
        spark_icon.setPixmap(icon_pixmap("spark", AMBER, ICON_SM))
        streak_tile.layout().insertWidget(0, spark_icon, 0, Qt.AlignmentFlag.AlignLeft)
        
        header_layout.addSpacing(16)
        header_layout.addWidget(streak_tile)
        
        main_layout.addWidget(header_widget)
        
        # c) Three metric tiles
        tiles_layout = QHBoxLayout()
        tiles_layout.setSpacing(14)
        
        def create_tile(value_text: str, label_text: str) -> QFrame:
            tile = QFrame()
            tile.setStyleSheet(f"""
                QFrame {{
                    background-color: {PANEL};
                    border: 1{'px'} solid {BORDER};
                    border-radius: {RADIUS_CARD}px;
                }}
            """)
            t_layout = QVBoxLayout(tile)
            t_layout.setContentsMargins(18, 18, 18, 18)
            
            val = QLabel(value_text)
            val.setStyleSheet(f"color: {INK}; font-family: '{FONT_DISPLAY}'; font-size: {SIZE_H2}px; border: none; background: transparent;")
            
            lbl = QLabel(label_text)
            from common.theme import SIZE_TINY
            lbl.setFont(eyebrow_font(SIZE_TINY))
            lbl.setStyleSheet(f"color: {INK_FAINT}; border: none; background: transparent;")
            
            t_layout.addWidget(val)
            t_layout.addWidget(lbl)
            t_layout.addStretch()
            return tile
            
        tiles_layout.addWidget(create_tile(str(summary.session_count), "SESSIONS"), stretch=1)
        tiles_layout.addWidget(create_tile(format_total_duration(summary.total_held_seconds), "TIME PRACTISED"), stretch=1)
        tiles_layout.addWidget(create_tile(str(summary.days_practised), "DAYS PRACTISED"), stretch=1)
        
        main_layout.addLayout(tiles_layout)
        
        columns_layout = QHBoxLayout()
        columns_layout.setSpacing(40)
        
        # d) Best holds
        best_holds_container = QWidget()
        best_holds_layout = QVBoxLayout(best_holds_container)
        best_holds_layout.setContentsMargins(0, 0, 0, 0)
        best_holds_layout.setSpacing(12)
        
        best_heading = QLabel("Best holds")
        best_heading.setStyleSheet(f"color: {INK}; font-family: '{FONT_DISPLAY}'; font-size: {{SIZE_H4}}px; border: none;")
        best_holds_layout.addWidget(best_heading)
        
        poses_sorted = sorted(summary.per_pose.values(), key=lambda p: p["best_held_seconds"], reverse=True)
        for p in poses_sorted:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 12, 0, 12)
            
            name_lbl = QLabel(p["display_name"])
            name_lbl.setStyleSheet(f"color: {INK}; font-family: '{FONT_BODY}', sans-serif; font-size: {{SIZE_BODY}}px; border: none;")
            
            stats_lbl = QLabel(f"{format_duration(p['best_held_seconds'])} · {p['count']}x")
            stats_lbl.setStyleSheet(f"color: {INK_SOFT}; font-family: '{FONT_MONO}'; font-size: {{SIZE_META}}px; border: none;")
            
            row_layout.addWidget(name_lbl)
            row_layout.addStretch()
            row_layout.addWidget(stats_lbl)
            
            best_holds_layout.addWidget(row)
            
            divider = QFrame()
            divider.setFixedHeight(1)
            divider.setStyleSheet(f"background-color: {BORDER}; border: none;")
            best_holds_layout.addWidget(divider)
            
        best_holds_layout.addStretch()
        columns_layout.addWidget(best_holds_container, stretch=1)
        
        # e) Recent sessions
        recent_container = QWidget()
        recent_layout = QVBoxLayout(recent_container)
        recent_layout.setContentsMargins(0, 0, 0, 0)
        recent_layout.setSpacing(12)
        
        recent_heading = QLabel("Recent sessions")
        recent_heading.setStyleSheet(f"color: {INK}; font-family: '{FONT_DISPLAY}'; font-size: {{SIZE_H4}}px; border: none;")
        recent_layout.addWidget(recent_heading)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        
        recent_list = QWidget()
        recent_list.setStyleSheet("background-color: transparent;")
        recent_list_layout = QVBoxLayout(recent_list)
        recent_list_layout.setContentsMargins(0, 0, 0, 0)
        recent_list_layout.setSpacing(16)
        
        for rec in recent:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            
            left_col = QWidget()
            left_col_layout = QVBoxLayout(left_col)
            left_col_layout.setContentsMargins(0, 0, 0, 0)
            left_col_layout.setSpacing(2)
            
            name_lbl = QLabel(rec.display_name)
            name_lbl.setStyleSheet(f"color: {INK}; font-family: '{FONT_BODY}', sans-serif; font-size: {{SIZE_BODY}}px; border: none;")
            
            date_lbl = QLabel(format_relative_date(rec.timestamp, now))
            date_lbl.setStyleSheet(f"color: {INK_FAINT}; font-family: '{FONT_MONO}'; font-size: {{SIZE_TINY}}px; border: none;")
            
            left_col_layout.addWidget(name_lbl)
            left_col_layout.addWidget(date_lbl)
            
            dur_color = SAGE if rec.completed else INK_SOFT
            dur_lbl = QLabel(format_duration(rec.held_seconds))
            dur_lbl.setStyleSheet(f"color: {dur_color}; font-family: '{FONT_MONO}'; font-size: {{SIZE_META}}px; border: none;")
            dur_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            row_layout.addWidget(left_col)
            row_layout.addStretch()
            row_layout.addWidget(dur_lbl)
            
            recent_list_layout.addWidget(row)
            
        recent_list_layout.addStretch()
        scroll.setWidget(recent_list)
        recent_layout.addWidget(scroll, stretch=1)
        
        columns_layout.addWidget(recent_container, stretch=1)
        main_layout.addLayout(columns_layout, stretch=1)
