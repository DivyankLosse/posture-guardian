import pytest
from yoga.ui.yoga_mode_window import get_visible_connections, SKELETON_CONNECTIONS

def test_full_landmark_set_present():
    # Provide all landmarks mentioned in SKELETON_CONNECTIONS
    landmarks = {}
    for p1, p2 in SKELETON_CONNECTIONS:
        landmarks[p1] = (0, 0)
        landmarks[p2] = (0, 0)
        
    visible = get_visible_connections(landmarks)
    assert len(visible) == len(SKELETON_CONNECTIONS)
    assert set(visible) == set(SKELETON_CONNECTIONS)

def test_landmark_missing():
    landmarks = {}
    for p1, p2 in SKELETON_CONNECTIONS:
        landmarks[p1] = (0, 0)
        landmarks[p2] = (0, 0)
        
    # Remove left_ankle
    del landmarks["left_ankle"]
    
    visible = get_visible_connections(landmarks)
    
    # connections with left_ankle should be excluded
    for p1, p2 in visible:
        assert p1 != "left_ankle"
        assert p2 != "left_ankle"
        
    expected_missing = sum(1 for p1, p2 in SKELETON_CONNECTIONS if p1 == "left_ankle" or p2 == "left_ankle")
    assert len(visible) == len(SKELETON_CONNECTIONS) - expected_missing

def test_empty_landmarks_dict():
    landmarks = {}
    visible = get_visible_connections(landmarks)
    assert visible == []
