from typing import Optional
import pytest
from yoga.scoring.side_rules import _lower_ankle_rule, _bent_knee_rule, _lower_wrist_rule, StickySideResolver

def test_lower_ankle_rule_left():
    landmarks = {
        "left_ankle": (0.5, 0.9),  # lower in frame (larger y)
        "right_ankle": (0.4, 0.7),
        "mid_shoulder": (0.5, 0.2),
        "mid_hip": (0.5, 0.5)      # torso = 0.3
    }
    side, margin = _lower_ankle_rule(landmarks)
    assert side == "left"
    assert pytest.approx(margin) == abs(0.9 - 0.7) / 0.3

def test_lower_ankle_rule_right():
    landmarks = {
        "left_ankle": (0.5, 0.6),
        "right_ankle": (0.4, 0.8), # lower in frame
        "mid_shoulder": (0.5, 0.2),
        "mid_hip": (0.5, 0.5)      # torso = 0.3
    }
    side, margin = _lower_ankle_rule(landmarks)
    assert side == "right"
    assert pytest.approx(margin) == abs(0.6 - 0.8) / 0.3

def test_lower_ankle_rule_missing_ankle():
    landmarks = {
        "left_ankle": (0.5, 0.9),
        "mid_shoulder": (0.5, 0.2),
        "mid_hip": (0.5, 0.5)
    }
    side, margin = _lower_ankle_rule(landmarks)
    assert side is None
    assert margin == 0.0

def test_lower_ankle_rule_missing_torso_ref():
    landmarks = {
        "left_ankle": (0.5, 0.9),
        "right_ankle": (0.4, 0.7),
        "mid_shoulder": (0.5, 0.2)
    }
    side, margin = _lower_ankle_rule(landmarks)
    assert side is None
    assert margin == 0.0

def test_lower_ankle_rule_coincident_torso():
    landmarks = {
        "left_ankle": (0.5, 0.9),
        "right_ankle": (0.4, 0.7),
        "mid_shoulder": (0.5, 0.2),
        "mid_hip": (0.5, 0.2)
    }
    side, margin = _lower_ankle_rule(landmarks)
    assert side is None
    assert margin == 0.0

def test_sticky_side_resolver_first_lock():
    resolver = StickySideResolver("lower_ankle", min_margin=0.1, switch_frames=3)
    landmarks = {
        "left_ankle": (0.5, 0.9),
        "right_ankle": (0.4, 0.5), # gap 0.4
        "mid_shoulder": (0.5, 0.1),
        "mid_hip": (0.5, 0.5)      # torso 0.4 -> margin 1.0 > 0.1
    }
    assert resolver.resolve(landmarks) == "left"
    assert resolver.current_side == "left"

def test_sticky_side_resolver_no_switch_on_single_frame():
    resolver = StickySideResolver("lower_ankle", min_margin=0.1, switch_frames=3)
    # 1. Lock left
    landmarks_left = {
        "left_ankle": (0.5, 0.9), "right_ankle": (0.4, 0.5),
        "mid_shoulder": (0.5, 0.1), "mid_hip": (0.5, 0.5)
    }
    resolver.resolve(landmarks_left)
    
    # 2. One right frame
    landmarks_right = {
        "left_ankle": (0.5, 0.5), "right_ankle": (0.4, 0.9),
        "mid_shoulder": (0.5, 0.1), "mid_hip": (0.5, 0.5)
    }
    assert resolver.resolve(landmarks_right) == "left" # Should still be left

def test_sticky_side_resolver_switch_after_consecutive_frames():
    resolver = StickySideResolver("lower_ankle", min_margin=0.1, switch_frames=3)
    
    # 1. Lock left
    landmarks_left = {
        "left_ankle": (0.5, 0.9), "right_ankle": (0.4, 0.5),
        "mid_shoulder": (0.5, 0.1), "mid_hip": (0.5, 0.5)
    }
    resolver.resolve(landmarks_left)
    
    landmarks_right = {
        "left_ankle": (0.5, 0.5), "right_ankle": (0.4, 0.9),
        "mid_shoulder": (0.5, 0.1), "mid_hip": (0.5, 0.5)
    }
    
    assert resolver.resolve(landmarks_right) == "left" # frame 1
    assert resolver.resolve(landmarks_right) == "left" # frame 2
    assert resolver.resolve(landmarks_right) == "right" # frame 3 switches

def test_sticky_side_resolver_ambiguous_frame_resets_streak():
    resolver = StickySideResolver("lower_ankle", min_margin=0.2, switch_frames=3)
    
    # Lock left
    landmarks_left = {
        "left_ankle": (0.5, 0.9), "right_ankle": (0.4, 0.5),
        "mid_shoulder": (0.5, 0.1), "mid_hip": (0.5, 0.5)
    }
    resolver.resolve(landmarks_left)
    
    # Two right frames
    landmarks_right = {
        "left_ankle": (0.5, 0.5), "right_ankle": (0.4, 0.9),
        "mid_shoulder": (0.5, 0.1), "mid_hip": (0.5, 0.5)
    }
    resolver.resolve(landmarks_right)
    resolver.resolve(landmarks_right)
    
    # Ambiguous frame (margin < 0.2)
    landmarks_ambiguous = {
        "left_ankle": (0.5, 0.7), "right_ankle": (0.4, 0.75), # gap 0.05, torso 0.4 -> margin 0.125
        "mid_shoulder": (0.5, 0.1), "mid_hip": (0.5, 0.5)
    }
    assert resolver.resolve(landmarks_ambiguous) == "left"
    
    # Right frame again - should be frame 1 of new streak
    assert resolver.resolve(landmarks_right) == "left"
    assert resolver.resolve(landmarks_right) == "left"
    assert resolver.resolve(landmarks_right) == "right"

def test_sticky_side_resolver_unknown_rule():
    with pytest.raises(ValueError):
        StickySideResolver("non_existent_rule")

def test_sticky_side_resolver_reset():
    resolver = StickySideResolver("lower_ankle", min_margin=0.1, switch_frames=3)
    landmarks_left = {
        "left_ankle": (0.5, 0.9), "right_ankle": (0.4, 0.5),
        "mid_shoulder": (0.5, 0.1), "mid_hip": (0.5, 0.5)
    }
    resolver.resolve(landmarks_left)
    assert resolver.current_side == "left"
    
    resolver.reset()
    assert resolver.current_side is None

def test_bent_knee_rule_picks_side_with_smaller_angle():
    # Left knee is 90 degrees: hip(0, 1), knee(0, 0), ankle(1, 0)
    # Right knee is 180 degrees: hip(0, 2), knee(0, 1), ankle(0, 0)
    landmarks = {
        "left_hip": (0.0, 1.0),
        "left_knee": (0.0, 0.0),
        "left_ankle": (1.0, 0.0),
        "right_hip": (0.0, 2.0),
        "right_knee": (0.0, 1.0),
        "right_ankle": (0.0, 0.0)
    }
    side, margin = _bent_knee_rule(landmarks)
    assert side == "left"
    assert pytest.approx(margin) == abs(90.0 - 180.0) / 180.0
    
    # Swap to make right knee 90
    landmarks_right = {
        "right_hip": (0.0, 1.0),
        "right_knee": (0.0, 0.0),
        "right_ankle": (1.0, 0.0),
        "left_hip": (0.0, 2.0),
        "left_knee": (0.0, 1.0),
        "left_ankle": (0.0, 0.0)
    }
    side_r, margin_r = _bent_knee_rule(landmarks_right)
    assert side_r == "right"
    assert pytest.approx(margin_r) == abs(90.0 - 180.0) / 180.0

def test_bent_knee_rule_missing_landmarks():
    landmarks = {
        "left_hip": (0.0, 1.0),
        "left_knee": (0.0, 0.0),
        "left_ankle": (1.0, 0.0),
        "right_hip": (0.0, 2.0),
        "right_knee": (0.0, 1.0),
        # missing right_ankle
    }
    side, margin = _bent_knee_rule(landmarks)
    assert side is None
    assert margin == 0.0
    
    landmarks_missing_two = {
        "left_hip": (0.0, 1.0),
        "left_ankle": (1.0, 0.0),
        "right_hip": (0.0, 2.0),
        "right_ankle": (0.0, 0.0)
        # missing both knees
    }
    side2, margin2 = _bent_knee_rule(landmarks_missing_two)
    assert side2 is None
    assert margin2 == 0.0

def test_lower_wrist_rule_picks_larger_y():
    landmarks = {
        "left_wrist": (0.2, 0.8), # larger y -> lower
        "right_wrist": (0.8, 0.2),
        "mid_shoulder": (0.5, 0.2),
        "mid_hip": (0.5, 0.5) # torso = 0.3
    }
    side, margin = _lower_wrist_rule(landmarks)
    assert side == "left"
    assert pytest.approx(margin) == abs(0.8 - 0.2) / 0.3
    
    landmarks["left_wrist"] = (0.2, 0.2)
    landmarks["right_wrist"] = (0.8, 0.8)
    side2, margin2 = _lower_wrist_rule(landmarks)
    assert side2 == "right"
    assert pytest.approx(margin2) == abs(0.2 - 0.8) / 0.3

def test_lower_wrist_rule_degenerate_cases():
    # missing wrist
    landmarks = {
        "left_wrist": (0.2, 0.8),
        "mid_shoulder": (0.5, 0.2),
        "mid_hip": (0.5, 0.5)
    }
    assert _lower_wrist_rule(landmarks) == (None, 0.0)
    
    # degenerate torso
    landmarks2 = {
        "left_wrist": (0.2, 0.8),
        "right_wrist": (0.8, 0.2),
        "mid_shoulder": (0.5, 0.5),
        "mid_hip": (0.5, 0.5)
    }
    assert _lower_wrist_rule(landmarks2) == (None, 0.0)

def test_sticky_side_resolver_default_margins():
    r_ankle = StickySideResolver("lower_ankle")
    assert r_ankle.min_margin == 0.12
    
    r_knee = StickySideResolver("bent_knee")
    assert r_knee.min_margin == 0.08
    
    r_explicit = StickySideResolver("lower_ankle", min_margin=0.99)
    assert r_explicit.min_margin == 0.99
