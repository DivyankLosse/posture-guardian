"""
Posture Guardian Engine Orchestrator
"""

from typing import Callable, Optional
from src.capture.camera import CameraCapture
from src.pose.extractor import PoseExtractor
from src.engine.calibration import CalibrationManager
from src.scoring.rules import compute_front_scores
from src.engine.decision import DecisionEngine
from src.events.emitter import EventEmitter, PostureAlertEvent
from src.analytics.session import SessionRecorder
from src.config.config_loader import load_config


class EngineState:
    """Simple string enum-like states for the orchestrator itself."""
    IDLE = "IDLE"                    # created, not started
    CALIBRATING = "CALIBRATING"      # calibration in progress
    RUNNING = "RUNNING"              # live scoring active
    STOPPED = "STOPPED"              # cleanly shut down


class PostureGuardianEngine:
    def __init__(self, config_path: str, model_path: str, session_output_path: str,
                 camera_capture: Optional[CameraCapture] = None,
                 pose_extractor: Optional[PoseExtractor] = None):
        """
        Constructs all internal components, loading thresholds/settings from config_path.
        Does NOT open the camera or start anything yet — state starts as IDLE.
        Allows dependency injection for tests via camera_capture and pose_extractor args.
        """
        self._state = EngineState.IDLE
        self._config = load_config(config_path)
        self._model_path = model_path
        self._session_output_path = session_output_path
        
        # Dependency injection for tests, or create real instances
        self._camera = camera_capture if camera_capture is not None else CameraCapture(
            camera_index=self._config.get("camera_index", 0),
            target_fps=self._config.get("target_fps", 15)
        )
        self._extractor = pose_extractor if pose_extractor is not None else PoseExtractor(
            model_path=self._model_path
        )
        
        # Initialize other components
        self._calibration_manager = None
        self._decision_engine = DecisionEngine(
            alert_duration_s=self._config.get("alert_duration_seconds", 30.0),
            grace_period_s=self._config.get("grace_period_seconds", 2.0)
        )
        self._event_emitter = EventEmitter()
        self._session_recorder = SessionRecorder(output_path=self._session_output_path)
        
        self._baseline = None
        self._was_tracking_lost = False
        self._consecutive_camera_failures = 0

    def start_calibration(self) -> None:
        """
        Opens the camera, resets/creates a fresh CalibrationManager, transitions state to CALIBRATING.
        Raises exception if camera fails to open.
        """
        if self._state == EngineState.STOPPED:
            raise RuntimeError("Engine has been shut down.")
            
        try:
            self._camera.open()
        except Exception as e:
            raise RuntimeError(f"Failed to open camera for calibration: {e}")
            
        window_sec = self._config.get("calibration_window_seconds", 5.0)
        min_samples = self._config.get("calibration_min_samples", 20)
        self._calibration_manager = CalibrationManager(window_seconds=window_sec, min_samples=min_samples)
        self._consecutive_camera_failures = 0
        self._state = EngineState.CALIBRATING

    def process_frame(self, timestamp: float) -> dict:
        """
        The main per-frame tick method.
        """
        if self._state == EngineState.IDLE:
            raise RuntimeError("Cannot process frames while IDLE. Call start_calibration() first.")
            
        if self._state == EngineState.STOPPED:
            raise RuntimeError("Engine has been shut down.")

        if self._state == EngineState.CALIBRATING:
            frame = self._camera.read_frame()
            if frame is None:
                self._consecutive_camera_failures += 1
                if self._consecutive_camera_failures >= 30:
                    return {"state": EngineState.CALIBRATING, "error": "camera_unresponsive", "consecutive_failures": self._consecutive_camera_failures}
                return {"state": EngineState.CALIBRATING, "error": "camera_read_failed"}
                
            self._consecutive_camera_failures = 0
            pts = self._extractor.extract(frame)
            
            self._calibration_manager.add_sample(pts, timestamp)
            
            if self._calibration_manager.is_complete():
                self._baseline = self._calibration_manager.get_baseline()
                self._state = EngineState.RUNNING
                return {"state": EngineState.RUNNING, "calibration_complete": True, "baseline": self._baseline}
            elif self._calibration_manager.failed():
                self._state = EngineState.IDLE
                return {"state": EngineState.IDLE, "calibration_failed": True}
            else:
                return {"state": EngineState.CALIBRATING, "calibration_complete": False}

        if self._state == EngineState.RUNNING:
            frame = self._camera.read_frame()
            if frame is None:
                self._consecutive_camera_failures += 1
                if self._consecutive_camera_failures >= 30:
                    return {"state": EngineState.RUNNING, "error": "camera_unresponsive", "consecutive_failures": self._consecutive_camera_failures}
                self._decision_engine.handle_tracking_lost(timestamp)
                self._was_tracking_lost = True
                return {"state": EngineState.RUNNING, "tracking_lost": True}
                
            self._consecutive_camera_failures = 0
            pts = self._extractor.extract(frame)
            if pts is None:
                self._decision_engine.handle_tracking_lost(timestamp)
                self._was_tracking_lost = True
                return {"state": EngineState.RUNNING, "tracking_lost": True}
                
            # Valid landmarks
            if self._was_tracking_lost:
                self._decision_engine.resume_tracking(timestamp)
                self._was_tracking_lost = False
                
            scores = compute_front_scores(pts, self._baseline, self._config)
            new_events = self._decision_engine.update(scores, timestamp)
            self._session_recorder.update(scores, timestamp)
            
            for event in new_events:
                self._event_emitter.emit(event)
                self._session_recorder.record_event(event)
                
            return {"state": EngineState.RUNNING, "scores": scores, "events": new_events}

    def register_alert_callback(self, callback: Callable[[PostureAlertEvent], None]) -> None:
        """Passthrough to self._event_emitter.register_callback()."""
        self._event_emitter.register_callback(callback)

    def recalibrate(self) -> None:
        """
        Allows manual recalibration mid-session.
        Transitions state back to CALIBRATING, resets the CalibrationManager.
        """
        if self._state == EngineState.STOPPED:
            raise RuntimeError("Engine has been shut down.")
            
        window_sec = self._config.get("calibration_window_seconds", 5.0)
        min_samples = self._config.get("calibration_min_samples", 20)
        self._calibration_manager = CalibrationManager(window_seconds=window_sec, min_samples=min_samples)
        self._consecutive_camera_failures = 0
        self._state = EngineState.CALIBRATING

    def stop(self) -> None:
        """
        Releases the camera, saves the session, releases PoseExtractor resources.
        Transitions state to STOPPED.
        """
        if self._state == EngineState.STOPPED:
            return
            
        self._camera.release()
        self._session_recorder.save()
        if hasattr(self._extractor, "close"):
            self._extractor.close()
        self._state = EngineState.STOPPED

    def get_state(self) -> str:
        """Returns the current EngineState string."""
        return self._state
