"""
Unit tests for the calibration manager.
"""

import pytest
from src.engine.calibration import CalibrationManager

def create_synthetic_pts(fh_offset: float = 0.1, slouch_dist: float = 0.2, shoulder_w: float = 0.5):
    """
    Creates a synthetic points dictionary that results in predictable metrics.
    
    forward_head_offset_pct = (abs(mid_ear.x - mid_shoulder.x) / shoulder_width) * 100
    slouch_distance_pct = (abs(mid_shoulder.y - nose.y) / shoulder_width) * 100
    """
    return {
        "left_shoulder": (0.5 - shoulder_w/2, 0.5),
        "right_shoulder": (0.5 + shoulder_w/2, 0.5),
        "mid_shoulder": (0.5, 0.5),
        "mid_ear": (0.5 + fh_offset, 0.2), # fh_offset_pct = (fh_offset / shoulder_w) * 100
        "nose": (0.5, 0.5 - slouch_dist),  # slouch_distance_pct = (slouch_dist / shoulder_w) * 100
        "left_ear": (0.4, 0.2), # Not strictly needed for calibration math but realistic
        "right_ear": (0.6, 0.2) # Not strictly needed
    }

def test_happy_path():
    """Test 1: Happy path - window elapses and enough valid samples collected."""
    mgr = CalibrationManager(window_seconds=4.0, min_samples=2)
    
    # Sample 1: fh_offset=0.1, shoulder_w=0.5 -> 20%. slouch_dist=0.2, shoulder_w=0.5 -> 40%
    pts1 = create_synthetic_pts(fh_offset=0.1, slouch_dist=0.2, shoulder_w=0.5)
    mgr.add_sample(pts1, 0.0)
    
    # Not enough time yet
    assert not mgr.is_complete()
    assert not mgr.failed()
    
    # Sample 2: fh_offset=0.2 -> 40%. slouch_dist=0.3 -> 60%
    pts2 = create_synthetic_pts(fh_offset=0.2, slouch_dist=0.3, shoulder_w=0.5)
    mgr.add_sample(pts2, 4.0)
    
    # Time elapsed (4.0s) and enough samples (2)
    assert mgr.is_complete()
    assert not mgr.failed()
    
    baseline = mgr.get_baseline()
    assert baseline is not None
    # Averages: fh = (20 + 40)/2 = 30%. slouch = (40 + 60)/2 = 50%.
    assert baseline["forward_head_offset_pct"] == pytest.approx(30.0)
    assert baseline["slouch_distance_pct"] == pytest.approx(50.0)

def test_mixed_none_samples():
    """Test 2: Some None samples mixed in among valid ones."""
    mgr = CalibrationManager(window_seconds=4.0, min_samples=2)
    
    pts = create_synthetic_pts(fh_offset=0.1, slouch_dist=0.2, shoulder_w=0.5)
    
    mgr.add_sample(pts, 0.0)
    mgr.add_sample(None, 2.0)
    mgr.add_sample(None, 3.0)
    mgr.add_sample(pts, 4.0)
    
    assert mgr.is_complete()
    assert not mgr.failed()
    
    baseline = mgr.get_baseline()
    assert baseline is not None
    assert baseline["forward_head_offset_pct"] == pytest.approx(20.0)
    assert baseline["slouch_distance_pct"] == pytest.approx(40.0)

def test_failed_calibration():
    """Test 3: window_seconds elapses but fewer than min_samples valid samples collected."""
    mgr = CalibrationManager(window_seconds=4.0, min_samples=3)
    
    pts = create_synthetic_pts(fh_offset=0.1, slouch_dist=0.2, shoulder_w=0.5)
    
    mgr.add_sample(pts, 0.0)
    mgr.add_sample(None, 2.0)
    mgr.add_sample(pts, 4.0)
    
    # Time elapsed (4.0s) but only 2 valid samples (needs 3)
    assert not mgr.is_complete()
    assert mgr.failed()
    assert mgr.get_baseline() is None

def test_get_baseline_before_complete():
    """Test 4: Calling get_baseline() before is_complete() is True."""
    mgr = CalibrationManager(window_seconds=4.0, min_samples=2)
    
    mgr.add_sample(create_synthetic_pts(), 0.0)
    mgr.add_sample(create_synthetic_pts(), 2.0)
    
    # 2 samples, but only 2.0s elapsed (needs 4.0)
    assert not mgr.is_complete()
    assert mgr.get_baseline() is None

def test_reset():
    """Test 5: reset() correctly clears state."""
    mgr = CalibrationManager(window_seconds=4.0, min_samples=1)
    
    mgr.add_sample(create_synthetic_pts(), 0.0)
    mgr.add_sample(create_synthetic_pts(), 4.0)
    
    assert mgr.is_complete()
    assert mgr.get_baseline() is not None
    
    mgr.reset()
    assert not mgr.is_complete()
    assert not mgr.failed()
    assert mgr.get_baseline() is None

def test_degenerate_shoulder_width():
    """Edge Case: Zero shoulder width doesn't crash or count as a valid sample."""
    mgr = CalibrationManager(window_seconds=4.0, min_samples=1)
    
    # Shoulder width = 0
    pts = create_synthetic_pts(fh_offset=0.1, slouch_dist=0.2, shoulder_w=0.0)
    mgr.add_sample(pts, 0.0)
    mgr.add_sample(pts, 4.0)
    
    # Should not count as valid samples due to zero width
    assert not mgr.is_complete()
    assert mgr.failed()
