"""
Unit tests for the decision engine state machine.
"""

import pytest
from src.scoring.rules import DeviationScore
from src.engine.decision import DecisionEngine

def create_score(flagged: bool, severity: float = 1.0):
    """Helper to create a synthetic DeviationScore."""
    return DeviationScore(
        deviation_type="test_dev",
        measured_value=10.0,
        threshold=10.0,
        is_flagged=flagged,
        severity=severity
    )

def test_scenario_1_exact_duration():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    # 0.0: Flagged -> TIMING
    events = engine.update({"test_dev": create_score(True)}, 0.0)
    assert len(events) == 0
    assert engine.get_state("test_dev") == "TIMING"
    
    # 2.0: Flagged -> TIMING
    events = engine.update({"test_dev": create_score(True)}, 2.0)
    assert len(events) == 0
    
    # 3.0: Flagged -> ALERTED
    events = engine.update({"test_dev": create_score(True)}, 3.0)
    assert len(events) == 1
    assert engine.get_state("test_dev") == "ALERTED"
    assert events[0].duration_seconds == 3.0

def test_scenario_2_corrects_early():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    events = engine.update({"test_dev": create_score(True)}, 0.0) # TIMING
    events = engine.update({"test_dev": create_score(False)}, 1.0) # GRACE
    assert engine.get_state("test_dev") == "GRACE"
    
    events = engine.update({"test_dev": create_score(False)}, 2.0) # GRACE
    
    events = engine.update({"test_dev": create_score(False)}, 3.0) # NEUTRAL
    assert engine.get_state("test_dev") == "NEUTRAL"
    assert len(events) == 0

def test_scenario_3_brief_correction_within_grace():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    engine.update({"test_dev": create_score(True)}, 0.0) # TIMING
    engine.update({"test_dev": create_score(False)}, 1.0) # GRACE
    
    # 2.0: re-flagged within grace -> TIMING
    engine.update({"test_dev": create_score(True)}, 2.0)
    assert engine.get_state("test_dev") == "TIMING"
    
    # 3.0: flagged -> fires event at start_time (0.0) + 3.0
    events = engine.update({"test_dev": create_score(True)}, 3.0)
    assert len(events) == 1
    assert engine.get_state("test_dev") == "ALERTED"
    assert events[0].duration_seconds == 3.0

def test_scenario_4_correction_exceeds_grace():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    engine.update({"test_dev": create_score(True)}, 0.0) # TIMING
    engine.update({"test_dev": create_score(False)}, 1.0) # GRACE
    
    # 3.0: grace expires -> NEUTRAL
    engine.update({"test_dev": create_score(False)}, 3.0)
    assert engine.get_state("test_dev") == "NEUTRAL"
    
    # 4.0: flagged again -> TIMING (new start_time = 4.0)
    engine.update({"test_dev": create_score(True)}, 4.0)
    
    # 6.0: hasn't reached 3.0 duration yet
    events = engine.update({"test_dev": create_score(True)}, 6.0)
    assert len(events) == 0
    
    # 7.0: reaches 3.0 duration
    events = engine.update({"test_dev": create_score(True)}, 7.0)
    assert len(events) == 1
    assert events[0].duration_seconds == 3.0

def test_scenario_5_no_duplicate_events():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    engine.update({"test_dev": create_score(True)}, 0.0)
    events1 = engine.update({"test_dev": create_score(True)}, 3.0) # ALERTED
    assert len(events1) == 1
    
    # 4.0: still flagged -> ALERTED
    events2 = engine.update({"test_dev": create_score(True)}, 4.0)
    assert len(events2) == 0
    assert engine.get_state("test_dev") == "ALERTED"

def test_scenario_6_new_alert_after_full_reset():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    engine.update({"test_dev": create_score(True)}, 0.0)
    engine.update({"test_dev": create_score(True)}, 3.0) # ALERTED
    
    # 4.0: correct -> GRACE (deadline = 6.0)
    engine.update({"test_dev": create_score(False)}, 4.0)
    
    # 6.0: grace expires -> NEUTRAL
    engine.update({"test_dev": create_score(False)}, 6.0)
    assert engine.get_state("test_dev") == "NEUTRAL"
    
    # 7.0: flagged -> TIMING (start_time = 7.0)
    engine.update({"test_dev": create_score(True)}, 7.0)
    
    # 10.0: flagged -> ALERTED (duration = 3.0)
    events = engine.update({"test_dev": create_score(True)}, 10.0)
    assert len(events) == 1
    assert events[0].timestamp == 10.0

def test_scenario_7_tracking_lost():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    engine.update({"test_dev": create_score(True)}, 0.0) # TIMING (start=0)
    
    # Tracking lost from 1.0 to 10.0 (gap = 9.0)
    engine.handle_tracking_lost(1.0)
    engine.resume_tracking(10.0)
    
    # Note: resume_tracking pushes start_time forward by 9.0 -> new start_time = 9.0
    # Next frame at 11.0: duration = 11.0 - 9.0 = 2.0 (no alert yet)
    events = engine.update({"test_dev": create_score(True)}, 11.0)
    assert len(events) == 0
    assert engine.get_state("test_dev") == "TIMING"
    
    # Next frame at 12.0: duration = 12.0 - 9.0 = 3.0 -> ALERTED
    events = engine.update({"test_dev": create_score(True)}, 12.0)
    assert len(events) == 1
    assert events[0].duration_seconds == 3.0

def test_scenario_8_multiple_deviations():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    scores = {
        "trunk_lean": DeviationScore("trunk_lean", 10.0, 10.0, True, 1.0),
        "shoulder_tilt": DeviationScore("shoulder_tilt", 10.0, 10.0, True, 1.0)
    }
    engine.update(scores, 0.0) # Both TIMING
    
    # 1.0: trunk_lean still bad, shoulder_tilt good
    scores = {
        "trunk_lean": DeviationScore("trunk_lean", 10.0, 10.0, True, 1.0),
        "shoulder_tilt": DeviationScore("shoulder_tilt", 10.0, 10.0, False, 1.0)
    }
    engine.update(scores, 1.0)
    assert engine.get_state("trunk_lean") == "TIMING"
    assert engine.get_state("shoulder_tilt") == "GRACE"
    
    # 3.0: trunk_lean fires, shoulder_tilt grace expires
    scores = {
        "trunk_lean": DeviationScore("trunk_lean", 10.0, 10.0, True, 1.0),
        "shoulder_tilt": DeviationScore("shoulder_tilt", 10.0, 10.0, False, 1.0)
    }
    events = engine.update(scores, 3.0)
    assert len(events) == 1
    assert events[0].deviation_type == "trunk_lean"
    assert engine.get_state("trunk_lean") == "ALERTED"
    assert engine.get_state("shoulder_tilt") == "NEUTRAL"

def test_scenario_9_live_bug_no_duplicate_alert_after_brief_correction():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    # 0.0: Flagged -> TIMING
    engine.update({"test_dev": create_score(True)}, 0.0)
    
    # 3.0: Flagged -> ALERTED (fires first alert)
    events = engine.update({"test_dev": create_score(True)}, 3.0)
    assert len(events) == 1
    assert engine.get_state("test_dev") == "ALERTED"
    assert engine.states["test_dev"].already_alerted == True
    
    # 4.0: Not flagged -> GRACE (starts grace period, already_alerted still True)
    events = engine.update({"test_dev": create_score(False)}, 4.0)
    assert len(events) == 0
    assert engine.get_state("test_dev") == "GRACE"
    
    # 5.0: Re-flagged within grace -> TIMING (already_alerted still True)
    events = engine.update({"test_dev": create_score(True)}, 5.0)
    assert len(events) == 0
    assert engine.get_state("test_dev") == "TIMING"
    
    # 10.0: Flagged long past threshold (duration = 10.0 - 0.0 = 10.0)
    # Should NOT fire another event because already_alerted is True
    events = engine.update({"test_dev": create_score(True)}, 10.0)
    assert len(events) == 0
    assert engine.get_state("test_dev") == "TIMING"

def test_scenario_10_full_legitimate_reset():
    engine = DecisionEngine(alert_duration_s=3.0, grace_period_s=2.0)
    
    # 0.0: Flagged -> TIMING
    engine.update({"test_dev": create_score(True)}, 0.0)
    
    # 3.0: Flagged -> ALERTED (fires first alert)
    events = engine.update({"test_dev": create_score(True)}, 3.0)
    assert len(events) == 1
    assert engine.get_state("test_dev") == "ALERTED"
    
    # 4.0: Not flagged -> GRACE
    engine.update({"test_dev": create_score(False)}, 4.0)
    
    # 7.0: Grace expired (4.0 + 2.0 = 6.0) -> NEUTRAL
    events = engine.update({"test_dev": create_score(False)}, 7.0)
    assert engine.get_state("test_dev") == "NEUTRAL"
    assert engine.states["test_dev"].already_alerted == False
    
    # 8.0: Flagged again -> TIMING (new start_time = 8.0)
    events = engine.update({"test_dev": create_score(True)}, 8.0)
    assert len(events) == 0
    assert engine.get_state("test_dev") == "TIMING"
    
    # 10.0: Flagged again, duration = 2.0 (no alert yet)
    events = engine.update({"test_dev": create_score(True)}, 10.0)
    assert len(events) == 0
    
    # 11.0: Flagged again, duration = 3.0 (fires NEW alert)
    events = engine.update({"test_dev": create_score(True)}, 11.0)
    assert len(events) == 1
    assert engine.get_state("test_dev") == "ALERTED"
    assert events[0].duration_seconds == 3.0
    assert events[0].timestamp == 11.0
