"""
Unit tests for the session analytics recorder.
"""

import pytest
import json
import os
from src.analytics.session import SessionRecorder
from src.scoring.rules import DeviationScore
from src.events.emitter import PostureAlertEvent

def create_score(dev_type: str, flagged: bool):
    return DeviationScore(
        deviation_type=dev_type,
        measured_value=10.0,
        threshold=10.0,
        is_flagged=flagged,
        severity=1.0
    )

def test_first_update():
    """Test 2: First update() call sets session_start but no time accumulated."""
    recorder = SessionRecorder("dummy.json")
    recorder.update({"test_dev": create_score("test_dev", True)}, 10.0)
    
    summary = recorder.get_summary()
    assert summary["session_start"] == 10.0
    assert summary["session_end"] == 10.0
    # No time accumulated since no delta exists
    assert "test_dev" not in summary["deviations"] or summary["deviations"]["test_dev"]["flagged_seconds"] == 0.0

def test_time_accumulation():
    """Test 1: Multiple update calls accumulate time correctly."""
    recorder = SessionRecorder("dummy.json")
    
    # 0.0: first call (sets start)
    recorder.update({"test_dev": create_score("test_dev", True)}, 0.0)
    
    # 1.0: delta=1.0, flagged=True -> flagged_seconds += 1.0
    recorder.update({"test_dev": create_score("test_dev", True)}, 1.0)
    
    # 2.0: delta=1.0, flagged=False -> good_seconds += 1.0
    recorder.update({"test_dev": create_score("test_dev", False)}, 2.0)
    
    # 5.0: delta=3.0, flagged=False -> good_seconds += 3.0
    recorder.update({"test_dev": create_score("test_dev", False)}, 5.0)
    
    summary = recorder.get_summary()
    stats = summary["deviations"]["test_dev"]
    assert stats["flagged_seconds"] == 1.0
    assert stats["good_seconds"] == 4.0
    assert summary["session_end"] == 5.0

def test_multiple_deviations():
    """Test 3: Multiple deviation_types tracked independently."""
    recorder = SessionRecorder("dummy.json")
    
    scores1 = {
        "dev1": create_score("dev1", True),
        "dev2": create_score("dev2", False)
    }
    recorder.update(scores1, 0.0)
    
    # at 2.0
    recorder.update(scores1, 2.0)
    
    summary = recorder.get_summary()
    assert "dev1" in summary["deviations"]
    assert "dev2" in summary["deviations"]
    assert summary["deviations"]["dev1"]["flagged_seconds"] == 2.0
    assert summary["deviations"]["dev2"]["good_seconds"] == 2.0

def test_record_event():
    """Test 4: record_event correctly increments and tracks max duration."""
    recorder = SessionRecorder("dummy.json")
    
    event1 = PostureAlertEvent("test_dev", 1.0, 10.0, 0.0, "")
    recorder.record_event(event1)
    
    event2 = PostureAlertEvent("test_dev", 1.0, 5.0, 0.0, "") # Shorter
    recorder.record_event(event2)
    
    event3 = PostureAlertEvent("test_dev", 1.0, 15.0, 0.0, "") # Longer
    recorder.record_event(event3)
    
    summary = recorder.get_summary()
    stats = summary["deviations"]["test_dev"]
    assert stats["alert_count"] == 3
    assert stats["longest_alert_duration"] == 15.0

def test_unknown_deviation_not_included():
    """Test 5: get_summary does not include unseen deviation types."""
    recorder = SessionRecorder("dummy.json")
    recorder.update({"seen_dev": create_score("seen_dev", True)}, 0.0)
    
    summary = recorder.get_summary()
    assert "seen_dev" in summary["deviations"]
    assert "unseen_dev" not in summary["deviations"]

def test_invalid_delta():
    """Test 6: Out-of-order/duplicate timestamp skipped without corrupting totals."""
    recorder = SessionRecorder("dummy.json")
    
    recorder.update({"test_dev": create_score("test_dev", True)}, 0.0)
    recorder.update({"test_dev": create_score("test_dev", True)}, 2.0) # Delta = 2.0
    
    # Duplicate
    recorder.update({"test_dev": create_score("test_dev", True)}, 2.0) # Delta = 0.0
    
    # Out of order
    recorder.update({"test_dev": create_score("test_dev", True)}, 1.0) # Delta = -1.0
    
    # Resume correctly
    recorder.update({"test_dev": create_score("test_dev", True)}, 4.0) # Delta = 3.0
    
    summary = recorder.get_summary()
    stats = summary["deviations"]["test_dev"]
    # Total flagged = 2.0 + 3.0 = 5.0
    assert stats["flagged_seconds"] == 5.0

def test_save_json(tmp_path):
    """Test 7: save() writes valid JSON that matches get_summary()."""
    out_file = tmp_path / "stats.json"
    recorder = SessionRecorder(str(out_file))
    
    recorder.update({"test_dev": create_score("test_dev", True)}, 0.0)
    recorder.update({"test_dev": create_score("test_dev", True)}, 2.0)
    recorder.record_event(PostureAlertEvent("test_dev", 1.0, 10.0, 0.0, ""))
    
    recorder.save()
    
    assert out_file.exists()
    
    with open(out_file, 'r', encoding='utf-8') as f:
        loaded = json.load(f)
        
    assert loaded == recorder.get_summary()
    assert loaded["deviations"]["test_dev"]["flagged_seconds"] == 2.0
    assert loaded["deviations"]["test_dev"]["alert_count"] == 1


def test_tracking_gap_not_added_to_posture_time():
    """Reproduces bug: a 10-minute tracking gap must count as untracked_seconds,
    not as 10 minutes of flagged or good posture."""
    recorder = SessionRecorder("dummy.json")
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", True)}, 0.0)
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", True)}, 2.0)

    recorder.handle_tracking_lost(2.0)
    # 10 minutes away
    recorder.resume_tracking(602.0)
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", True)}, 602.0)
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", True)}, 604.0)

    summary = recorder.get_summary()
    stats = summary["deviations"]["shoulder_tilt"]
    assert stats["flagged_seconds"] == 4.0
    assert summary["untracked_seconds"] == 600.0
    assert summary["tracked_seconds"] == 4.0


def test_longest_alert_duration_measures_until_recovery():
    """Reproduces bug: longest_alert_duration stayed ~30s even when deviation
    continued for 90s after the reminder fired."""
    recorder = SessionRecorder("dummy.json")
    recorder.update({"slouch": create_score("slouch", True)}, 0.0)
    recorder.update({"slouch": create_score("slouch", True)}, 30.0)
    recorder.record_event(PostureAlertEvent("slouch", 1.5, 30.0, 30.0, ""))
    # User stays slouched until t=90.0, then recovers at t=92.0
    recorder.update({"slouch": create_score("slouch", True)}, 60.0)
    recorder.update({"slouch": create_score("slouch", True)}, 90.0)
    recorder.update({"slouch": create_score("slouch", False)}, 92.0)

    summary = recorder.get_summary()
    assert summary["deviations"]["slouch"]["longest_alert_duration"] >= 90.0


def test_segments_merge_and_antiflicker():
    """Neighbouring equal segments merge and brief blips < min_segment_seconds are filtered."""
    recorder = SessionRecorder("dummy.json", min_segment_seconds=1.0)
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", False)}, 0.0)
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", False)}, 2.0)
    # Brief 0.4s flicker to drifting -> should be absorbed
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", True)}, 2.2)
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", False)}, 2.6)
    # Sustained drifting from 3.0 to 5.0
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", True)}, 3.0)
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", True)}, 4.1)
    recorder.update({"shoulder_tilt": create_score("shoulder_tilt", True)}, 5.0)

    segs = recorder.get_segments()
    assert len(segs) == 2
    assert segs[0] == {"check": "shoulder_tilt", "state": "good", "start": 0.0, "end": 3.0}
    assert segs[1] == {"check": "shoulder_tilt", "state": "drifting", "start": 3.0, "end": 5.0}


def test_session_history_damaged_lines_date_range_and_delete(tmp_path):
    """History appends safely, skips damaged lines, filters by date range, and deletes."""
    from src.analytics.session import (
        read_session_records,
        delete_session_history,
    )

    history_file = tmp_path / "session_history.jsonl"

    rec1 = SessionRecorder(str(tmp_path / "s1.json"), history_path=str(history_file))
    rec1.update({"slouch": create_score("slouch", False)}, 1000.0)
    rec1.update({"slouch": create_score("slouch", False)}, 1010.0)
    rec1.save()

    # Inject a damaged line and a truncated line
    with history_file.open("a", encoding="utf-8") as f:
        f.write("not valid json\n")
        f.write('{"session_id": "broken"\n')

    rec2 = SessionRecorder(str(tmp_path / "s2.json"), history_path=str(history_file))
    rec2.update({"slouch": create_score("slouch", True)}, 2000.0)
    rec2.update({"slouch": create_score("slouch", True)}, 2020.0)
    rec2.save()

    all_recs = read_session_records(path=history_file)
    assert len(all_recs) == 2
    assert all_recs[0].session_id == rec1.session_id
    assert all_recs[1].session_id == rec2.session_id

    filtered = read_session_records(path=history_file, start_ts=1500.0, end_ts=2500.0)
    assert len(filtered) == 1
    assert filtered[0].session_id == rec2.session_id

    assert delete_session_history(path=history_file) is True
    assert not history_file.exists()
    assert read_session_records(path=history_file) == []


def test_longest_alert_duration_ignores_short_blip_within_grace_period():
    """Item 4: A 0.1 s good blip within grace_period_s must not end the alert."""
    recorder = SessionRecorder("dummy.json", grace_period_s=2.0)
    recorder.update({"slouch": create_score("slouch", True)}, 0.0)
    recorder.update({"slouch": create_score("slouch", True)}, 30.0)
    recorder.record_event(PostureAlertEvent("slouch", 1.5, 30.0, 30.0, ""))

    # 100 s slump with a 0.1 s good blip at t=40.0
    recorder.update({"slouch": create_score("slouch", True)}, 39.9)
    recorder.update({"slouch": create_score("slouch", False)}, 40.0)
    recorder.update({"slouch": create_score("slouch", True)}, 40.1)
    recorder.update({"slouch": create_score("slouch", True)}, 100.0)

    summary = recorder.get_summary()
    assert summary["deviations"]["slouch"]["longest_alert_duration"] >= 100.0


def test_longest_alert_duration_excludes_grace_period():
    """Item 4: longest_alert_duration must not include the 2 s grace period after recovery."""
    recorder = SessionRecorder("dummy.json", grace_period_s=2.0)
    recorder.update({"slouch": create_score("slouch", True)}, 0.0)
    recorder.update({"slouch": create_score("slouch", True)}, 30.0)
    recorder.record_event(PostureAlertEvent("slouch", 1.5, 30.0, 30.0, ""))
    recorder.update({"slouch": create_score("slouch", True)}, 100.0)

    # User recovers at t=100.1 and stays good past the 2.0 s grace period
    recorder.update({"slouch": create_score("slouch", False)}, 100.1)
    recorder.update({"slouch": create_score("slouch", False)}, 102.5)

    summary = recorder.get_summary()
    assert summary["deviations"]["slouch"]["longest_alert_duration"] == pytest.approx(100.0)
