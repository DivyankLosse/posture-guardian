from typing import Optional
from PySide6.QtWidgets import (QWidget, QLabel, QVBoxLayout, QHBoxLayout, 
                               QPushButton, QFrame, QSizePolicy)
from PySide6.QtCore import Qt, Signal

from yoga.programmes.progress import next_day_index, days_completed, programmes_for_goal
from yoga.programmes.models import Programme, ProgrammeProgress

from common.theme import (
    SURFACE_2, BORDER, INK, INK_SOFT, AMBER, INK_FAINT,
    SIZE_H3, SIZE_H4, SIZE_BODY, SIZE_SMALL,
    SPACE_XS, SPACE_SM, SPACE_MD, SPACE_LG,
    RADIUS_MD, RADIUS_CARD, eyebrow_font,
    display_font, body_font, card_style, CARD_HEIGHT_PROGRAMME
)
from common.components import Card, GhostButton, PrimaryButton
from common.icons import set_button_icon

def build_today_card(programme: Programme, progress: ProgrammeProgress, pose_library: dict) -> dict:
    idx = next_day_index(programme, progress)
    total_days = len(programme.days)
    is_finished = idx is None
    
    if is_finished:
        return {
            "programme_title": programme.title,
            "day_label": "",
            "day_number": total_days,
            "total_days": total_days,
            "pose_names": [],
            "progress_text": f"Completed {total_days} days",
            "is_rest": False,
            "is_finished": True,
        }
    
    day = programme.days[idx]
    is_rest = day.is_rest
    pose_names = [pose_library[pid].display_name for pid in day.pose_ids if pid in pose_library]
    
    return {
        "programme_title": programme.title,
        "day_label": day.label,
        "day_number": idx + 1,
        "total_days": total_days,
        "pose_names": pose_names,
        "progress_text": f"Day {idx + 1} of {total_days}",
        "is_rest": is_rest,
        "is_finished": False,
    }

def build_shelf_rows(programmes: dict[str, Programme], goal: Optional[str], progress: ProgrammeProgress) -> list[dict]:
    rows = []
    for prog in programmes_for_goal(programmes, goal):
        is_active = prog.programme_id == progress.programme_id
        day_count = len(prog.days)
        if is_active:
            completed = days_completed(prog, progress)
            if completed == day_count:
                progress_text = "Completed"
            else:
                progress_text = f"Day {completed + 1} of {day_count}"
        else:
            progress_text = f"{day_count} days"
            
        rows.append({
            "programme_id": prog.programme_id,
            "title": prog.title,
            "blurb": prog.blurb,
            "day_count": day_count,
            "is_active": is_active,
            "progress_text": progress_text
        })
    return rows

class ProgrammeCard(Card):
    chosen = Signal(str)
    
    def __init__(self, data: dict):
        super().__init__(interactive=True)
        self.programme_id = data["programme_id"]
        
        self.setFixedHeight(CARD_HEIGHT_PROGRAMME)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        
        title = QLabel(data["title"])
        title.setWordWrap(True)
        title.setFont(display_font(SIZE_H4))
        title.setStyleSheet(f"color: {INK}; border: none;")
        
        blurb = QLabel(data["blurb"])
        blurb.setWordWrap(True)
        blurb.setFont(body_font(SIZE_SMALL))
        blurb.setStyleSheet(f"color: {INK_SOFT}; border: none;")
        
        meta = QLabel(data["progress_text"])
        meta.setFont(eyebrow_font())
        if data["is_active"]:
            meta.setStyleSheet(f"color: {AMBER}; border: none;")
        else:
            meta.setStyleSheet(f"color: {INK_FAINT}; border: none;")
            
        self.body.addWidget(meta)
        self.body.addWidget(title)
        self.body.addWidget(blurb)
        self.body.addStretch()
        
        self.clicked.connect(lambda: self.chosen.emit(self.programme_id))

class ProgrammeShelf(QWidget):
    programme_chosen = Signal(str)
    
    def __init__(self, rows: list[dict]):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACE_LG)
        
        for row in rows:
            card = ProgrammeCard(row)
            card.chosen.connect(self.programme_chosen.emit)
            layout.addWidget(card, stretch=1)
            
        # fill remaining space if fewer than 3 items
        for _ in range(3 - len(rows)):
            layout.addStretch(1)

class TodayCard(QFrame):
    start_requested = Signal()
    change_requested = Signal()
    
    def __init__(self, data: dict):
        super().__init__()
        self.setStyleSheet(card_style("todayCard", background=SURFACE_2, border=BORDER, radius=RADIUS_CARD))
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACE_LG, SPACE_LG, SPACE_LG, SPACE_LG)
        layout.setSpacing(SPACE_MD)
        
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        prog_title = QLabel(data["programme_title"])
        prog_title.setFont(display_font(SIZE_H3))
        prog_title.setStyleSheet(f"color: {INK}; border: none;")
        
        meta = QLabel(data["progress_text"])
        meta.setFont(eyebrow_font())
        meta.setStyleSheet(f"color: {INK_SOFT}; border: none;")
        
        header_layout.addWidget(prog_title)
        header_layout.addStretch()
        header_layout.addWidget(meta)
        
        layout.addLayout(header_layout)
        
        if data["is_finished"]:
            msg = QLabel("Programme completed.")
            msg.setFont(body_font(SIZE_BODY))
            msg.setStyleSheet(f"color: {INK_SOFT}; border: none;")
            layout.addWidget(msg)
            
            btn_layout = QHBoxLayout()
            change_btn = GhostButton("Change programme")
            change_btn.clicked.connect(self.change_requested.emit)
            btn_layout.addStretch()
            btn_layout.addWidget(change_btn)
            layout.addLayout(btn_layout)
            return

        day_layout = QHBoxLayout()
        day_layout.setContentsMargins(0, 0, 0, 0)
        day_layout.setSpacing(SPACE_SM)
        
        from common.icons import icon_pixmap
        from common.theme import ICON_SM
        day_icon = QLabel()
        day_icon.setPixmap(icon_pixmap("calendar", INK_SOFT, ICON_SM))
        day_layout.addWidget(day_icon)
        
        day_label = QLabel(data["day_label"])
        day_label.setFont(body_font(SIZE_BODY))
        day_label.setStyleSheet(f"color: {INK}; border: none;")
        day_layout.addWidget(day_label)
        day_layout.addStretch()
        layout.addLayout(day_layout)
        
        if data["is_rest"]:
            rest_layout = QHBoxLayout()
            rest_layout.setContentsMargins(0, 0, 0, 0)
            rest_layout.setSpacing(SPACE_SM)
            
            rest_icon = QLabel()
            rest_icon.setPixmap(icon_pixmap("rest", INK_SOFT, ICON_SM))
            rest_layout.addWidget(rest_icon)
            
            msg = QLabel("Rest day today.")
            msg.setFont(body_font(SIZE_BODY))
            msg.setStyleSheet(f"color: {INK_SOFT}; border: none;")
            rest_layout.addWidget(msg)
            rest_layout.addStretch()
            layout.addLayout(rest_layout)
            
            btn_layout = QHBoxLayout()
            change_btn = GhostButton("Change programme")
            change_btn.clicked.connect(self.change_requested.emit)
            
            btn_layout.addStretch()
            btn_layout.addWidget(change_btn)
        else:
            poses_str = " · ".join(data["pose_names"])
            poses_label = QLabel(poses_str)
            poses_label.setFont(body_font(SIZE_SMALL))
            poses_label.setStyleSheet(f"color: {INK_SOFT}; border: none;")
            poses_label.setWordWrap(True)
            layout.addWidget(poses_label)
            
            btn_layout = QHBoxLayout()
            
            change_btn = GhostButton("Change programme")
            change_btn.clicked.connect(self.change_requested.emit)
            
            start_btn = PrimaryButton("Start Day")
            set_button_icon(start_btn, "play", INK)
            start_btn.clicked.connect(self.start_requested.emit)
            
            btn_layout.addStretch()
            btn_layout.addWidget(change_btn)
            btn_layout.addWidget(start_btn)
            
        layout.addLayout(btn_layout)
