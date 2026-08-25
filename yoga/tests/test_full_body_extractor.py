import os
import pytest
from yoga.pose_extraction.full_body_extractor import _process_landmarks, check_required_landmarks, FULL_BODY_LANDMARKS
from yoga.poses.loader import load_pose_library

class MockLandmark:
    def __init__(self, x=0.0, y=0.0, visibility=1.0):
        self.x = x
        self.y = y
        self.visibility = visibility

def create_mock_landmark_list(overrides=None):
    if overrides is None:
        overrides = {}
    
    landmarks = []
    # Find the maximum index in FULL_BODY_LANDMARKS
    max_idx = max(FULL_BODY_LANDMARKS.values())
    
    # Fill the mock list with default visible landmarks up to the max index
    for i in range(max_idx + 1):
        name = next((k for k, v in FULL_BODY_LANDMARKS.items() if v == i), None)
        vis = overrides.get(name, 1.0) if name else 1.0
        landmarks.append(MockLandmark(visibility=vis))
        
    return landmarks

def test_process_landmarks_all_visible():
    raw_list = create_mock_landmark_list()
    pts = _process_landmarks(raw_list, 0.5)
    
    # Base points + mid_shoulder + mid_hip = total base + 2
    assert len(pts) == len(FULL_BODY_LANDMARKS) + 2
    assert "mid_shoulder" in pts
    assert "mid_hip" in pts
    for key in FULL_BODY_LANDMARKS.keys():
        assert key in pts

def test_process_landmarks_left_ankle_low_visibility():
    raw_list = create_mock_landmark_list({"left_ankle": 0.2})
    pts = _process_landmarks(raw_list, 0.5)
    
    assert "left_ankle" not in pts
    # Total - 1 (left_ankle)
    assert len(pts) == len(FULL_BODY_LANDMARKS) + 2 - 1

def test_process_landmarks_missing_one_shoulder():
    raw_list = create_mock_landmark_list({"right_shoulder": 0.2})
    pts = _process_landmarks(raw_list, 0.5)
    
    assert "right_shoulder" not in pts
    assert "left_shoulder" in pts
    assert "mid_shoulder" not in pts # Since one shoulder is missing
    assert "mid_hip" in pts

def test_check_required_landmarks_all_present():
    landmarks = {"a": (0, 0), "b": (1, 1), "c": (2, 2)}
    required = ["a", "b"]
    all_present, missing = check_required_landmarks(landmarks, required)
    
    assert all_present is True
    assert missing == []

def test_check_required_landmarks_missing_some():
    landmarks = {"a": (0, 0), "c": (2, 2)}
    required = ["a", "b", "d"]
    all_present, missing = check_required_landmarks(landmarks, required)
    
    assert all_present is False
    assert set(missing) == {"b", "d"}

def test_check_required_landmarks_real_poses():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    yaml_path = os.path.join(current_dir, "..", "poses", "pose_library.yaml")
    poses = load_pose_library(yaml_path)
    
    mountain_pose = poses["mountain_pose"]
    
    # Deliberately incomplete
    landmarks = {
        "left_shoulder": (0, 0),
        "right_shoulder": (0, 0),
        "left_hip": (0, 0),
        # missing right_hip
        "left_knee": (0, 0),
        "right_knee": (0, 0),
        "left_ankle": (0, 0)
        # missing right_ankle
    }
    
    all_present, missing = check_required_landmarks(landmarks, mountain_pose.required_landmarks)
    assert all_present is False
    assert set(missing) == {"right_hip", "right_ankle"}
