import os
import sys
import cv2
import time
import math
import numpy as np
from typing import Optional
from PySide6.QtWidgets import (QWidget, QLabel, QVBoxLayout, QHBoxLayout,
                               QApplication, QPushButton, QFrame, QStackedWidget, QScrollArea,
                               QSizePolicy, QLineEdit, QButtonGroup, QGridLayout)
from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QImage, QPixmap, QKeyEvent, QFont, QFontMetrics
from PySide6.QtSvgWidgets import QSvgWidget

from yoga.orchestrator.yoga_engine import YogaSessionEngine, FrameStatus
from yoga.models.pose_definition import PoseDefinition
from yoga.poses.loader import VALID_CATEGORIES
from yoga.timing.hold_timer import HoldTimer
from yoga.voice.coach import VoiceCoach
from yoga.voice.throttle import SpeechThrottle

from common.paths import resource_path
from yoga.programmes.sequence import Sequence
from yoga.history.practice_log import read_records, PracticeRecord, append_record
from yoga.history.streak import summarize_streak, local_practice_dates, streak_line

SKELETON_CONNECTIONS = [
    ("left_shoulder", "right_shoulder"),
    ("left_shoulder", "left_elbow"), ("left_elbow", "left_wrist"),
    ("right_shoulder", "right_elbow"), ("right_elbow", "right_wrist"),
    ("left_shoulder", "left_hip"), ("right_shoulder", "right_hip"),
    ("left_hip", "right_hip"),
    ("left_hip", "left_knee"), ("left_knee", "left_ankle"),
    ("right_hip", "right_knee"), ("right_knee", "right_ankle"),
    ("left_ankle", "left_heel"), ("left_heel", "left_foot_index"),
    ("right_ankle", "right_heel"), ("right_heel", "right_foot_index"),
]

from common.theme import (
    FONT_MONO, FONT_BODY, FONT_DISPLAY, RADIUS_LG,
    BG, SURFACE_2, BORDER, INK, INK_SOFT, AMBER, SAGE_RGB, CLAY_RGB,
    NEUTRAL_BAR, PANEL_LIFT, INK_FAINT, SAGE, CLAY, SLATE, PANEL, ART_WELL,
    FONT_DISPLAY, FONT_BODY, FONT_MONO, SIZE_TITLE, SIZE_H1, SIZE_H2,
    SIZE_H3, SIZE_H4, SIZE_BODY, SIZE_SMALL, SIZE_META, SIZE_EYEBROW,
    SIZE_TINY, SPACE_XS, SPACE_SM, SPACE_MD, SPACE_LG, SPACE_XL, SPACE_XXL,
    RADIUS_SM, RADIUS_MD, RADIUS_CARD, RADIUS_PILL, eyebrow_font,
    display_font, body_font, button_style, card_style,
    CARD_HEIGHT_POSE, POSE_ART_HEIGHT, POSE_CARD_MIN_WIDTH
)
from common.components import (
    Card, SectionHeader, EmptyState, StatTile, Chip, Meter, GhostButton, PrimaryButton
)
from common.icons import icon, set_button_icon

def get_visible_connections(landmarks: dict) -> list[tuple[str, str]]:
    """Returns only connections where both landmarks are present."""
    return [(p1, p2) for p1, p2 in SKELETON_CONNECTIONS if p1 in landmarks and p2 in landmarks]

LANDMARK_GROUPS = {
    "left_ankle": "feet", "right_ankle": "feet",
    "left_heel": "feet", "right_heel": "feet",
    "left_foot_index": "feet", "right_foot_index": "feet",
    "left_knee": "knees", "right_knee": "knees",
    "left_hip": "hips", "right_hip": "hips", "mid_hip": "hips",
    "left_shoulder": "shoulders", "right_shoulder": "shoulders",
    "mid_shoulder": "shoulders",
    "left_elbow": "elbows", "right_elbow": "elbows",
    "left_wrist": "hands", "right_wrist": "hands",
    "nose": "face",
}

def humanize(name: str) -> str:
    return name.replace("_", " ")

def join_humanized(names: list[str]) -> str:
    humanized = [humanize(n) for n in names]
    if len(humanized) == 1:
        return humanized[0]
    return ", ".join(humanized[:-1]) + " and " + humanized[-1]

def friendly_missing_parts(missing: list[str]) -> str:
    """Collapse raw landmark names into body-part words, de-duplicated,
    in first-seen order. An unrecognised name falls back to its
    humanized form so nothing is ever silently dropped."""
    seen = set()
    parts = []
    for m in missing:
        part = LANDMARK_GROUPS.get(m, humanize(m))
        if part not in seen:
            seen.add(part)
            parts.append(part)
    return join_humanized(parts)

def format_reading(check_type: str, measured_value: float) -> str:
    if check_type in ("angle", "angle_horizontal"):
        return f"{measured_value:.0f}°"
    return ""

def lerp_hex(a: tuple, b: tuple, t: float) -> str:
    r = round(a[0] + (b[0] - a[0]) * t)
    g = round(a[1] + (b[1] - a[1]) * t)
    bl = round(a[2] + (b[2] - a[2]) * t)
    return f"#{r:02X}{g:02X}{bl:02X}"

def build_primary_line(result, pose_def) -> str:
    if result.status == FrameStatus.NO_POSE_SELECTED:
        return "Choose a pose to begin."
    if result.status == FrameStatus.NO_PERSON_DETECTED:
        if pose_def and getattr(pose_def, "setup_hint", None):
            return pose_def.setup_hint
        return "Step into frame to begin."
    if result.status == FrameStatus.MISSING_LANDMARKS:
        return f"Move back a little — I can't see your {friendly_missing_parts(result.missing_landmarks)}."
    failing = [c for c in result.check_results if not c.is_within_tolerance]
    if not failing:
        base_name = pose_def.display_name.split(" (")[0]
        return f"{base_name}. Hold steady."
    return failing[0].feedback_message or "Adjust your pose."

def compute_bar_color(result) -> str:
    if not result.check_results:
        return NEUTRAL_BAR
    passing = sum(1 for c in result.check_results if c.is_within_tolerance)
    ratio = passing / len(result.check_results)
    return lerp_hex(CLAY_RGB, SAGE_RGB, ratio)

def build_check_rows(result, pose_def) -> list[dict]:
    check_type_by_name = {c.name: c.check_type for c in pose_def.checks}
    label_by_name = {c.name: c.label for c in pose_def.checks}
    rows = []
    for cr in result.check_results:
        label = label_by_name.get(cr.check_name)
        if label is None:
            label = humanize(cr.check_name)
        rows.append({
            "label": label,
            "status": "pass" if cr.is_within_tolerance else "adjust",
            "reading": format_reading(check_type_by_name.get(cr.check_name, ""), cr.measured_value),
        })
    return rows

def resolve_reference_image_path(reference_image: str) -> Optional[str]:
    """Resolve a pose's reference_image to a real file, or None if there isn't
    one. Values in the pose library are relative to yoga/poses/, but an
    absolute or cwd-relative path is accepted as a fallback."""
    if not reference_image:
        return None
    candidate = str(resource_path("yoga", "poses", reference_image))
    if os.path.exists(candidate):
        return candidate
    if os.path.exists(reference_image):
        return reference_image
    return None


def format_duration(seconds: float) -> str:
    s = max(0, int(math.floor(seconds)))
    mins = s // 60
    secs = s % 60
    return f"{mins}:{secs:02d}"

def build_timer_line(elapsed: float, target: float, paused: bool, complete: bool) -> str:
    if complete:
        return f"Held {format_duration(target)}. Well done."
    if paused:
        return f"Hold {format_duration(elapsed)} / {format_duration(target)} — paused"
    return f"Hold {format_duration(elapsed)} / {format_duration(target)}"


def format_pose_meta(pose) -> str:
    """e.g. 'beginner · 0:30 · front view'"""
    view = "side view" if pose.camera_view == "side" else "front view"
    return f"{pose.difficulty} · {format_duration(pose.hold_seconds)} · {view}"

def pose_matches(pose, category: str, query: str) -> bool:
    """category 'all' matches everything. query is matched
    case-insensitively against display_name and category; an empty or
    whitespace-only query matches everything."""
    if category != "all" and getattr(pose, "category", "standing") != category:
        return False
    q = query.strip().lower()
    if not q:
        return True
    return q in pose.display_name.lower() or q in getattr(pose, "category", "standing").lower()

def filter_poses(poses: list, category: str, query: str) -> list:
    """Preserves the library's own ordering. Returns a list, never None."""
    return [p for p in poses if pose_matches(p, category, query)]

def available_categories(poses: list) -> list[str]:
    """['all'] followed by the categories actually present, in
    VALID_CATEGORIES order -- NOT alphabetical, and never a category with
    no poses in it, so no chip can return an empty grid."""
    present = {getattr(p, "category", "standing") for p in poses}
    return ["all"] + [c for c in VALID_CATEGORIES if c in present]

def get_initial_category(goal_key: str, available_cats: list[str]) -> str:
    if not goal_key:
        return "all"
    from common.preferences import goal_categories
    for gc in goal_categories(goal_key):
        if gc in available_cats:
            return gc
    return "all"



class PoseCard(Card):
    chosen = Signal()

    def __init__(self, pose):
        super().__init__(interactive=True)
        
        self.setFixedHeight(CARD_HEIGHT_POSE)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(0)
        
        # Art area
        art_area = QWidget()
        art_area.setFixedHeight(POSE_ART_HEIGHT)
        art_area.setStyleSheet(f"background-color: {ART_WELL}; border-bottom: 1{'px'} solid {BORDER}; border-top-left-radius: {RADIUS_MD}px; border-top-right-radius: {RADIUS_MD}px;")
        art_layout = QVBoxLayout(art_area)
        art_layout.setContentsMargins(0, 0, 0, 0)
        
        self.svg = QSvgWidget()
        path = resolve_reference_image_path(pose.reference_image)
        if path:
            self.svg.load(path)
            self.svg.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
            self.svg.renderer().setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatio)
            self.svg.setFixedHeight(POSE_ART_HEIGHT - SPACE_SM * 2)
            art_layout.addWidget(self.svg, alignment=Qt.AlignmentFlag.AlignCenter)
        else:
            art_layout.addStretch()
            
        self.body.addWidget(art_area)
        
        # Body area
        body_area = QWidget()
        body_layout = QVBoxLayout(body_area)
        body_layout.setContentsMargins(14, 14, 14, 14)
        body_layout.setSpacing(4)
        
        base_name = pose.display_name.split(" (")[0]
        title = QLabel(base_name)
        title.setWordWrap(True)
        title.setStyleSheet(f"color: {INK}; border: none;")
        title.setFont(display_font(SIZE_BODY))
        fm = title.fontMetrics()
        title.setFixedHeight(fm.lineSpacing() * 2)
        title.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        
        meta = QLabel(format_pose_meta(pose))
        meta.setWordWrap(True)
        meta.setStyleSheet(f"color: {INK_FAINT}; border: none;")
        meta.setFont(eyebrow_font(SIZE_TINY))
        
        body_layout.addWidget(title)
        body_layout.addWidget(meta)
        body_layout.addStretch()
        
        self.body.addWidget(body_area)
        
        self.clicked.connect(self.chosen.emit)

class YogaModeWindow(QWidget):
    # Emitted when the user leaves yoga mode entirely. The AlignApp shell
    # listens for this and brings the landing screen back; this window never
    # decides on its own what runs next.
    returned_to_menu = Signal()
    pose_completed = Signal(str)

    def __init__(self, pose_library: dict[str, PoseDefinition], extractor):
        super().__init__()
        self.pose_library = pose_library
        
        self.engine = YogaSessionEngine(pose_library, extractor)
        self.hold_timer = None
        self.check_row_widgets = []

        self.sequence: Optional[Sequence] = None
        self._completion_emitted = False
        self._transition_timer = QTimer(self)
        self._transition_timer.setSingleShot(True)
        self._transition_timer.timeout.connect(self._on_transition_timer)
        self.pose_completed.connect(self.on_pose_completed)

        self.cap = None

        from common.preferences import load_preferences, save_preferences
        from common.paths import resource_path
        from yoga.programmes.loader import load_programmes
        from yoga.programmes.progress import load_progress, resolve_programme, save_progress

        self.prefs = load_preferences()
        self.save_preferences = save_preferences

        self.programmes = load_programmes(str(resource_path("yoga", "programmes", "programmes.yaml")), pose_library)
        self.progress = load_progress()
        self.active_programme = resolve_programme(self.programmes, self.progress)
        self.save_progress = save_progress

        # Must exist before initUI(): initPracticePage() reads self.voice to
        # decide whether the voice button is usable.
        self.voice = VoiceCoach()
        self.throttle = SpeechThrottle()
        self.voice_enabled = self.prefs.voice_enabled

        self.initUI()
        
    def initUI(self):
        self.resize(1000, 760)
        self.setMinimumSize(760, 600)
        self.setStyleSheet(f"background-color: {BG};")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        self.stack = QStackedWidget(self)
        main_layout.addWidget(self.stack)
        
        # Page 0: Menu
        self.page_menu = QWidget()
        self.initMenuPage()
        self.stack.addWidget(self.page_menu)
        
        # Page 1: Practice
        self.page_practice = QWidget()
        self.initPracticePage()
        self.stack.addWidget(self.page_practice)
        
        self.stack.setCurrentIndex(0)

    def initMenuPage(self):
        layout = QVBoxLayout(self.page_menu)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(24)
        
        # No back button: Align navigates with its sidebar, and the old
        # "Back to modes" chooser no longer exists.
        records = read_records()

        from datetime import datetime, timezone
        from common.theme import ICON_SM
        from common.icons import icon_pixmap

        now = datetime.now(timezone.utc)
        summary = summarize_streak(local_practice_dates(records),
                                   now.astimezone().date())

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(SPACE_MD)
        spark = QLabel()
        spark.setPixmap(icon_pixmap("spark", AMBER, ICON_SM))
        spark.setStyleSheet("border: none;")
        header.addWidget(spark, 0, Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(SectionHeader("Your practice", eyebrow="align"), 1)
        layout.addLayout(header)

        # Three compact tiles rather than one full-width banner: the streak
        # is a number, and a number belongs in a StatTile.
        tiles = QHBoxLayout()
        tiles.setSpacing(SPACE_MD)
        tiles.addWidget(StatTile(str(summary.current_streak), "day streak",
                                 tone="accent" if summary.current_streak else "idle"))
        tiles.addWidget(StatTile(f"{summary.days_this_week}/7", "last 7 days"))
        tiles.addWidget(StatTile(str(summary.longest_streak), "best streak"))
        tiles.addStretch()
        layout.addLayout(tiles)

        self.prog_section = QWidget()
        prog_layout = QVBoxLayout(self.prog_section)
        prog_layout.setContentsMargins(0, 0, 0, 0)
        
        layout.addWidget(self.prog_section)
        self.refresh_programme_section()
        

    def _clear_prog_section(self):
        layout = self.prog_section.layout()
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)
                w.deleteLater()

    def refresh_programme_section(self):
        self._clear_prog_section()
        
        layout = self.prog_section.layout()
        
        from yoga.ui.programme_shelf import build_today_card, build_shelf_rows, TodayCard, ProgrammeShelf
        
        if self.active_programme:
            today_card = TodayCard(build_today_card(self.active_programme, self.progress, self.pose_library))
            today_card.start_requested.connect(self.start_today)
            today_card.change_requested.connect(self.handle_change_requested)
            layout.addWidget(today_card)
        else:
            prog_shelf = ProgrammeShelf(build_shelf_rows(self.programmes, getattr(self.prefs, "goal", None), self.progress))
            prog_shelf.programme_chosen.connect(self.choose_programme)
            layout.addWidget(prog_shelf)

    def handle_change_requested(self):
        self.active_programme = None
        self.refresh_programme_section()

    def choose_programme(self, pid: str):
        from yoga.programmes.progress import select_programme
        new_progress = select_programme(self.progress, pid)
        if self.save_progress(new_progress):
            self.progress = new_progress
            self.active_programme = self.programmes[pid]
            self.refresh_programme_section()
        else:
            self._clear_prog_section()
            layout = self.prog_section.layout()
            
            err = QLabel("Could not save your choice.")
            err.setStyleSheet(f"color: {CLAY}; border: none;")
            layout.addWidget(err)
            
            retry_btn = GhostButton("Try again")
            retry_btn.clicked.connect(self.refresh_programme_section)
            layout.addWidget(retry_btn)

    def start_today(self):
        from yoga.programmes.progress import next_day_index
        idx = next_day_index(self.active_programme, self.progress)
        if idx is not None and not self.active_programme.days[idx].is_rest:
            self.sequence = Sequence(idx, self.active_programme.days[idx].pose_ids)
            self.start_pose(self.sequence.current_pose_id)

    def initPracticePage(self):
        practice_layout = QVBoxLayout(self.page_practice)
        practice_layout.setContentsMargins(0, 0, 0, 0)
        practice_layout.setSpacing(0)
        
        # 3a) Top bar
        top_bar = QWidget()
        top_bar.setStyleSheet(f"border-bottom: 1{'px'} solid {BORDER};")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(16, 12, 16, 12)
        
        self.back_btn = QPushButton("← Back to poses")
        self.back_btn.setStyleSheet(button_style(radius=RADIUS_LG))
        self.back_btn.clicked.connect(self.stop_pose)
        
        self.skip_btn = GhostButton("Skip this pose")
        set_button_icon(self.skip_btn, "skip", INK_SOFT)
        self.skip_btn.clicked.connect(self.skip_pose)
        self.skip_btn.hide()
        
        self.timer_label = QLabel()
        self.timer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font_timer = QFont(FONT_MONO)
        font_timer.setPixelSize(SIZE_BODY)
        self.timer_label.setFont(font_timer)
        self.timer_label.setStyleSheet(f"color: {INK_SOFT}; border: none;")
        
        self.pose_eyebrow = QLabel()
        self.pose_eyebrow.setStyleSheet(f"color: {INK_SOFT}; border: none;")
        font_eyebrow = eyebrow_font(SIZE_META)
        self.pose_eyebrow.setFont(font_eyebrow)

        self.measurements_btn = QPushButton("Show measurements")
        self.measurements_btn.setStyleSheet(button_style(
            radius=RADIUS_LG,
            padding=f"{SPACE_XS}px {SPACE_SM}px",
            font_size=SIZE_EYEBROW
        ))
        self.show_measurements = self.prefs.show_measurements
        if self.show_measurements:
            self.measurements_btn.setText("Hide measurements")
        self.measurements_btn.clicked.connect(self.toggle_measurements)
        
        self.voice_btn = QPushButton("Voice on" if self.voice_enabled else "Voice off")
        self.voice_btn.setStyleSheet(button_style(
            radius=RADIUS_LG,
            padding=f"{SPACE_XS}px {SPACE_SM}px",
            font_size=SIZE_EYEBROW
        ))
        if not self.voice.available:
            self.voice_btn.setText("Voice unavailable")
            self.voice_btn.setEnabled(False)
        else:
            self.voice_btn.clicked.connect(self.toggle_voice)
            
        self.reposition_btn = QPushButton("Move camera")
        self.reposition_btn.setStyleSheet(button_style(radius=RADIUS_LG, color=AMBER, border=AMBER))
        set_button_icon(self.reposition_btn, "reposition", AMBER)
        self.reposition_btn.hide()
        
        top_layout.addWidget(self.back_btn)
        top_layout.addStretch()
        top_layout.addWidget(self.timer_label)
        top_layout.addStretch()
        top_layout.addWidget(self.reposition_btn)
        top_layout.addWidget(self.measurements_btn)
        top_layout.addWidget(self.voice_btn)
        top_layout.addWidget(self.skip_btn)
        top_layout.addWidget(self.pose_eyebrow)
        
        # 3b) Video label & Reference Image in a middle layout
        self.video_label = QLabel(self)
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet(f"background-color: {SURFACE_2}; border: none;")
        
        # A QSvgWidget rather than a QLabel+QPixmap: it rescales on resize, so
        # the illustration fills the panel regardless of when it is loaded.
        self.reference_svg = QSvgWidget()
        self.reference_svg.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.reference_panel = QWidget()
        self.reference_panel.setStyleSheet(
            f"background-color: {SURFACE_2}; border: none; border-right: 1{'px'} solid {BORDER};"
        )
        reference_layout = QVBoxLayout(self.reference_panel)
        reference_layout.setContentsMargins(24, 24, 24, 24)
        reference_layout.addWidget(self.reference_svg)

        middle_area = QWidget()
        middle_layout = QHBoxLayout(middle_area)
        middle_layout.setContentsMargins(0, 0, 0, 0)
        middle_layout.setSpacing(0)
        middle_layout.addWidget(self.reference_panel, stretch=1)
        middle_layout.addWidget(self.video_label, stretch=2)
        
        # 3c) Feedback panel
        self.feedback_panel = QWidget()
        feedback_layout = QHBoxLayout(self.feedback_panel)
        feedback_layout.setContentsMargins(0, 0, 0, 0)
        feedback_layout.setSpacing(0)
        
        self.align_bar = Meter()
        self.align_bar.setFixedWidth(8)
        
        body_area = QWidget()
        body_layout = QVBoxLayout(body_area)
        body_layout.setContentsMargins(24, 18, 24, 18)
        body_layout.setSpacing(16)
        
        self.primary_line = QLabel()
        self.primary_line.setWordWrap(True)
        self.primary_line.setStyleSheet(f"""
            color: {INK};
            font-family: "{FONT_DISPLAY}";
            font-size: {SIZE_H3}px;
            border: none;
        """)
        
        self.divider = QFrame()
        self.divider.setFixedHeight(1)
        self.divider.setStyleSheet(f"background-color: {BORDER}; border: none;")
        
        self.checks_container = QWidget()
        self.checks_layout = QVBoxLayout(self.checks_container)
        self.checks_layout.setContentsMargins(0, 0, 0, 0)
        self.checks_layout.setSpacing(8)
        
        body_layout.addWidget(self.primary_line)
        body_layout.addWidget(self.divider)
        body_layout.addWidget(self.checks_container)
        body_layout.addStretch()
        
        feedback_layout.addWidget(self.align_bar)
        feedback_layout.addWidget(body_area, stretch=1)
        
        practice_layout.addWidget(top_bar)
        practice_layout.addWidget(middle_area, stretch=1)
        practice_layout.addWidget(self.feedback_panel)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)

    def start_pose(self, pose_id: str):
        self._completion_emitted = False
        self.reposition_btn.hide()
        if self.sequence is not None:
            self.skip_btn.show()
        else:
            self.skip_btn.hide()
            
        self.engine.select_pose(pose_id)
        pose_def = self.pose_library[pose_id]
        
        self.pose_eyebrow.setText(pose_def.display_name.upper())
        self.hold_timer = HoldTimer(pose_def.hold_seconds)
        
        self.throttle.reset()
        if self.voice_enabled and self.voice.available and getattr(pose_def, "setup_hint", None):
            self.voice.say(pose_def.setup_hint)
        
        # Load the reference illustration. QSvgWidget rescales itself on every
        # resize, so this does not depend on the layout having settled -- a
        # QLabel+QPixmap here rendered at the label's pre-layout 100x30 default
        # and never grew.
        path = resolve_reference_image_path(pose_def.reference_image)
        if path:
            self.reference_svg.load(path)
            self.reference_svg.renderer().setAspectRatioMode(
                Qt.AspectRatioMode.KeepAspectRatio
            )
            self.reference_svg.setVisible(True)
        else:
            self.reference_svg.setVisible(False)
        
        # Rebuild checks UI
        for w in self.check_row_widgets:
            self.checks_layout.removeWidget(w["row_widget"])
            w["row_widget"].deleteLater()
        self.check_row_widgets = []
        
        for check in pose_def.checks:
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            
            indicator = QFrame()
            indicator.setFixedSize(8, 8)
            indicator.setStyleSheet(f"border-radius: {RADIUS_SM}px; background-color: {NEUTRAL_BAR}; border: none;")
            
            label = QLabel(humanize(check.name))
            label.setStyleSheet(f"""
                color: {INK};
                font-family: "{FONT_BODY}", sans-serif;
                font-size: {SIZE_BODY}px;
                border: none;
            """)
            
            reading = QLabel()
            reading.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            reading.setStyleSheet(f"""
                color: {INK_SOFT};
                font-family: "{FONT_MONO}";
                font-size: {SIZE_BODY}px;
                border: none;
            """)
            
            row_layout.addWidget(indicator)
            row_layout.addWidget(label)
            row_layout.addStretch()
            row_layout.addWidget(reading)
            
            self.checks_layout.addWidget(row_widget)
            self.check_row_widgets.append({
                "row_widget": row_widget,
                "indicator": indicator,
                "label": label,
                "reading": reading
            })
            
        if self.cap is None or not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)
            
        self.timer.start(50)
        self.stack.setCurrentIndex(1)
        
    def _finish_pose(self):
        self.timer.stop()

        if self.hold_timer is not None:
            try:
                now_mono = time.monotonic()
                elapsed = self.hold_timer.elapsed_at(now_mono)
                if elapsed >= 1.0:
                    from datetime import datetime, timezone
                    
                    active_pose_id = self.engine.active_pose_id
                    pose_def = self.pose_library.get(active_pose_id) if active_pose_id else None
                    display_name = pose_def.display_name if pose_def else "Unknown Pose"
                    target_seconds = pose_def.hold_seconds if pose_def else 0.0
                    completed = self.hold_timer.is_complete(now_mono)
                    
                    record = PracticeRecord(
                        timestamp=datetime.now(timezone.utc).isoformat(),
                        pose_id=active_pose_id or "unknown",
                        display_name=display_name,
                        held_seconds=elapsed,
                        target_seconds=target_seconds,
                        completed=completed
                    )
                    append_record(record)
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning(f"Failed to log practice session: {e}")
            finally:
                self.hold_timer = None

    def stop_pose(self):
        if self.sequence is not None:
            self.sequence = None
            self._transition_timer.stop()
        self._finish_pose()
        self.voice.stop()
        if self.cap is not None and self.cap.isOpened():
            self.cap.release()
            self.cap = None
        self.engine.clear_pose()
        self.stack.setCurrentIndex(0)

    def on_pose_completed(self, pose_id: str):
        if self.sequence is None:
            return
        self._finish_pose()
        self.skip_btn.hide()
        current = pose_id
        nxt = self.sequence.advance()
        if nxt:
            from yoga.programmes.sequence import transition_ms
            pose_def_nxt = self.pose_library.get(nxt)
            pose_def_curr = self.pose_library.get(current)
            display_name = pose_def_nxt.display_name if pose_def_nxt else "Unknown Pose"
            
            view_curr = pose_def_curr.camera_view if pose_def_curr else "front"
            view_nxt = pose_def_nxt.camera_view if pose_def_nxt else "front"
            
            t_ms = transition_ms(view_curr, view_nxt)
            
            if self.voice_enabled and self.voice.available:
                if view_curr != view_nxt:
                    self.voice.say(f"Next: {display_name}. Move your camera to the {view_nxt}.")
                else:
                    self.voice.say(f"Next: {display_name}")
            
            if view_curr != view_nxt:
                self.reposition_btn.show()
                
            self._transition_timer.start(t_ms)
        else:
            self._finish_day()
            
    def _on_transition_timer(self):
        if self.sequence is None:
            return
        nxt = self.sequence.current_pose_id
        if nxt:
            self.start_pose(nxt)

    def _finish_day_inner(self, day_index: int):
        from yoga.programmes.progress import mark_day_complete
        progress = mark_day_complete(self.progress, day_index)
        if self.save_progress(progress):
            self.progress = progress
            self.refresh_programme_section()
        else:
            self._clear_prog_section()
            layout = self.prog_section.layout()
            
            err = QLabel("Could not save your progress.")
            err.setStyleSheet(f"color: {CLAY}; border: none;")
            layout.addWidget(err)
            
            retry_btn = GhostButton("Try again")
            retry_btn.clicked.connect(lambda: self._finish_day_inner(day_index))
            layout.addWidget(retry_btn)

    def _finish_day(self):
        day_index = self.sequence.day_index
        self.stop_pose()
        self._finish_day_inner(day_index)

    def skip_pose(self):
        if self._transition_timer.isActive():
            return
        if self.sequence is None:
            return
        self.on_pose_completed(self.engine.active_pose_id)

    def toggle_voice(self):
        self.voice_enabled = not self.voice_enabled
        if self.voice_enabled:
            self.voice_btn.setText("Voice on")
        else:
            self.voice_btn.setText("Voice off")
            self.voice.stop()
            
        self.prefs.voice_enabled = self.voice_enabled
        try:
            self.save_preferences(self.prefs)
        except Exception:
            pass

    def toggle_measurements(self):
        self.show_measurements = not self.show_measurements
        self.measurements_btn.setText("Hide measurements" if self.show_measurements else "Show measurements")
        
        self.prefs.show_measurements = self.show_measurements
        try:
            self.save_preferences(self.prefs)
        except Exception:
            pass
        
        if not hasattr(self, "last_result") or not self.last_result:
            return
            
        active_pose_id = self.engine.active_pose_id
        pose_def = self.pose_library.get(active_pose_id) if active_pose_id else None
        if not pose_def:
            return
            
        if self.last_result.check_results:
            rows_data = build_check_rows(self.last_result, pose_def)
            for i, row_data in enumerate(rows_data):
                if i < len(self.check_row_widgets):
                    if self.show_measurements:
                        self.check_row_widgets[i]["reading"].setText(row_data["reading"])
                    else:
                        self.check_row_widgets[i]["reading"].setText("")

    def update_frame(self):
        if self.cap is None or not self.cap.isOpened():
            return
            
        ret, frame = self.cap.read()
        if not ret:
            return
            
        result = self.engine.process_frame(frame)
        self.last_result = result
        
        # Draw skeleton on unmirrored frame
        landmarks = result.landmarks
        if landmarks:
            h, w, _ = frame.shape
            
            # Determine color
            if result.status == FrameStatus.OK:
                if result.check_results and all(c.is_within_tolerance for c in result.check_results):
                    color = (SAGE_RGB[2], SAGE_RGB[1], SAGE_RGB[0]) # Sage in BGR
                else:
                    color = (CLAY_RGB[2], CLAY_RGB[1], CLAY_RGB[0]) # Clay in BGR
            else:
                color = (137, 150, 156) # INK_SOFT in BGR for neutral
            
            # Draw lines
            visible_connections = get_visible_connections(landmarks)
            for p1_name, p2_name in visible_connections:
                x1, y1 = landmarks[p1_name]
                x2, y2 = landmarks[p2_name]
                px1, py1 = int(x1 * w), int(y1 * h)
                px2, py2 = int(x2 * w), int(y2 * h)
                cv2.line(frame, (px1, py1), (px2, py2), color, 2)
            
            # Draw points
            for name, (x, y) in landmarks.items():
                px, py = int(x * w), int(y * h)
                cv2.circle(frame, (px, py), 5, color, -1)
                
        # Mirror and display
        mirrored_frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(mirrored_frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        
        img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(img)
        # scale keeping aspect ratio
        scaled_pixmap = pixmap.scaled(self.video_label.size(), Qt.AspectRatioMode.KeepAspectRatio)
        self.video_label.setPixmap(scaled_pixmap)
        
        # Update feedback UI
        active_pose_id = self.engine.active_pose_id
        pose_def = self.pose_library.get(active_pose_id) if active_pose_id else None
        
        if not pose_def:
            return
            
        # 1. Timer logic
        now = time.monotonic()
        is_holding = (result.status == FrameStatus.OK
                      and bool(result.check_results)
                      and all(c.is_within_tolerance for c in result.check_results))
        hold_timer = self.hold_timer
        if hold_timer is None:
            return
        hold_timer.update(is_holding, now)
        elapsed = hold_timer.elapsed_at(now)
        complete = hold_timer.is_complete(now)
        
        timer_text = build_timer_line(elapsed, hold_timer.hold_seconds, hold_timer.is_paused, complete)
        self.timer_label.setText(timer_text)
        if complete:
            sage_hex = f"#{SAGE_RGB[0]:02x}{SAGE_RGB[1]:02x}{SAGE_RGB[2]:02x}"
            self.timer_label.setStyleSheet(f"color: {sage_hex}; border: none;")
            if not self._completion_emitted:
                self._completion_emitted = True
                self.pose_completed.emit(self.engine.active_pose_id)
                return
        elif hold_timer.is_paused:
            self.timer_label.setStyleSheet(f"color: {INK_SOFT}; border: none;")
        else:
            self.timer_label.setStyleSheet(f"color: {INK}; border: none;")
        
        # 2. Update primary line
        if complete:
            line = f"Held {format_duration(hold_timer.hold_seconds)}. Well done."
            self.primary_line.setText(line)
        else:
            line = build_primary_line(result, pose_def)
            self.primary_line.setText(line)
            
        if self.voice_enabled and self.voice.available:
            if self.throttle.should_speak(line, now):
                self.voice.say(line)
                self.throttle.mark_spoken(line, now)
        
        # 3. Update align bar
        self.align_bar.set_value(result.align_score if hasattr(result, 'align_score') else 1.0, compute_bar_color(result))
        
        # 4. Update checks
        if not result.check_results:
            self.divider.setVisible(False)
            self.checks_container.setVisible(False)
        else:
            self.divider.setVisible(True)
            self.checks_container.setVisible(True)
            
            rows_data = build_check_rows(result, pose_def)
            for i, row_data in enumerate(rows_data):
                if i < len(self.check_row_widgets):
                    widgets = self.check_row_widgets[i]
                    
                    # indicator
                    sage_hex = f"#{SAGE_RGB[0]:02x}{SAGE_RGB[1]:02x}{SAGE_RGB[2]:02x}"
                    clay_hex = f"#{CLAY_RGB[0]:02x}{CLAY_RGB[1]:02x}{CLAY_RGB[2]:02x}"
                    bg_color = sage_hex if row_data["status"] == "pass" else clay_hex
                    widgets["indicator"].setStyleSheet(f"border-radius: {RADIUS_SM}px; background-color: {bg_color}; border: none;")
                    
                    # label
                    widgets["label"].setText(row_data["label"])
                    
                    # reading
                    if self.show_measurements:
                        widgets["reading"].setText(row_data["reading"])
                    else:
                        widgets["reading"].setText("")


    def resizeEvent(self, event):
        super().resizeEvent(event)
        # The pose grid moved to yoga/ui/pose_browser.py, which handles its
        # own reflow. Nothing on this window depends on width any more.

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Escape:
            if self.stack.currentIndex() == 1:
                self.stop_pose()
            else:
                self.returned_to_menu.emit()
        else:
            super().keyPressEvent(event)
            
    def closeEvent(self, event):
        self.voice.shutdown()
        if hasattr(self, 'cap') and self.cap is not None and self.cap.isOpened():
            self.cap.release()
            self.cap = None
        if hasattr(self, 'engine'):
            self.engine.close()
        event.accept()
