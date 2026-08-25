"""
Unit tests for the PoseExtractor logic.
"""

import pytest
from src.pose.extractor import _process_landmarks, REQUIRED_LANDMARKS, OPTIONAL_LANDMARKS

class DummyNormalizedLandmark:
    def __init__(self, x, y, visibility):
        self.x = x
        self.y = y
        self.visibility = visibility

def create_perfect_raw_landmarks(vis=1.0, left_hip_vis=None, right_hip_vis=None):
    if left_hip_vis is None:
        left_hip_vis = vis
    if right_hip_vis is None:
        right_hip_vis = vis
        
    lms = [DummyNormalizedLandmark(0.0, 0.0, 0.0) for _ in range(33)]
    
    lms[REQUIRED_LANDMARKS["nose"]] = DummyNormalizedLandmark(0.5, 0.2, vis)
    lms[REQUIRED_LANDMARKS["left_ear"]] = DummyNormalizedLandmark(0.4, 0.2, vis)
    lms[REQUIRED_LANDMARKS["right_ear"]] = DummyNormalizedLandmark(0.6, 0.2, vis)
    lms[REQUIRED_LANDMARKS["left_shoulder"]] = DummyNormalizedLandmark(0.3, 0.5, vis)
    lms[REQUIRED_LANDMARKS["right_shoulder"]] = DummyNormalizedLandmark(0.7, 0.5, vis)
    
    lms[OPTIONAL_LANDMARKS["left_hip"]] = DummyNormalizedLandmark(0.4, 0.8, left_hip_vis)
    lms[OPTIONAL_LANDMARKS["right_hip"]] = DummyNormalizedLandmark(0.6, 0.8, right_hip_vis)
    
    return lms

def test_process_landmarks_all_visible():
    """Test 2: All 5 required AND both hips have high visibility -> mid_hip included."""
    raw = create_perfect_raw_landmarks(vis=1.0)
    pts = _process_landmarks(raw, min_visibility=0.5)
    
    assert pts is not None
    assert len(pts) == 10  # 5 req + 2 optional + 3 midpoints
    
    assert "mid_hip" in pts
    assert "left_hip" in pts
    assert "right_hip" in pts
    assert pts["mid_hip"] == (0.5, 0.8)

def test_process_landmarks_hips_not_visible():
    """Test 1: Required visible, both hips low visibility -> mid_hip ABSENT."""
    raw = create_perfect_raw_landmarks(vis=1.0, left_hip_vis=0.2, right_hip_vis=0.2)
    pts = _process_landmarks(raw, min_visibility=0.5)
    
    assert pts is not None
    assert "mid_hip" not in pts
    assert "left_hip" not in pts
    assert "right_hip" not in pts
    # 5 req + 2 midpoints (shoulder, ear) = 7
    assert len(pts) == 7

def test_process_landmarks_one_hip_not_visible():
    """Test 3: Required visible, one hip low visibility -> mid_hip ABSENT."""
    raw = create_perfect_raw_landmarks(vis=1.0, left_hip_vis=0.2, right_hip_vis=1.0)
    pts = _process_landmarks(raw, min_visibility=0.5)
    
    assert pts is not None
    assert "mid_hip" not in pts
    assert "left_hip" not in pts
    assert "right_hip" in pts
    assert len(pts) == 8

def test_process_landmarks_one_required_low_visibility():
    """One required landmark has low visibility -> returns None."""
    raw = create_perfect_raw_landmarks(vis=1.0)
    raw[REQUIRED_LANDMARKS["left_shoulder"]].visibility = 0.2
    
    pts = _process_landmarks(raw, min_visibility=0.5)
    assert pts is None

def test_process_landmarks_exact_threshold():
    """Visibility exactly AT the threshold (0.5) -> counts as passing (>=)."""
    raw = create_perfect_raw_landmarks(vis=0.5)
    pts = _process_landmarks(raw, min_visibility=0.5)
    assert pts is not None

def test_process_landmarks_custom_threshold():
    """Custom min_visibility passed -> confirmed threshold is configurable."""
    raw = create_perfect_raw_landmarks(vis=0.7)
    
    pts_strict = _process_landmarks(raw, min_visibility=0.8)
    assert pts_strict is None
    
    pts_relaxed = _process_landmarks(raw, min_visibility=0.6)
    assert pts_relaxed is not None
