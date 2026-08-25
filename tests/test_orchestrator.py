"""
Unit tests for the orchestrator engine.
"""

import pytest
import numpy as np
from typing import Optional, Tuple
from unittest.mock import MagicMock
from src.orchestrator.engine import PostureGuardianEngine, EngineState
from src.events.emitter import PostureAlertEvent

class MockCamera:
    def __init__(self):
        self.is_open = False
        self.frame_to_return = np.zeros((10, 10, 3), dtype=np.uint8)
        self.release_called = False

    def open(self):
        self.is_open = True

    def read_frame(self) -> Optional[np.ndarray]:
        if not self.is_open:
            return None
        return self.frame_to_return

    def release(self):
        self.is_open = False
        self.release_called = True

class MockExtractor:
    def __init__(self):
        self.pts_to_return = None
        self.close_called = False

    def extract(self, frame) -> Optional[dict]:
        return self.pts_to_return

    def close(self):
        self.close_called = True

@pytest.fixture
def engine_setup(tmp_path):
    config_path = tmp_path / "config.yaml"
    config_path.write_text('''
camera_index: 0
target_fps: 15
calibration_window_seconds: 1.0
calibration_min_samples: 2
alert_duration_seconds: 5.0
grace_period_seconds: 2.0
thresholds:
  lateral_head_tilt: {threshold_value: 10.0}
  shoulder_tilt: {threshold_value: 8.0}
  trunk_lean: {threshold_value: 12.0}
  forward_head: {threshold_value: 15.0}
  slouch: {threshold_value: 15.0}
''')
    
    session_path = tmp_path / "session.json"
    
    camera = MockCamera()
    extractor = MockExtractor()
    
    engine = PostureGuardianEngine(
        config_path=str(config_path),
        model_path="dummy.task",
        session_output_path=str(session_path),
        camera_capture=camera,
        pose_extractor=extractor
    )
    
    return engine, camera, extractor, session_path

@pytest.fixture
def perfect_pts():
    return {
        "nose": (0.5, 0.2),
        "left_ear": (0.4, 0.2),
        "right_ear": (0.6, 0.2),
        "left_shoulder": (0.3, 0.4),
        "right_shoulder": (0.7, 0.4),
        "left_hip": (0.4, 0.8),
        "right_hip": (0.6, 0.8),
        "mid_shoulder": (0.5, 0.4),
        "mid_hip": (0.5, 0.8),
        "mid_ear": (0.5, 0.2)
    }

def test_process_frame_idle_raises(engine_setup):
    """Test 1: process_frame() raises if called while state == IDLE."""
    engine, _, _, _ = engine_setup
    assert engine.get_state() == EngineState.IDLE
    
    with pytest.raises(RuntimeError, match="Cannot process frames while IDLE"):
        engine.process_frame(0.0)

def test_start_calibration_and_run(engine_setup, perfect_pts):
    """Test 2: start_calibration() transitions to CALIBRATING, then eventually to RUNNING."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    
    engine.start_calibration()
    assert engine.get_state() == EngineState.CALIBRATING
    assert camera.is_open
    
    # Send enough frames to complete the 1.0s window
    res1 = engine.process_frame(0.0)
    assert res1["state"] == EngineState.CALIBRATING
    assert not res1["calibration_complete"]
    
    res2 = engine.process_frame(1.1)
    assert res2["state"] == EngineState.RUNNING
    assert res2["calibration_complete"]
    assert engine.get_state() == EngineState.RUNNING
    assert engine._baseline is not None

def test_calibration_fails(engine_setup):
    """Test 3: Calibration that fails returns to IDLE."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = None  # Always none
    
    engine.start_calibration()
    
    res1 = engine.process_frame(0.0)
    res2 = engine.process_frame(1.1)
    
    assert res2["state"] == EngineState.IDLE
    assert res2.get("calibration_failed") is True
    assert engine.get_state() == EngineState.IDLE

def test_running_produces_scores_and_events(engine_setup, perfect_pts):
    """Test 4: In RUNNING state, valid landmarks produce scores and eventually fire events."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)
    assert engine.get_state() == EngineState.RUNNING
    
    # Register callback
    events_received = []
    engine.register_alert_callback(lambda ev: events_received.append(ev))
    
    # Process a perfect frame -> no events
    res = engine.process_frame(1.2)
    assert "scores" in res
    assert len(events_received) == 0
    
    # Induce a deviation: forward head
    bad_pts = dict(perfect_pts)
    bad_pts["mid_ear"] = (0.7, 0.2)
    extractor.pts_to_return = bad_pts
    
    # Start of deviation
    engine.process_frame(2.0)
    # Sustain deviation past the 5.0 second alert duration
    res2 = engine.process_frame(7.1)
    
    assert "events" in res2
    assert len(events_received) > 0
    assert events_received[0].deviation_type == "forward_head"

def test_running_camera_none(engine_setup, perfect_pts):
    """Test 5: Camera returning None calls handle_tracking_lost safely."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)
    
    # Camera disconnected
    camera.frame_to_return = None
    res = engine.process_frame(1.2)
    
    assert res["state"] == EngineState.RUNNING
    assert res.get("tracking_lost") is True
    assert engine._was_tracking_lost is True

def test_running_extractor_none(engine_setup, perfect_pts):
    """Test 6: Extractor returning None calls handle_tracking_lost safely."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)
    
    # Person leaves frame
    extractor.pts_to_return = None
    res = engine.process_frame(1.2)
    
    assert res["state"] == EngineState.RUNNING
    assert res.get("tracking_lost") is True
    assert engine._was_tracking_lost is True

def test_recovery_from_tracking_lost(engine_setup, perfect_pts):
    """Test 7: Recovery after tracking-lost calls resume_tracking()."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)
    
    # Tracking lost
    extractor.pts_to_return = None
    engine.process_frame(1.2)
    assert engine._was_tracking_lost is True
    
    # Mock resume_tracking to verify it's called
    engine._decision_engine.resume_tracking = MagicMock()
    
    # Tracking recovered
    extractor.pts_to_return = perfect_pts
    engine.process_frame(1.5)
    
    assert engine._was_tracking_lost is False
    engine._decision_engine.resume_tracking.assert_called_once_with(1.5)

def test_recalibrate(engine_setup, perfect_pts):
    """Test 8: recalibrate() correctly transitions state and keeps session."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)
    assert engine.get_state() == EngineState.RUNNING
    
    # Inject session time
    engine._session_recorder.update({}, 1.5)
    
    engine.recalibrate()
    assert engine.get_state() == EngineState.CALIBRATING
    
    # New calibration window
    engine.process_frame(2.0)
    res = engine.process_frame(3.1)
    
    assert res["state"] == EngineState.RUNNING
    assert engine.get_state() == EngineState.RUNNING
    
    # Ensure session isn't reset
    assert engine._session_recorder._session_start is not None
    assert engine._session_recorder._last_update_time > 0

def test_stop(engine_setup):
    """Test 9: stop() releases resources, transitions to STOPPED, and is idempotent."""
    engine, camera, extractor, session_path = engine_setup
    
    engine.stop()
    assert engine.get_state() == EngineState.STOPPED
    assert camera.release_called
    assert extractor.close_called
    assert session_path.exists()
    
    # Calling stop again does not raise
    engine.stop()

def test_process_frame_after_stopped(engine_setup):
    """Test 10: process_frame() raises if called after STOPPED."""
    engine, _, _, _ = engine_setup
    engine.stop()
    
    with pytest.raises(RuntimeError, match="Engine has been shut down"):
        engine.process_frame(0.0)

def test_calibrating_camera_unresponsive(engine_setup):
    """Test 11: 30 consecutive camera failures during CALIBRATING returns camera_unresponsive error."""
    engine, camera, _, _ = engine_setup
    engine.start_calibration()
    
    # Camera disconnected
    camera.frame_to_return = None
    
    # Send 29 failures
    for i in range(29):
        res = engine.process_frame(float(i))
        assert res["state"] == EngineState.CALIBRATING
        assert res["error"] == "camera_read_failed"
        
    # 30th failure
    res = engine.process_frame(29.0)
    assert res["state"] == EngineState.CALIBRATING
    assert res["error"] == "camera_unresponsive"
    assert res["consecutive_failures"] == 30

def test_running_camera_unresponsive(engine_setup, perfect_pts):
    """Test 12: 30 consecutive camera failures during RUNNING returns camera_unresponsive error."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)
    
    assert engine.get_state() == EngineState.RUNNING
    
    # Camera disconnected
    camera.frame_to_return = None
    
    # Send 29 failures
    for i in range(29):
        res = engine.process_frame(float(i + 2))
        assert res["state"] == EngineState.RUNNING
        assert res["tracking_lost"] is True
        
    # 30th failure
    res = engine.process_frame(31.0)
    assert res["state"] == EngineState.RUNNING
    assert res["error"] == "camera_unresponsive"
    assert res["consecutive_failures"] == 30
