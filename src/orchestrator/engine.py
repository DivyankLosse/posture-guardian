"""
Posture Guardian Engine Orchestrator

Expects unmirrored frames from the camera (the interface mirrors for display).

Pause / Resume contract for the desktop interface:
- Call `engine.pause(timestamp)` when the user pauses monitoring (instead of
  only skipping `process_frame()` in the UI timer). This releases the camera
  if the engine owns it, freezes alert timers, and ensures the paused interval
  is recorded as untracked time rather than posture time.
- When a `camera_capture` is injected (as in `client/main.py` with
  `SharedCameraAdapter`), the engine does NOT own the camera, so `pause()`
  cannot switch it off — the interface must release its own capture device.
- Call `engine.resume(timestamp)` when the user resumes. This re-opens the
  camera if the engine owns it, shifts active timers forward by the pause
  duration, and keeps the calibrated baseline.
"""

import logging
from pathlib import Path
from typing import Callable, Dict, List, Optional
from src.capture.camera import CameraCapture
from src.pose.extractor import PoseExtractor, ExtractionResult
from src.engine.calibration import CalibrationManager
from src.scoring.rules import compute_front_scores, _get_threshold
from src.engine.decision import DecisionEngine
from src.events.emitter import EventEmitter, PostureAlertEvent
from src.analytics.session import SessionRecorder
from src.config.config_loader import load_config
from src.orchestrator.snapshot import (
    ALL_CHECKS,
    CHECK_DEFAULT_THRESHOLDS,
    CHECK_LANDMARKS,
    CHECK_UNITS,
    SNAPSHOT_SCHEMA_VERSION,
    UNVERIFIED_LABEL_CHECKS,
    CheckSnapshot,
    PostureSnapshot,
)


class EngineState:
    """Simple string enum-like states for the orchestrator itself."""
    IDLE = "IDLE"                    # created, not started
    CALIBRATING = "CALIBRATING"      # calibration in progress
    RUNNING = "RUNNING"              # live scoring active
    PAUSED = "PAUSED"                # paused by user; baseline retained
    STOPPED = "STOPPED"              # cleanly shut down


# Sustained tracking loss shorter than this keeps the drift timer (shifting it
# forward so lost time is not counted); loss >= this resets the 30 s window.
TRACKING_LOSS_RESET_GRACE_SECONDS = 2.0


class PostureGuardianEngine:
    def __init__(self, config_path: str, model_path: str, session_output_path: str,
                 camera_capture: Optional[CameraCapture] = None,
                 pose_extractor: Optional[PoseExtractor] = None,
                 history_output_path: Optional[str] = None):
        """
        Constructs all internal components, loading thresholds/settings from config_path.
        Does NOT open the camera or start anything yet — state starts as IDLE.
        Allows dependency injection for tests via camera_capture and pose_extractor args.
        """
        self._state = EngineState.IDLE
        self._config = load_config(config_path)
        self._model_path = model_path
        self._session_output_path = session_output_path
        self._owns_camera = camera_capture is None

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
        history_path = (
            history_output_path
            if history_output_path is not None
            else str(Path(self._session_output_path).parent / "session_history.jsonl")
        )
        self._session_recorder = SessionRecorder(
            output_path=self._session_output_path,
            history_path=history_path,
            grace_period_s=self._config.get("grace_period_seconds", 2.0),
        )

        self._baseline = None
        self._was_tracking_lost = False
        self._tracking_lost_since: Optional[float] = None
        self._consecutive_camera_failures = 0
        self._pre_pause_state: Optional[str] = None
        self._paused_at: Optional[float] = None
        self._last_timestamp: Optional[float] = None
        self._calibration_failed_reason: Optional[str] = None
        self._last_trunk_lean_available: Optional[bool] = None
        self._calibration_failure_counts: Dict[str, int] = {}
        self._snapshot_callbacks: List[Callable[[PostureSnapshot], None]] = []
        self._last_snapshot: Optional[PostureSnapshot] = None

    def register_snapshot_callback(self, callback: Callable[[PostureSnapshot], None]) -> None:
        """Subscribe to live PostureSnapshot updates."""
        if callback not in self._snapshot_callbacks:
            self._snapshot_callbacks.append(callback)

    def unregister_snapshot_callback(self, callback: Callable[[PostureSnapshot], None]) -> None:
        """Unsubscribe from live PostureSnapshot updates."""
        if callback in self._snapshot_callbacks:
            self._snapshot_callbacks.remove(callback)

    def get_last_snapshot(self) -> Optional[PostureSnapshot]:
        """Return the most recently emitted PostureSnapshot, if any."""
        return self._last_snapshot

    def _emit_snapshot(self, snapshot: PostureSnapshot) -> None:
        self._last_snapshot = snapshot
        for cb in self._snapshot_callbacks:
            try:
                cb(snapshot)
            except Exception as e:
                logging.error(f"Snapshot callback {cb} raised an exception: {e}")

    def _extract_with_status(self, frame) -> ExtractionResult:
        if hasattr(self._extractor, "extract_with_status"):
            return self._extractor.extract_with_status(frame)
        pts = self._extractor.extract(frame)
        if pts is None:
            return ExtractionResult(pts=None, status="no_person", visibilities={})
        return ExtractionResult(pts=pts, status="ok", visibilities={})

    def _check_min_visibility(self, check_name: str, visibilities: Dict[str, float]) -> Optional[float]:
        if not visibilities:
            return None
        lms = CHECK_LANDMARKS.get(check_name, ())
        vals = [visibilities[lm] for lm in lms if lm in visibilities]
        if not vals:
            return None
        return min(vals)

    def _calibration_progress(self) -> Optional[float]:
        if self._state != EngineState.CALIBRATING or self._calibration_manager is None:
            return None
        cm = self._calibration_manager
        if cm.start_time is None:
            return 0.0
        elapsed = cm._elapsed_time()
        time_prog = min(1.0, elapsed / cm.window_seconds) if cm.window_seconds > 0 else 1.0
        sample_prog = min(1.0, len(cm.samples) / cm.min_samples) if cm.min_samples > 0 else 1.0
        return max(0.0, min(1.0, min(time_prog, sample_prog)))

    def _build_snapshot(
        self,
        timestamp: float,
        tracking: str,
        scores: Optional[dict] = None,
        visibilities: Optional[Dict[str, float]] = None,
    ) -> PostureSnapshot:
        vis = visibilities or {}
        checks: Dict[str, CheckSnapshot] = {}

        for check_name in ALL_CHECKS:
            threshold = _get_threshold(
                self._config, check_name, CHECK_DEFAULT_THRESHOLDS[check_name]
            )
            unit = CHECK_UNITS[check_name]
            label_verified = check_name not in UNVERIFIED_LABEL_CHECKS
            min_vis = self._check_min_visibility(check_name, vis)

            if not label_verified:
                checks[check_name] = CheckSnapshot(
                    status="unavailable",
                    unavailable_reason="unverified_method",
                    measured_value=None,
                    threshold=threshold,
                    unit=unit,
                    display_angle_deg=None,
                    min_visibility=min_vis,
                    drifting_since=None,
                    label_verified=False,
                )
                continue

            if self._state == EngineState.RUNNING and tracking == "ok" and scores is not None:
                if check_name in scores:
                    score = scores[check_name]
                    dec_state = self._decision_engine.states.get(check_name)
                    dec_status = dec_state.status if dec_state is not None else "NEUTRAL"
                    if dec_status == "ALERTED":
                        status = "reminded"
                        drifting_since = dec_state.start_time
                    elif dec_status in ("TIMING", "GRACE"):
                        status = "drifting"
                        drifting_since = dec_state.start_time
                    else:
                        status = "ok"
                        drifting_since = None

                    checks[check_name] = CheckSnapshot(
                        status=status,
                        unavailable_reason=None,
                        measured_value=score.measured_value,
                        threshold=score.threshold,
                        unit=unit,
                        display_angle_deg=score.display_angle_deg,
                        min_visibility=min_vis,
                        drifting_since=drifting_since,
                        label_verified=label_verified,
                    )
                    continue

                if check_name == "trunk_lean":
                    reason = "hips_not_visible"
                elif check_name in ("forward_head", "slouch") and self._baseline is None:
                    reason = "no_baseline"
                else:
                    reason = "tracking_lost"
            else:
                if self._baseline is None and check_name in ("forward_head", "slouch"):
                    reason = "no_baseline"
                else:
                    reason = "tracking_lost"

            checks[check_name] = CheckSnapshot(
                status="unavailable",
                unavailable_reason=reason,
                measured_value=None,
                threshold=threshold,
                unit=unit,
                display_angle_deg=None,
                min_visibility=min_vis,
                drifting_since=None,
                label_verified=label_verified,
            )

        return PostureSnapshot(
            schema_version=SNAPSHOT_SCHEMA_VERSION,
            timestamp=timestamp,
            engine_state=self._state.lower(),
            tracking=tracking,
            calibration_progress=self._calibration_progress(),
            checks=checks,
        )

    def _determine_calibration_failure_reason(self) -> str:
        if not self._calibration_failure_counts:
            return "insufficient_samples"
        return max(self._calibration_failure_counts, key=self._calibration_failure_counts.get)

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
        self._calibration_failure_counts = {}
        self._calibration_failed_reason = None
        self._tracking_lost_since = None
        self._state = EngineState.CALIBRATING

    def retry_calibration(self) -> None:
        """Supported retry after a failed calibration without rebuilding the engine."""
        self.start_calibration()

    def pause(self, timestamp: float) -> None:
        """
        Pauses monitoring: releases the camera if owned by the engine, freezes timers,
        and records no posture time while paused. Keeps the calibrated baseline.
        """
        if self._state == EngineState.STOPPED:
            raise RuntimeError("Engine has been shut down.")
        if self._state in (EngineState.PAUSED, EngineState.IDLE):
            return

        self._pre_pause_state = self._state
        self._paused_at = timestamp
        self._last_timestamp = timestamp
        if self._owns_camera:
            self._camera.release()

        if self._state == EngineState.RUNNING:
            self._decision_engine.reset()
            self._session_recorder.pause(timestamp)
            self._tracking_lost_since = None

        self._state = EngineState.PAUSED
        snapshot = self._build_snapshot(timestamp, tracking="not_tracking")
        self._emit_snapshot(snapshot)

    def resume(self, timestamp: float) -> None:
        """
        Resumes monitoring from PAUSED, keeping the calibrated baseline and
        re-opening the camera if owned by the engine.
        """
        if self._state == EngineState.STOPPED:
            raise RuntimeError("Engine has been shut down.")
        if self._state != EngineState.PAUSED:
            return

        if self._owns_camera:
            try:
                self._camera.open()
            except Exception as e:
                raise RuntimeError(f"Failed to reopen camera on resume: {e}")

        target_state = self._pre_pause_state or EngineState.RUNNING
        if target_state == EngineState.RUNNING:
            if not self._was_tracking_lost:
                self._decision_engine.resume_tracking(timestamp)
            self._session_recorder.resume(timestamp)
        elif target_state == EngineState.CALIBRATING and self._calibration_manager is not None and self._paused_at is not None:
            gap = max(0.0, timestamp - self._paused_at)
            if self._calibration_manager.start_time is not None:
                self._calibration_manager.start_time += gap
            if self._calibration_manager.last_time is not None:
                self._calibration_manager.last_time += gap

        self._paused_at = None
        self._pre_pause_state = None
        self._last_timestamp = timestamp
        self._state = target_state
        snapshot = self._build_snapshot(timestamp, tracking="not_tracking")
        self._emit_snapshot(snapshot)

    def process_frame(self, timestamp: float) -> dict:
        """
        The main per-frame tick method.
        """
        self._last_timestamp = timestamp

        if self._state == EngineState.IDLE:
            if self._calibration_failed_reason is not None:
                snapshot = self._build_snapshot(timestamp, tracking="not_tracking")
                self._emit_snapshot(snapshot)
                return {
                    "state": EngineState.IDLE,
                    "calibration_failed": True,
                    "reason": self._calibration_failed_reason,
                    "snapshot": snapshot,
                }
            raise RuntimeError("Cannot process frames while IDLE. Call start_calibration() first.")

        if self._state == EngineState.STOPPED:
            raise RuntimeError("Engine has been shut down.")

        if self._state == EngineState.PAUSED:
            snapshot = self._build_snapshot(timestamp, tracking="not_tracking")
            self._emit_snapshot(snapshot)
            return {"state": EngineState.PAUSED, "paused": True, "snapshot": snapshot}

        if self._state == EngineState.CALIBRATING:
            frame = self._camera.read_frame()
            if frame is None:
                self._consecutive_camera_failures += 1
                self._calibration_failure_counts["camera_error"] = (
                    self._calibration_failure_counts.get("camera_error", 0) + 1
                )
                snapshot = self._build_snapshot(timestamp, tracking="camera_error")
                self._emit_snapshot(snapshot)
                if self._consecutive_camera_failures >= 30:
                    return {
                        "state": EngineState.CALIBRATING,
                        "error": "camera_unresponsive",
                        "consecutive_failures": self._consecutive_camera_failures,
                        "snapshot": snapshot,
                    }
                return {"state": EngineState.CALIBRATING, "error": "camera_read_failed", "snapshot": snapshot}

            self._consecutive_camera_failures = 0
            extraction = self._extract_with_status(frame)
            if extraction.pts is None:
                self._calibration_failure_counts[extraction.status] = (
                    self._calibration_failure_counts.get(extraction.status, 0) + 1
                )

            self._calibration_manager.add_sample(extraction.pts, timestamp)

            if self._calibration_manager.is_complete():
                self._baseline = self._calibration_manager.get_baseline()
                self._state = EngineState.RUNNING
                snapshot = self._build_snapshot(
                    timestamp, tracking=extraction.status, visibilities=extraction.visibilities
                )
                self._emit_snapshot(snapshot)
                return {
                    "state": EngineState.RUNNING,
                    "calibration_complete": True,
                    "baseline": self._baseline,
                    "snapshot": snapshot,
                }
            elif self._calibration_manager.failed():
                reason = self._determine_calibration_failure_reason()
                self._calibration_failed_reason = reason
                if self._owns_camera:
                    self._camera.release()
                self._state = EngineState.IDLE
                snapshot = self._build_snapshot(
                    timestamp, tracking=extraction.status, visibilities=extraction.visibilities
                )
                self._emit_snapshot(snapshot)
                return {
                    "state": EngineState.IDLE,
                    "calibration_failed": True,
                    "reason": reason,
                    "snapshot": snapshot,
                }
            else:
                snapshot = self._build_snapshot(
                    timestamp, tracking=extraction.status, visibilities=extraction.visibilities
                )
                self._emit_snapshot(snapshot)
                return {"state": EngineState.CALIBRATING, "calibration_complete": False, "snapshot": snapshot}

        if self._state == EngineState.RUNNING:
            frame = self._camera.read_frame()
            if frame is None:
                self._consecutive_camera_failures += 1
                self._handle_running_tracking_loss(timestamp)
                snapshot = self._build_snapshot(timestamp, tracking="camera_error")
                self._emit_snapshot(snapshot)
                if self._consecutive_camera_failures >= 30:
                    return {
                        "state": EngineState.RUNNING,
                        "error": "camera_unresponsive",
                        "consecutive_failures": self._consecutive_camera_failures,
                        "snapshot": snapshot,
                    }
                return {"state": EngineState.RUNNING, "tracking_lost": True, "snapshot": snapshot}

            self._consecutive_camera_failures = 0
            extraction = self._extract_with_status(frame)
            if extraction.pts is None:
                self._handle_running_tracking_loss(timestamp)
                snapshot = self._build_snapshot(
                    timestamp, tracking=extraction.status, visibilities=extraction.visibilities
                )
                self._emit_snapshot(snapshot)
                return {"state": EngineState.RUNNING, "tracking_lost": True, "snapshot": snapshot}

            # Valid landmarks
            if self._was_tracking_lost:
                if (
                    self._tracking_lost_since is not None
                    and timestamp - self._tracking_lost_since >= TRACKING_LOSS_RESET_GRACE_SECONDS
                ):
                    self._decision_engine.reset()
                else:
                    self._decision_engine.resume_tracking(timestamp)
                self._session_recorder.resume_tracking(timestamp)
                self._was_tracking_lost = False
                self._tracking_lost_since = None

            aspect_ratio = 1.0
            if hasattr(frame, "shape") and len(frame.shape) >= 2 and frame.shape[0] > 0 and frame.shape[1] > 0:
                aspect_ratio = frame.shape[1] / frame.shape[0]

            log_skipped = self._last_trunk_lean_available is not False
            scores = compute_front_scores(
                extraction.pts,
                self._baseline,
                self._config,
                aspect_ratio=aspect_ratio,
                log_skipped_trunk=log_skipped,
            )
            self._last_trunk_lean_available = "trunk_lean" in scores

            verified_scores = {
                k: v for k, v in scores.items() if k not in UNVERIFIED_LABEL_CHECKS
            }

            new_events = self._decision_engine.update(verified_scores, timestamp)
            self._session_recorder.update(verified_scores, timestamp)

            for event in new_events:
                self._event_emitter.emit(event)
                self._session_recorder.record_event(event)

            snapshot = self._build_snapshot(
                timestamp, tracking="ok", scores=scores, visibilities=extraction.visibilities
            )
            self._emit_snapshot(snapshot)

            return {"state": EngineState.RUNNING, "scores": scores, "events": new_events, "snapshot": snapshot}

    def register_alert_callback(self, callback: Callable[[PostureAlertEvent], None]) -> None:
        """Passthrough to self._event_emitter.register_callback()."""
        self._event_emitter.register_callback(callback)

    def recalibrate(self) -> None:
        """
        Allows manual recalibration mid-session.
        Transitions state back to CALIBRATING, resets the CalibrationManager.
        Time spent recalibrating (and any failed/idle wait) is treated as untracked.
        """
        if self._state == EngineState.STOPPED:
            raise RuntimeError("Engine has been shut down.")

        if self._state == EngineState.PAUSED:
            if self._owns_camera:
                try:
                    self._camera.open()
                except Exception as e:
                    raise RuntimeError(f"Failed to reopen camera for recalibration: {e}")
            self._pre_pause_state = None
            self._paused_at = None
            self._was_tracking_lost = True
        elif self._state == EngineState.RUNNING and not self._was_tracking_lost:
            if self._last_timestamp is not None:
                self._session_recorder.handle_tracking_lost(self._last_timestamp)
            self._was_tracking_lost = True
        self._decision_engine.reset()

        window_sec = self._config.get("calibration_window_seconds", 5.0)
        min_samples = self._config.get("calibration_min_samples", 20)
        self._calibration_manager = CalibrationManager(window_seconds=window_sec, min_samples=min_samples)
        self._consecutive_camera_failures = 0
        self._calibration_failure_counts = {}
        self._calibration_failed_reason = None
        self._tracking_lost_since = None
        self._state = EngineState.CALIBRATING

    def _handle_running_tracking_loss(self, timestamp: float) -> None:
        """Freeze timers on tracking loss; only reset the drift window after the grace period."""
        if self._tracking_lost_since is None:
            self._tracking_lost_since = timestamp
        self._decision_engine.handle_tracking_lost(timestamp)
        if timestamp - self._tracking_lost_since >= TRACKING_LOSS_RESET_GRACE_SECONDS:
            self._decision_engine.reset()
        self._session_recorder.handle_tracking_lost(timestamp)
        self._was_tracking_lost = True

    def stop(self, timestamp: Optional[float] = None) -> None:
        """
        Releases the camera, saves the session, releases PoseExtractor resources.
        Transitions state to STOPPED and emits a final PostureSnapshot.
        """
        if self._state == EngineState.STOPPED:
            return

        snap_ts = (
            timestamp
            if timestamp is not None
            else (self._last_timestamp if self._last_timestamp is not None else 0.0)
        )
        self._camera.release()
        self._session_recorder.save(end_timestamp=timestamp)
        if hasattr(self._extractor, "close"):
            self._extractor.close()
        self._state = EngineState.STOPPED
        snapshot = self._build_snapshot(snap_ts, tracking="not_tracking")
        self._emit_snapshot(snapshot)

    def get_session_summary(self, end_timestamp: Optional[float] = None) -> dict:
        """Return the running session summary with the same fields as SessionRecorder.get_summary()."""
        return self._session_recorder.get_summary(end_timestamp=end_timestamp)

    def get_state(self) -> str:
        """Returns the current EngineState string."""
        return self._state
