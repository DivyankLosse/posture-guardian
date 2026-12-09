from typing import Optional
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout
from PySide6.QtCore import Qt, Signal
from qfluentwidgets import (CardWidget, SubtitleLabel, BodyLabel, CaptionLabel,
                            StrongBodyLabel, PushButton, PrimaryPushButton, FluentIcon)

from yoga.programmes.progress import next_day_index, days_completed, programmes_for_goal
from yoga.programmes.models import Programme, ProgrammeProgress

from common.theme import SPACE_SM, SPACE_MD, SPACE_LG, CARD_HEIGHT_PROGRAMME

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

class ProgrammeCard(CardWidget):
    chosen = Signal(str)

    def __init__(self, data: dict):
        super().__init__()
        self.programme_id = data["programme_id"]
        self.setFixedHeight(CARD_HEIGHT_PROGRAMME)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACE_LG, SPACE_LG, SPACE_LG, SPACE_LG)
        layout.setSpacing(SPACE_SM)

        layout.addWidget(CaptionLabel(data["progress_text"]))
        title = SubtitleLabel(data["title"])
        title.setWordWrap(True)
        layout.addWidget(title)
        blurb = BodyLabel(data["blurb"])
        blurb.setWordWrap(True)
        layout.addWidget(blurb)
        layout.addStretch()

        choose = PushButton("Choose")
        choose.clicked.connect(lambda: self.chosen.emit(self.programme_id))
        layout.addWidget(choose, alignment=Qt.AlignmentFlag.AlignLeft)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.chosen.emit(self.programme_id)
        super().mouseReleaseEvent(event)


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


class TodayCard(CardWidget):
    start_requested = Signal()
    change_requested = Signal()

    def __init__(self, data: dict):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACE_LG, SPACE_LG, SPACE_LG, SPACE_LG)
        layout.setSpacing(SPACE_MD)

        header = QHBoxLayout()
        header.addWidget(SubtitleLabel(data["programme_title"]))
        header.addStretch()
        header.addWidget(CaptionLabel(data["progress_text"]))
        layout.addLayout(header)

        change_btn = PushButton("Change programme")
        change_btn.clicked.connect(self.change_requested.emit)
        buttons = QHBoxLayout()
        buttons.addStretch()

        if data["is_finished"]:
            layout.addWidget(BodyLabel("Programme completed."))
            buttons.addWidget(change_btn)
        elif data["is_rest"]:
            layout.addWidget(StrongBodyLabel(data["day_label"]))
            layout.addWidget(BodyLabel("Rest day today."))
            buttons.addWidget(change_btn)
        else:
            layout.addWidget(StrongBodyLabel(data["day_label"]))
            poses = BodyLabel(" · ".join(data["pose_names"]))
            poses.setWordWrap(True)
            layout.addWidget(poses)
            start_btn = PrimaryPushButton("Start day", self, FluentIcon.PLAY)
            start_btn.clicked.connect(self.start_requested.emit)
            buttons.addWidget(change_btn)
            buttons.addWidget(start_btn)

        layout.addLayout(buttons)
