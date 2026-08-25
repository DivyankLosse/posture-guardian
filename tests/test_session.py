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
