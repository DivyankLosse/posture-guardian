"""
Test suite for posture scoring rules.
"""

import pytest
import math
from src.scoring.rules import (
    check_lateral_head_tilt,
    check_shoulder_tilt,
    check_trunk_lean,
    check_forward_head,
    check_slouch,
    compute_front_scores,
    DeviationScore
)

@pytest.fixture
def perfect_posture_pts():
    """Returns a synthetic dictionary of points representing perfect posture."""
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

@pytest.fixture
def perfect_baseline():
    """Returns a synthetic baseline for the perfect posture."""
    return {
        "forward_head_offset_pct": 0.0,
        "slouch_distance_pct": 50.0
    }

def test_perfect_posture(perfect_posture_pts, perfect_baseline):
    config = {}
    scores = compute_front_scores(perfect_posture_pts, perfect_baseline, config)
    
    assert len(scores) == 5
    for key, score in scores.items():
        assert not score.is_flagged
        assert score.measured_value == 0.0
        assert score.severity == 0.0

def test_lateral_head_tilt(perfect_posture_pts):
    pts = dict(perfect_posture_pts)
    pts["left_ear"] = (0.4, 0.2)
    pts["right_ear"] = (0.6, 0.4)
    
    score = check_lateral_head_tilt(pts, threshold_deg=10.0)
    assert score.is_flagged
    assert math.isclose(score.measured_value, 45.0, abs_tol=1e-5)
    
    score_ok = check_lateral_head_tilt(pts, threshold_deg=50.0)
    assert not score_ok.is_flagged

def test_shoulder_tilt(perfect_posture_pts):
    pts = dict(perfect_posture_pts)
    pts["left_shoulder"] = (0.3, 0.4)
    pts["right_shoulder"] = (0.7, 0.8)
    
    score = check_shoulder_tilt(pts, threshold_deg=15.0)
    assert score.is_flagged
    assert math.isclose(score.measured_value, 45.0, abs_tol=1e-5)
    
    score_ok = check_shoulder_tilt(pts, threshold_deg=50.0)
    assert not score_ok.is_flagged

def test_trunk_lean(perfect_posture_pts):
    pts = dict(perfect_posture_pts)
    pts["mid_hip"] = (0.9, 0.8)
    
    score = check_trunk_lean(pts, threshold_deg=20.0)
    assert score.is_flagged
    assert math.isclose(score.measured_value, 45.0, abs_tol=1e-5)
    
    score_ok = check_trunk_lean(pts, threshold_deg=50.0)
    assert not score_ok.is_flagged

def test_trunk_lean_no_mid_hip(perfect_posture_pts):
    pts = dict(perfect_posture_pts)
    del pts["mid_hip"]
    with pytest.raises(ValueError, match="mid_hip not available"):
        check_trunk_lean(pts, threshold_deg=20.0)

def test_forward_head(perfect_posture_pts, perfect_baseline):
    pts = dict(perfect_posture_pts)
    pts["mid_ear"] = (0.6, 0.2)
    
    score = check_forward_head(pts, perfect_baseline, threshold_pct=15.0)
    assert score.is_flagged
    assert math.isclose(score.measured_value, 25.0, abs_tol=1e-5)
    
    score_ok = check_forward_head(pts, perfect_baseline, threshold_pct=30.0)
    assert not score_ok.is_flagged
    
def test_forward_head_no_baseline(perfect_posture_pts):
    with pytest.raises(ValueError):
        check_forward_head(perfect_posture_pts, None)
    with pytest.raises(ValueError):
        check_forward_head(perfect_posture_pts, {"wrong_key": 10.0})

def test_slouch(perfect_posture_pts, perfect_baseline):
    pts = dict(perfect_posture_pts)
    pts["nose"] = (0.5, 0.3)
    
    score = check_slouch(pts, perfect_baseline, threshold_pct=15.0)
    assert score.is_flagged
    assert math.isclose(score.measured_value, 25.0, abs_tol=1e-5)
    
    score_ok = check_slouch(pts, perfect_baseline, threshold_pct=30.0)
    assert not score_ok.is_flagged

def test_slouch_no_baseline(perfect_posture_pts):
    with pytest.raises(ValueError):
        check_slouch(perfect_posture_pts, None)
    with pytest.raises(ValueError):
        check_slouch(perfect_posture_pts, {"wrong_key": 10.0})

def test_compute_front_scores_no_baseline(perfect_posture_pts):
    scores = compute_front_scores(perfect_posture_pts, None, config={})
    
    assert len(scores) == 3
    assert "lateral_head_tilt" in scores
    assert "shoulder_tilt" in scores
    assert "trunk_lean" in scores
    assert "forward_head" not in scores
    assert "slouch" not in scores

def test_compute_front_scores_no_mid_hip(perfect_posture_pts, perfect_baseline):
    pts = dict(perfect_posture_pts)
    del pts["mid_hip"]
    
    scores = compute_front_scores(pts, perfect_baseline, config={})
    
    assert len(scores) == 4
    assert "lateral_head_tilt" in scores
    assert "shoulder_tilt" in scores
    assert "forward_head" in scores
    assert "slouch" in scores
    assert "trunk_lean" not in scores
