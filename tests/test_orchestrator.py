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
    
    # Induce a deviation: shoulder_tilt (verified check)
    bad_pts = dict(perfect_pts)
    bad_pts["right_shoulder"] = (0.7, 0.8)
    extractor.pts_to_return = bad_pts
    
    # Start of deviation
    engine.process_frame(2.0)
    # Sustain deviation past the 5.0 second alert duration
    res2 = engine.process_frame(7.1)
    
    assert "events" in res2
    assert len(events_received) > 0
    assert events_received[0].deviation_type == "shoulder_tilt"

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


def test_engine_10_minute_tracking_loss_adds_zero_posture_time(engine_setup, perfect_pts):
    """Through PostureGuardianEngine: 10-minute loss of tracking adds zero posture time."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)

    # 2 seconds of good posture
    engine.process_frame(2.0)
    engine.process_frame(4.0)

    # 10 minutes of tracking loss
    extractor.pts_to_return = None
    engine.process_frame(5.0)
    engine.process_frame(605.0)

    # Tracking returns
    extractor.pts_to_return = perfect_pts
    engine.process_frame(605.0)
    engine.process_frame(607.0)

    summary = engine._session_recorder.get_summary()
    assert summary["tracked_seconds"] == pytest.approx(4.0)
    assert summary["untracked_seconds"] == pytest.approx(600.0)
    assert summary["deviations"]["shoulder_tilt"]["good_seconds"] == pytest.approx(4.0)
    assert summary["deviations"]["shoulder_tilt"]["flagged_seconds"] == pytest.approx(0.0)


def test_engine_pause_and_resume_keeps_baseline_and_freezes_timers(tmp_path, perfect_pts):
    """pause() releases owned camera, freezes timers, records no posture time; resume() keeps baseline."""
    config_path = tmp_path / "config.yaml"
    config_path.write_text('''
calibration_window_seconds: 1.0
calibration_min_samples: 2
alert_duration_seconds: 5.0
grace_period_seconds: 2.0
''')
    session_path = tmp_path / "session.json"
    camera = MockCamera()
    extractor = MockExtractor()

    engine = PostureGuardianEngine(
        config_path=str(config_path),
        model_path="dummy.task",
        session_output_path=str(session_path),
        camera_capture=camera,
        pose_extractor=extractor,
    )
    # Simulate engine-owned camera for pause/resume release verification
    engine._owns_camera = True

    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)
    baseline_before = dict(engine._baseline)

    # Start a deviation at t=2.0
    bad_pts = dict(perfect_pts)
    bad_pts["right_shoulder"] = (0.7, 0.8)
    extractor.pts_to_return = bad_pts
    engine.process_frame(2.0)
    engine.process_frame(4.0)  # 2s of deviation

    # Pause for 60s
    engine.pause(4.0)
    assert engine.get_state() == EngineState.PAUSED
    assert not camera.is_open
    assert camera.release_called

    # Calling process_frame while paused records nothing
    res_paused = engine.process_frame(30.0)
    assert res_paused["state"] == EngineState.PAUSED

    # Resume at t=64.0
    engine.resume(64.0)
    assert engine.get_state() == EngineState.RUNNING
    assert camera.is_open
    assert engine._baseline == baseline_before

    # At t=65.0..67.5, only 2.5s after resume -> no alert yet (timer restarted on pause)
    res_after = engine.process_frame(65.0)
    assert res_after["events"] == []
    assert engine.process_frame(67.5)["events"] == []

    # At t=70.1, 5.1s after resume -> alert fires
    res_alert = engine.process_frame(70.1)
    assert len(res_alert["events"]) == 1

    summary = engine._session_recorder.get_summary()
    assert summary["untracked_seconds"] == pytest.approx(60.0)
    assert summary["deviations"]["shoulder_tilt"]["flagged_seconds"] == pytest.approx(8.1)


def test_engine_failed_calibration_then_retry(engine_setup, perfect_pts):
    """Failed calibration returns a clear reason and retry_calibration() succeeds without rebuilding."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = None

    engine.start_calibration()
    engine.process_frame(0.0)
    res_fail = engine.process_frame(1.1)

    assert res_fail["state"] == EngineState.IDLE
    assert res_fail["calibration_failed"] is True
    assert res_fail["reason"] == "no_person"

    # Retry without rebuilding engine
    extractor.pts_to_return = perfect_pts
    engine.retry_calibration()
    assert engine.get_state() == EngineState.CALIBRATING

    engine.process_frame(2.0)
    res_ok = engine.process_frame(3.2)
    assert res_ok["state"] == EngineState.RUNNING
    assert res_ok["calibration_complete"] is True


def test_snapshot_always_has_all_checks_json_roundtrip_and_hips_not_visible(engine_setup, perfect_pts, caplog):
    """Snapshot includes all 5 checks, round-trips through JSON, marks forward_head unverified,
    reports hips_not_visible for trunk_lean, and logs Skipping trunk_lean only on state change."""
    from src.orchestrator.snapshot import PostureSnapshot, ALL_CHECKS
    import logging

    engine, camera, extractor, _ = engine_setup
    snapshots = []
    engine.register_snapshot_callback(snapshots.append)

    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)

    # Frame with hips removed
    no_hips_pts = dict(perfect_pts)
    del no_hips_pts["mid_hip"]
    del no_hips_pts["left_hip"]
    del no_hips_pts["right_hip"]
    extractor.pts_to_return = no_hips_pts

    with caplog.at_level(logging.WARNING):
        engine.process_frame(2.0)
        engine.process_frame(2.1)
        engine.process_frame(2.2)

    trunk_warnings = [r for r in caplog.records if "Skipping trunk_lean" in r.message]
    assert len(trunk_warnings) == 1

    snap = snapshots[-1]
    assert set(snap.checks.keys()) == set(ALL_CHECKS)
    assert snap.checks["trunk_lean"].status == "unavailable"
    assert snap.checks["trunk_lean"].unavailable_reason == "hips_not_visible"
    assert snap.checks["forward_head"].label_verified is False
    assert snap.checks["shoulder_tilt"].label_verified is True

    # JSON round-trip
    restored = PostureSnapshot.from_json(snap.to_json())
    assert restored.to_dict() == snap.to_dict()

def test_process_frame_after_stopped(engine_setup):
    """Test 10: process_frame() raises if called after STOPPED."""
    engine, _, _, _ = engine_setup
    engine.stop()
    
    with pytest.raises(RuntimeError, match="Engine has been shut down"):
        engine.process_frame(0.0)


def test_recalibrate_failed_calibration_and_10_min_wait_is_untracked(engine_setup, perfect_pts):
    """Item 1: Time spent calibrating, idle after failed calibration, and retrying is untracked."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)

    # 10 s of real flagged tracking (shoulder_tilt)
    bad_pts = dict(perfect_pts)
    bad_pts["right_shoulder"] = (0.7, 0.8)
    extractor.pts_to_return = bad_pts
    engine.process_frame(2.0)
    engine.process_frame(12.0)

    # Recalibrate and fail calibration
    engine.recalibrate()
    extractor.pts_to_return = None
    engine.process_frame(13.0)
    res_fail = engine.process_frame(14.5)
    assert res_fail["state"] == EngineState.IDLE
    assert res_fail["calibration_failed"] is True

    # Wait 10 minutes, then retry and succeed
    extractor.pts_to_return = perfect_pts
    engine.retry_calibration()
    engine.process_frame(614.5)
    res_ok = engine.process_frame(616.0)
    assert res_ok["state"] == EngineState.RUNNING

    # Run 1 s of real tracking
    extractor.pts_to_return = bad_pts
    engine.process_frame(616.5)
    engine.process_frame(617.5)

    summary = engine._session_recorder.get_summary()
    assert summary["deviations"]["shoulder_tilt"]["flagged_seconds"] == pytest.approx(11.0)
    assert summary["tracked_seconds"] == pytest.approx(11.0)
    assert summary["untracked_seconds"] >= 604.0


def test_failed_calibration_releases_owned_camera_and_idle_process_frame_returns_state(engine_setup, perfect_pts):
    """Item 2: Failed calibration releases owned camera; IDLE process_frame returns clear state;
    retry_calibration reopens camera."""
    engine, camera, extractor, _ = engine_setup
    engine._owns_camera = True
    extractor.pts_to_return = None

    engine.start_calibration()
    assert camera.is_open
    engine.process_frame(0.0)
    res_fail = engine.process_frame(1.1)

    assert res_fail["state"] == EngineState.IDLE
    assert res_fail["calibration_failed"] is True
    assert not camera.is_open
    assert camera.release_called

    # Subsequent process_frame while IDLE after failure does not raise RuntimeError
    res_idle = engine.process_frame(2.0)
    assert res_idle["state"] == EngineState.IDLE
    assert res_idle["calibration_failed"] is True
    assert res_idle["reason"] == "no_person"

    # retry_calibration reopens camera and succeeds
    extractor.pts_to_return = perfect_pts
    engine.retry_calibration()
    assert camera.is_open
    engine.process_frame(3.0)
    res_ok = engine.process_frame(4.2)
    assert res_ok["state"] == EngineState.RUNNING


def test_recalibrate_while_paused_reopens_camera_and_closes_pause_gap(engine_setup, perfect_pts):
    """Item 3: recalibrate() while PAUSED reopens owned camera, clears pause state, and closes gap."""
    engine, camera, extractor, _ = engine_setup
    engine._owns_camera = True
    extractor.pts_to_return = perfect_pts

    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)
    engine.process_frame(2.0)
    engine.process_frame(4.0)

    engine.pause(4.0)
    assert engine.get_state() == EngineState.PAUSED
    assert not camera.is_open

    engine.recalibrate()
    assert engine.get_state() == EngineState.CALIBRATING
    assert camera.is_open
    assert engine._pre_pause_state is None
    assert engine._paused_at is None

    engine.process_frame(14.0)
    res = engine.process_frame(15.2)
    assert res["state"] == EngineState.RUNNING

    engine.process_frame(16.0)
    engine.process_frame(18.0)

    summary = engine._session_recorder.get_summary()
    assert summary["tracked_seconds"] == pytest.approx(4.0)
    assert summary["untracked_seconds"] == pytest.approx(12.0)


def test_paused_resumed_and_stopped_snapshots(engine_setup, perfect_pts):
    """Items 5 & 6: paused/resumed snapshots use tracking='not_tracking', and stop() emits final snapshot."""
    engine, camera, extractor, _ = engine_setup
    snapshots = []
    engine.register_snapshot_callback(snapshots.append)
    extractor.pts_to_return = perfect_pts

    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)

    engine.pause(2.0)
    assert snapshots[-1].engine_state == "paused"
    assert snapshots[-1].tracking == "not_tracking"

    res_paused = engine.process_frame(3.0)
    assert res_paused["snapshot"].tracking == "not_tracking"

    engine.resume(5.0)
    assert snapshots[-1].engine_state == "running"
    assert snapshots[-1].tracking == "not_tracking"

    engine.stop(6.0)
    assert snapshots[-1].engine_state == "stopped"
    assert snapshots[-1].tracking == "not_tracking"


def test_sustained_drift_restarts_after_pause_tracking_loss_and_recalibrate(engine_setup, perfect_pts):
    """Item 1: Sustained drift timer restarts from 0 after pause/resume, tracking loss, and recalibrate."""
    bad_pts = dict(perfect_pts)
    bad_pts["right_shoulder"] = (0.7, 0.8)

    # Case A: pause/resume (alert_duration_seconds = 5.0 in fixture)
    engine, camera, extractor, _ = engine_setup
    alerts = []
    engine.register_alert_callback(alerts.append)
    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)

    extractor.pts_to_return = bad_pts
    engine.process_frame(2.0)
    engine.process_frame(5.0)  # 3.0 s of drift
    engine.pause(5.0)
    engine.resume(65.0)

    # 3.0 s after resume (total 6.0 s if not reset) must NOT alert
    engine.process_frame(65.0)
    engine.process_frame(68.0)
    assert alerts == []

    # Full 5.0 s after resume DOES alert
    engine.process_frame(70.1)
    assert len(alerts) == 1

    # Case B: tracking loss
    alerts.clear()
    engine.process_frame(71.0)
    extractor.pts_to_return = None
    engine.process_frame(72.0)
    extractor.pts_to_return = bad_pts
    engine.process_frame(80.0)
    engine.process_frame(83.0)  # 3.0 s after recovery
    assert alerts == []
    engine.process_frame(85.1)  # 5.1 s after recovery
    assert len(alerts) == 1

    # Case C: recalibrate
    alerts.clear()
    engine.recalibrate()
    extractor.pts_to_return = perfect_pts
    engine.process_frame(86.0)
    engine.process_frame(87.2)
    extractor.pts_to_return = bad_pts
    engine.process_frame(88.0)
    engine.process_frame(91.0)  # 3.0 s after recalibrate
    assert alerts == []
    engine.process_frame(93.1)  # 5.1 s after recalibrate
    assert len(alerts) == 1


def test_unverified_checks_excluded_from_alerts_stats_and_marked_unverified(engine_setup, perfect_pts):
    """Item 2: forward_head (in UNVERIFIED_LABEL_CHECKS) sends no alerts, is excluded
    from SessionRecorder/segments/history, and has status='unavailable',
    unavailable_reason='unverified_method' in PostureSnapshot."""
    engine, camera, extractor, _ = engine_setup
    alerts = []
    engine.register_alert_callback(alerts.append)

    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)

    # Induce large forward_head shift only
    ears_off = dict(perfect_pts)
    ears_off["mid_ear"] = (0.7, 0.2)
    extractor.pts_to_return = ears_off
    engine.process_frame(2.0)
    engine.process_frame(10.0)

    assert alerts == []
    summary = engine.get_session_summary(10.0)
    assert "forward_head" not in summary["deviations"]
    assert all(s["check"] != "forward_head" for s in summary["segments"])

    snap = engine.get_last_snapshot()
    fh = snap.checks["forward_head"]
    assert fh.status == "unavailable"
    assert fh.unavailable_reason == "unverified_method"
    assert fh.label_verified is False


def test_get_session_summary_returns_running_summary(engine_setup, perfect_pts):
    """Item 3: PostureGuardianEngine.get_session_summary() returns running session summary."""
    engine, camera, extractor, _ = engine_setup
    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)
    engine.process_frame(2.0)
    engine.process_frame(5.0)

    summary = engine.get_session_summary(5.0)
    assert summary == engine._session_recorder.get_summary(5.0)
    assert summary["tracked_seconds"] == pytest.approx(3.0)


def test_single_dropped_frame_every_20s_during_constant_tilt_still_alerts(tmp_path, perfect_pts):
    """One lost frame every 20 s during a 10 min constant shoulder tilt must still alert,
    and lost time must not count as deviation time."""
    config_path = tmp_path / "config.yaml"
    config_path.write_text('''
camera_index: 0
target_fps: 15
calibration_window_seconds: 1.0
calibration_min_samples: 2
alert_duration_seconds: 30.0
grace_period_seconds: 2.0
''')
    camera = MockCamera()
    extractor = MockExtractor()
    engine = PostureGuardianEngine(
        config_path=str(config_path),
        model_path="dummy.task",
        session_output_path=str(tmp_path / "session.json"),
        camera_capture=camera,
        pose_extractor=extractor,
    )
    alerts = []
    engine.register_alert_callback(alerts.append)

    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)

    bad_pts = dict(perfect_pts)
    bad_pts["right_shoulder"] = (0.7, 0.8)

    # Simulate 10 min (600 s) at 1 s steps with one dropped frame every 20 s (1 s gap)
    t = 2.0
    dropped_seconds = 0.0
    while t < 602.0:
        if int(t - 2.0) > 0 and int(t - 2.0) % 20 == 0:
            extractor.pts_to_return = None
            engine.process_frame(t)
            dropped_seconds += 1.0
        else:
            extractor.pts_to_return = bad_pts
            engine.process_frame(t)
        t += 1.0
    extractor.pts_to_return = bad_pts
    engine.process_frame(602.0)

    assert len(alerts) == 1
    summary = engine.get_session_summary()
    assert summary["untracked_seconds"] == pytest.approx(dropped_seconds)
    assert summary["deviations"]["shoulder_tilt"]["flagged_seconds"] == pytest.approx(600.0 - 2.0 * dropped_seconds)


def test_tracking_loss_longer_than_grace_period_restarts_window_and_excludes_lost_time(tmp_path, perfect_pts):
    """A tracking loss >= TRACKING_LOSS_RESET_GRACE_SECONDS restarts the 30 s window,
    and lost time is not counted as deviation time."""
    from src.orchestrator.engine import TRACKING_LOSS_RESET_GRACE_SECONDS

    config_path = tmp_path / "config.yaml"
    config_path.write_text('''
calibration_window_seconds: 1.0
calibration_min_samples: 2
alert_duration_seconds: 30.0
grace_period_seconds: 2.0
''')
    camera = MockCamera()
    extractor = MockExtractor()
    engine = PostureGuardianEngine(
        config_path=str(config_path),
        model_path="dummy.task",
        session_output_path=str(tmp_path / "session.json"),
        camera_capture=camera,
        pose_extractor=extractor,
    )
    alerts = []
    engine.register_alert_callback(alerts.append)

    extractor.pts_to_return = perfect_pts
    engine.start_calibration()
    engine.process_frame(0.0)
    engine.process_frame(1.1)

    bad_pts = dict(perfect_pts)
    bad_pts["right_shoulder"] = (0.7, 0.8)
    extractor.pts_to_return = bad_pts

    # 20 s of tilt
    engine.process_frame(2.0)
    engine.process_frame(22.0)
    assert alerts == []

    # Loss longer than grace period (e.g. grace + 1.0 s)
    extractor.pts_to_return = None
    engine.process_frame(22.0)
    loss_duration = TRACKING_LOSS_RESET_GRACE_SECONDS + 1.0
    t_recover = 22.0 + loss_duration
    extractor.pts_to_return = bad_pts
    engine.process_frame(t_recover)

    # 15 s after recovery (total 35 s of tilt, but window restarted) -> no alert yet
    engine.process_frame(t_recover + 15.0)
    assert alerts == []

    # Full 30 s after recovery -> alert fires
    engine.process_frame(t_recover + 30.1)
    assert len(alerts) == 1

    summary = engine.get_session_summary()
    assert summary["untracked_seconds"] == pytest.approx(loss_duration)
    assert summary["deviations"]["shoulder_tilt"]["flagged_seconds"] == pytest.approx(20.0 + 30.1)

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
