import sys
import json
import os
import time
import cv2
import random
from pathlib import Path

# Add project root to sys.path so we can import src
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from PySide6.QtWidgets import QApplication, QWidget, QMenu, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, QPoint, QRect, QTimer, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QAction, QPainterPath, QPen, QBrush, QImage

from common.theme import BG, BORDER, INK, INK_SOFT, AMBER, PANEL, PANEL_LIFT, SAGE, CLAY, SLATE, FONT_DISPLAY, FONT_BODY, SIZE_H4, SIZE_META

from src.orchestrator.engine import PostureGuardianEngine, EngineState

from common.paths import resource_path, poise_data_path
POSITION_FILE = poise_data_path("widget_position.json")

from typing import Optional

SARCASTIC_MESSAGES = {
    "lateral_head_tilt": [
        "Your head's doing its own thing over there.",
        "Tilting like you're trying to read a sideways book. Straighten up.",
        "Is your neck broken, or are you just admiring your shoulder?"
    ],
    "shoulder_tilt": [
        "One shoulder's winning the race. Even them out.",
        "You're leaning like a ship taking on water.",
        "Shrugging one shoulder won't make the bug go away."
    ],
    "trunk_lean": [
        "Your spine filed a complaint.",
        "Leaning tower of you. Impressive, but not great.",
        "Sitting straight is optional, but back pain isn't."
    ],
    "forward_head": [
        "Your neck is not a periscope. Pull it back.",
        "Turtle mode activated. Retract.",
        "The screen won't run away. Bring your head back."
    ],
    "slouch": [
        "Still slouching? Bold strategy.",
        "That's not a chair, that's a crime scene.",
        "Sit up. Your future chiropractor thanks you in advance.",
        "You look like a melted candle. Re-solidify."
    ],
}
DEFAULT_SARCASTIC = ["Your posture called. It's not happy."]

ALERT_SECONDS = 30 # Must match config/config.yaml time threshold

def widget_status_text(state: str, deviation: Optional[str]) -> tuple[str, str]:
    if state == "learning":
        return ("Learning how you sit", "Sit the way you normally do for a few seconds.")
    elif state == "good":
        return ("Sitting well", "I'll speak up if that changes.")
    elif state in ("slipping", "alerting"):
        phrases = {
            "lateral_head_tilt": "Your head is tilted to one side",
            "shoulder_tilt": "One shoulder is higher than the other",
            "trunk_lean": "You're leaning to one side",
            "forward_head": "Your head has drifted forward",
            "slouch": "You're slouching"
        }
        phrase = phrases.get(deviation, "Your posture has slipped")
        
        if state == "slipping":
            return (phrase, "Straighten up in the next few seconds and nothing happens.")
        else:
            return (phrase, "This has been going on a while now.")
    elif state == "paused":
        return ("Paused", "I'm not watching right now.")
    elif state == "cant_see":
        return ("I can't see you", "Move back into view of the camera.")
    else:
        # Deliberately calm and jargon-free: an unexpected internal state is
        # not the user's problem and should never look like an error to them.
        return ("Watching your posture", "I'll let you know if something needs fixing.")

class SharedCameraAdapter:
    """
    Duck-types the src.capture.camera.CameraCapture interface.
    Instead of opening a hardware camera handle, it stores a frame
    pushed by the widget, and yields it when read_frame() is called.
    """
    def __init__(self):
        self.current_frame = None

    def set_current_frame(self, frame):
        self.current_frame = frame

    def open(self):
        pass # No-op, managed by widget

    def read_frame(self):
        return self.current_frame

    def release(self):
        pass # No-op, managed by widget


class PostureWidget(QWidget):
    returned_to_menu = Signal()

    def __init__(self):
        super().__init__()
        self.old_pos = None
        self.mood_state = "learning"
        self.first_deviation_time = None
        self.learning_angle = 0
        self.active_alerts = set()
        self.current_deviation = None
        # Control state, kept separate from mood_state (which is display only).
        # Gating the frame loop on mood_state deadlocks: resuming restarts the
        # timer but leaves mood_state == "paused", so every tick returns early.
        self.paused = False
        self.cap = None
        self.current_frame = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        
        self.initUI()
        self.initEngine()
        
    def start(self):
        """Explicitly grab the camera and start processing frames."""
        self.cap = cv2.VideoCapture(0)
        self.timer.start(50) # ~20 fps
        
    def initUI(self):
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFixedSize(120, 120)
        
        self.load_position()
        
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
        
        # Hover panel setup
        self.hover_panel = QWidget()
        self.hover_panel.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.hover_panel.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        panel_layout = QVBoxLayout(self.hover_panel)
        panel_layout.setContentsMargins(16, 16, 16, 16)
        
        bg_frame = QWidget()
        bg_frame.setStyleSheet(f"background-color: {PANEL}; border: 1{'px'} solid {BORDER}; border-radius: 16{'px'};")
        
        inner_layout = QVBoxLayout(bg_frame)
        inner_layout.setContentsMargins(16, 16, 16, 16)
        
        self.hover_headline = QLabel()
        self.hover_headline.setStyleSheet(f"color: {INK}; font-family: '{FONT_DISPLAY}'; font-size: {SIZE_H4}px; border: none;")
        
        self.hover_subline = QLabel()
        self.hover_subline.setWordWrap(True)
        self.hover_subline.setStyleSheet(f"color: {INK_SOFT}; font-family: '{FONT_BODY}', sans-serif; font-size: {SIZE_META}px; border: none;")
        
        inner_layout.addWidget(self.hover_headline)
        inner_layout.addWidget(self.hover_subline)
        panel_layout.addWidget(bg_frame)
        self.hover_panel.setMaximumWidth(300)
        
        def hover_leave(event):
            from PySide6.QtGui import QCursor
            if not self.geometry().contains(self.mapFromGlobal(QCursor.pos())):
                self.hover_panel.hide()
            QWidget.leaveEvent(self.hover_panel, event)
        self.hover_panel.leaveEvent = hover_leave
        
    def initEngine(self):
        self.shared_adapter = SharedCameraAdapter()
        
        config_path = str(resource_path("config", "config.yaml"))
        model_path = str(resource_path("models", "pose_landmarker_lite.task"))
        session_output = str(poise_data_path("session_stats.json"))
        
        self.engine = PostureGuardianEngine(
            config_path=config_path,
            model_path=model_path,
            session_output_path=session_output,
            camera_capture=self.shared_adapter
        )
        
        self.engine.register_alert_callback(self.on_alert)
        self.engine.start_calibration()
        
    def update_frame(self):
        if self.paused:
            return
            
        if self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                self.shared_adapter.set_current_frame(frame)
                
                h, w = frame.shape[:2]
                sz = min(w, h)
                x = (w - sz) // 2
                y = (h - sz) // 2
                cropped = frame[y:y+sz, x:x+sz]
                flipped = cv2.flip(cropped, 1)
                rgb = cv2.cvtColor(flipped, cv2.COLOR_BGR2RGB)
                
                # .copy() is required: the QImage otherwise points at the numpy
                # buffer, which is freed on the next loop iteration. The copy
                # happens while `rgb` is still referenced here, so no extra
                # reference needs to be held beyond this statement.
                img = QImage(rgb.data, sz, sz, sz * 3, QImage.Format.Format_RGB888).copy()
                ratio = self.devicePixelRatioF()
                target = int(self.width() * ratio)
                img = img.scaled(target, target,
                                 Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
                img.setDevicePixelRatio(ratio)
                self.current_frame = img

                
                timestamp = time.time()
                engine_state = self.engine.process_frame(timestamp)
                
                if engine_state:
                    state = engine_state.get("state")
                    error = engine_state.get("error")
                    
                    if error in ("camera_read_failed", "camera_unresponsive"):
                        self.mood_state = "cant_see"
                        print(f"Engine camera error: {error}")
                    elif state == EngineState.IDLE:
                        self.mood_state = "cant_see"
                    elif state == EngineState.CALIBRATING:
                        self.mood_state = "learning"
                    elif state == EngineState.RUNNING:
                        if engine_state.get("tracking_lost"):
                            self.mood_state = "cant_see"
                        else:
                            scores = engine_state.get("scores", {})
                            
                            currently_flagged = {dev_type for dev_type, score in scores.items() if score.is_flagged}
                            self.active_alerts &= currently_flagged

                            # Remember what is currently wrong so the hover panel
                            # can name it. active_alerts only fills once an alert
                            # has actually fired, which is far too late to be
                            # useful while the user is still drifting.
                            self.current_deviation = sorted(currently_flagged)[0] if currently_flagged else None

                            is_bad = len(self.active_alerts) > 0
                            is_warning = any(score.is_flagged for score in scores.values())

                            if is_bad:
                                self.mood_state = "alerting"
                            elif is_warning:
                                self.mood_state = "slipping"
                                if self.first_deviation_time is None:
                                    self.first_deviation_time = time.time()
                            else:
                                self.mood_state = "good"
                                self.first_deviation_time = None
                                
                if self.mood_state == "learning":
                    self.learning_angle = (self.learning_angle + 5) % 360
                    
                self.update()

    def on_alert(self, event):
        """Handle PostureAlertEvent triggered by engine."""
        messages = SARCASTIC_MESSAGES.get(event.deviation_type, DEFAULT_SARCASTIC)
        msg = random.choice(messages)
        
        print(f"ALERT [{event.deviation_type}]: {msg}")
        
        # Fire toast notification safely
        try:
            from plyer import notification
            notification.notify(
                title="Posture Guardian",
                message=msg,
                app_name="Posture Guardian",
                timeout=5
            )
        except Exception as e:
            print(f"Failed to display toast notification: {e}")
            
        # Track the active alert
        self.active_alerts.add(event.deviation_type)

    def load_position(self):
        """Restore the window position from a file, or default to top-right corner."""
        screen = QApplication.primaryScreen()
        screen_geometry = screen.availableGeometry()
        default_x = screen_geometry.width() - self.width() - 20
        default_y = 20
        
        if POSITION_FILE.exists():
            try:
                with open(POSITION_FILE, 'r') as f:
                    pos = json.load(f)
                    x = pos.get('x', default_x)
                    y = pos.get('y', default_y)
                    self.move(x, y)
                    return
            except Exception as e:
                print(f"Failed to load position: {e}")
        
        self.move(default_x, default_y)
        
    def save_position(self):
        """Save the current window position to a local JSON file."""
        pos = {
            'x': self.x(),
            'y': self.y()
        }
        try:
            with open(POSITION_FILE, 'w') as f:
                json.dump(pos, f)
        except Exception as e:
            print(f"Failed to save position: {e}")

    def _close_and_quit(self):
        self.close()
        QApplication.instance().quit()

    def show_context_menu(self, pos):
        """Display right-click context menu."""
        menu = QMenu(self)
        
        if self.paused:
            toggle_action = QAction("Resume watching", self)
            toggle_action.triggered.connect(self.resume_watching)
        else:
            toggle_action = QAction("Pause watching", self)
            toggle_action.triggered.connect(self.pause_watching)
        menu.addAction(toggle_action)
        
        # Poise has one mode, so this returns to the landing window rather
        # than to a mode chooser. returned_to_menu keeps its name because
        # the signal is part of the widget's public interface.
        hide_action = QAction("Hide to Poise", self)
        hide_action.triggered.connect(self.returned_to_menu.emit)
        menu.addAction(hide_action)

        menu.addSeparator()

        quit_action = QAction("Quit", self)
        # close() first: quitting the application directly skips closeEvent,
        # so the widget's screen position would never be saved.
        quit_action.triggered.connect(self._close_and_quit)
        menu.addAction(quit_action)
        
        menu.exec(self.mapToGlobal(pos))
        
    def pause_watching(self):
        self.paused = True
        self.timer.stop()
        if self.cap and self.cap.isOpened():
            self.cap.release()
        self.cap = None
        self.mood_state = "paused"
        self.current_deviation = None
        self.first_deviation_time = None
        self.current_frame = None
        self.update()

    def resume_watching(self):
        self.paused = False
        # The engine overwrites mood_state on the next tick; this just makes
        # sure we never sit on the paused visuals after resuming.
        self.mood_state = "learning"
        self.start()
        self.update()


    def closeEvent(self, event):
        """Release the camera and stop the engine. Does NOT quit the app --
        this widget is running inside the Poise shell, so quitting is
        the shell's decision, not the mode's."""
        self.timer.stop()

        if self.cap is not None and self.cap.isOpened():
            self.cap.release()
        self.cap = None
        self.current_frame = None

        if hasattr(self, 'engine'):
            self.engine.stop()

        self.save_position()
        event.accept()

    def mousePressEvent(self, event):
        """Capture the initial click position for dragging."""
        self.setFocus()
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        """Update window position while dragging."""
        if self.old_pos is not None:
            delta = event.globalPosition().toPoint() - self.old_pos
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        """Reset drag state when mouse is released."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = None
            
    def enterEvent(self, event):
        super().enterEvent(event)
        
        # Prefer an alert that actually fired; otherwise name whatever is
        # currently drifting. sorted() keeps the choice stable across frames
        # rather than picking an arbitrary set member each time.
        if self.active_alerts:
            dev = sorted(self.active_alerts)[0]
        else:
            dev = self.current_deviation
        headline, subline = widget_status_text(self.mood_state, dev)
        self.hover_headline.setText(headline)
        self.hover_subline.setText(subline)
        
        screen_geo = QApplication.primaryScreen().availableGeometry()
        self.hover_panel.adjustSize()
        panel_width = self.hover_panel.sizeHint().width()
        
        pos_x = self.x() - panel_width - 10
        if pos_x < screen_geo.x():
            pos_x = self.x() + self.width() + 10
            
        pos_y = self.y() + (self.height() - self.hover_panel.sizeHint().height()) // 2
        
        self.hover_panel.move(pos_x, pos_y)
        self.hover_panel.show()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        from PySide6.QtGui import QCursor
        if not self.hover_panel.geometry().contains(QCursor.pos()):
            self.hover_panel.hide()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Background
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(BG)))
        painter.drawEllipse(4, 4, 112, 112)
        
        painter.save()
        clip_path = QPainterPath()
        clip_path.addEllipse(QPointF(60, 60), 52, 52)
        painter.setClipPath(clip_path)
        
        if self.current_frame is not None and not self.current_frame.isNull():
            painter.drawImage(0, 0, self.current_frame)
        else:
            painter.setBrush(QColor(PANEL))
            painter.setPen(QPen(QColor(BORDER), 1))
            painter.drawEllipse(QPoint(60, 60), 56, 56)
            
            glyph_color = SLATE
            if self.mood_state == "learning": glyph_color = AMBER
            elif self.mood_state == "good": glyph_color = SAGE
            elif self.mood_state == "slipping": glyph_color = AMBER
            elif self.mood_state == "alerting": glyph_color = CLAY
            
            glyph_pen = QPen(QColor(glyph_color))
            glyph_pen.setWidthF(2.4)
            glyph_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(glyph_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            
            painter.save()
            painter.translate(60, 62)
            
            # head
            painter.drawEllipse(QPointF(0, -12), 6.5, 6.5)
            
            # body
            body_path = QPainterPath()
            body_path.moveTo(-11, 12)
            
            if self.mood_state in ("good", "learning", "paused", "cant_see", "error"):
                body_path.quadTo(0, -2, 11, 12)
            elif self.mood_state == "slipping":
                body_path.quadTo(2, 0, 11, 12)
            else: # alerting
                body_path.quadTo(4, 2, 11, 12)
                
            painter.drawPath(body_path)
            painter.restore()
            
        painter.restore()
        
        # b. State ring
        ring_color_hex = SLATE
        if self.mood_state == "learning": ring_color_hex = AMBER
        elif self.mood_state == "good": ring_color_hex = SAGE
        elif self.mood_state == "slipping": ring_color_hex = BORDER # base track
        elif self.mood_state == "alerting": ring_color_hex = CLAY
        
        ring_pen = QPen(QColor(ring_color_hex))
        ring_pen.setWidthF(3.5 if self.mood_state == "alerting" else 3.0)
        ring_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        
        if self.mood_state == "cant_see":
            ring_pen.setStyle(Qt.PenStyle.DashLine)
            
        painter.setPen(ring_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        
        ring_rect = QRectF(6, 6, 108, 108)
        
        if self.mood_state == "learning":
            painter.drawArc(ring_rect, -self.learning_angle * 16, -40 * 16)
        elif self.mood_state == "slipping":
            painter.drawEllipse(ring_rect) # Base track
            
            # Draw arc on top
            arc_pen = QPen(QColor(AMBER))
            arc_pen.setWidthF(3.0)
            arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(arc_pen)
            
            elapsed = time.time() - self.first_deviation_time if self.first_deviation_time else 0
            fraction = max(0, min(1, elapsed / ALERT_SECONDS))
            
            span_angle = int(-360 * fraction * 16)
            painter.drawArc(ring_rect, 90 * 16, span_angle)
        else:
            painter.drawEllipse(ring_rect)


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    
    widget = PostureWidget()
    widget.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
